"""Cloud and local food image upload service for EcoBite producers."""

from __future__ import annotations

import hashlib
import hmac
import json
import mimetypes
import time
import urllib.error
import urllib.request
import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import HTTPException, UploadFile, status

from app.core.config import settings

MAX_IMAGE_BYTES = 5 * 1024 * 1024  # 5 MB
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}
ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/jpg", "image/png", "image/webp"}


def _resolve_extension(filename: str | None, content_type: str | None) -> str:
    ext = Path(filename or "").suffix.lower()
    if ext in ALLOWED_EXTENSIONS:
        return ".jpg" if ext == ".jpeg" else ext
    if content_type:
        guessed = mimetypes.guess_extension(content_type.lower())
        if guessed in ALLOWED_EXTENSIONS:
            return ".jpg" if guessed == ".jpeg" else guessed
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Unsupported image format. Please upload a JPG, PNG, or WebP file.",
    )


def _upload_to_cloudinary(data: bytes, filename: str, content_type: str) -> str:
    if not (
        settings.CLOUDINARY_CLOUD_NAME
        and settings.CLOUDINARY_API_KEY
        and settings.CLOUDINARY_API_SECRET
    ):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Cloudinary credentials are not configured.",
        )

    timestamp = str(int(time.time()))
    folder = "ecobite/food_listings"
    sig_payload = f"folder={folder}&timestamp={timestamp}{settings.CLOUDINARY_API_SECRET}"
    signature = hashlib.sha1(sig_payload.encode("utf-8")).hexdigest()

    boundary = f"----EcoBiteBoundary{uuid.uuid4().hex}"
    fields = {
        "api_key": settings.CLOUDINARY_API_KEY,
        "timestamp": timestamp,
        "folder": folder,
        "signature": signature,
    }

    body_parts: list[bytes] = []
    for key, val in fields.items():
        body_parts.append(f"--{boundary}\r\n".encode("ascii"))
        body_parts.append(
            f'Content-Disposition: form-data; name="{key}"\r\n\r\n{val}\r\n'.encode("utf-8")
        )

    body_parts.append(f"--{boundary}\r\n".encode("ascii"))
    body_parts.append(
        f'Content-Disposition: form-data; name="file"; filename="{filename}"\r\n'
        f"Content-Type: {content_type}\r\n\r\n".encode("utf-8")
    )
    body_parts.append(data)
    body_parts.append(f"\r\n--{boundary}--\r\n".encode("ascii"))
    body = b"".join(body_parts)

    url = f"https://api.cloudinary.com/v1_1/{settings.CLOUDINARY_CLOUD_NAME}/image/upload"
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
            secure_url = payload.get("secure_url") or payload.get("url")
            if not secure_url:
                raise RuntimeError("Missing secure_url in Cloudinary response")
            return str(secure_url)
    except (urllib.error.URLError, RuntimeError, json.JSONDecodeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"Cloud storage upload failed: {exc}",
        ) from exc


def _upload_to_s3(data: bytes, object_key: str, content_type: str) -> str:
    if not (
        settings.S3_BUCKET_NAME
        and settings.S3_ACCESS_KEY_ID
        and settings.S3_SECRET_ACCESS_KEY
    ):
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="S3 storage credentials are not configured.",
        )

    endpoint = (
        settings.S3_ENDPOINT_URL.rstrip("/")
        if settings.S3_ENDPOINT_URL
        else f"https://{settings.S3_BUCKET_NAME}.s3.{settings.S3_REGION}.amazonaws.com"
    )
    is_path_style = bool(settings.S3_ENDPOINT_URL)
    target_url = (
        f"{endpoint}/{settings.S3_BUCKET_NAME}/{object_key}"
        if is_path_style
        else f"{endpoint}/{object_key}"
    )

    parsed = urllib.request.urlparse(target_url)
    host = parsed.netloc
    canonical_uri = parsed.path or "/"

    now = datetime.now(timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    date_stamp = now.strftime("%Y%m%d")
    payload_hash = hashlib.sha256(data).hexdigest()

    canonical_headers = (
        f"content-type:{content_type}\n"
        f"host:{host}\n"
        f"x-amz-content-sha256:{payload_hash}\n"
        f"x-amz-date:{amz_date}\n"
    )
    signed_headers = "content-type;host;x-amz-content-sha256;x-amz-date"
    canonical_request = (
        f"PUT\n{canonical_uri}\n\n{canonical_headers}\n{signed_headers}\n{payload_hash}"
    )
    credential_scope = f"{date_stamp}/{settings.S3_REGION}/s3/aws4_request"
    string_to_sign = (
        f"AWS4-HMAC-SHA256\n{amz_date}\n{credential_scope}\n"
        f"{hashlib.sha256(canonical_request.encode('utf-8')).hexdigest()}"
    )

    def _sign(key: bytes, msg: str) -> bytes:
        return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()

    k_date = _sign(f"AWS4{settings.S3_SECRET_ACCESS_KEY}".encode("utf-8"), date_stamp)
    k_region = _sign(k_date, settings.S3_REGION)
    k_service = _sign(k_region, "s3")
    k_signing = _sign(k_service, "aws4_request")
    signature = hmac.new(k_signing, string_to_sign.encode("utf-8"), hashlib.sha256).hexdigest()

    authorization = (
        f"AWS4-HMAC-SHA256 Credential={settings.S3_ACCESS_KEY_ID}/{credential_scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}"
    )

    req = urllib.request.Request(
        target_url,
        data=data,
        headers={
            "Content-Type": content_type,
            "x-amz-content-sha256": payload_hash,
            "x-amz-date": amz_date,
            "Authorization": authorization,
        },
        method="PUT",
    )
    try:
        with urllib.request.urlopen(req, timeout=15):
            pass
    except urllib.error.URLError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"S3 cloud storage upload failed: {exc}",
        ) from exc

    if settings.S3_PUBLIC_BASE_URL:
        return f"{settings.S3_PUBLIC_BASE_URL.rstrip('/')}/{object_key}"
    return target_url


def _store_locally(data: bytes, unique_filename: str, subdir: str = "") -> str:
    backend_root = Path(__file__).resolve().parents[2]
    base_dir = backend_root / settings.MEDIA_UPLOAD_DIR
    upload_dir = base_dir / subdir if subdir else base_dir
    upload_dir.mkdir(parents=True, exist_ok=True)
    target_path = upload_dir / unique_filename
    target_path.write_bytes(data)
    rel_base = settings.MEDIA_UPLOAD_DIR.strip("/")
    rel_path = f"/{rel_base}/{subdir}/{unique_filename}" if subdir else f"/{rel_base}/{unique_filename}"
    return f"{settings.PUBLIC_API_BASE_URL.rstrip('/')}{rel_path}"


async def validate_and_read_image(file: UploadFile) -> tuple[bytes, str, str]:
    """Validate uploaded image MIME type, extension, and size (<= 5 MB)."""
    content_type = (file.content_type or "").lower()
    if content_type and content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported image MIME type. Allowed types: JPEG, PNG, WebP.",
        )

    ext = _resolve_extension(file.filename, content_type)
    raw_bytes = await file.read()
    if not raw_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded image file is empty.",
        )
    if len(raw_bytes) > MAX_IMAGE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Image size exceeds the 5 MB limit.",
        )

    _validate_image_magic_bytes(raw_bytes, ext)

    normalized_ct = content_type or f"image/{ext.lstrip('.')}"
    return raw_bytes, ext, normalized_ct


def _validate_image_magic_bytes(raw_bytes: bytes, ext: str) -> None:
    """Verify file header magic bytes match the declared JPEG, PNG, or WebP format."""
    is_jpeg = raw_bytes.startswith(b"\xff\xd8\xff")
    is_png = raw_bytes.startswith(b"\x89PNG\r\n\x1a\n")
    is_webp = len(raw_bytes) >= 12 and raw_bytes[:4] == b"RIFF" and raw_bytes[8:12] == b"WEBP"

    valid_by_ext = {
        ".jpg": is_jpeg,
        ".png": is_png,
        ".webp": is_webp,
    }
    if not valid_by_ext.get(ext, False):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or corrupted image file. File signature does not match JPEG, PNG, or WebP.",
        )


def save_image_bytes(
    raw_bytes: bytes,
    *,
    ext: str = ".jpg",
    content_type: str = "image/jpeg",
    subdir: str = "",
) -> tuple[str, str]:
    """Persist image bytes to configured cloud or local storage and return (url, backend)."""
    unique_name = f"{uuid.uuid4().hex}{ext}"
    backend = settings.STORAGE_BACKEND.lower().strip()

    if backend == "cloudinary":
        return _upload_to_cloudinary(raw_bytes, unique_name, content_type), "cloudinary"
    if backend == "s3":
        key_prefix = f"food_listings/{subdir}" if subdir else "food_listings"
        return _upload_to_s3(raw_bytes, f"{key_prefix}/{unique_name}", content_type), "s3"

    return _store_locally(raw_bytes, unique_name, subdir=subdir), "local"


async def save_food_image(file: UploadFile) -> tuple[str, str]:
    """Validate and upload a producer food image to cloud or local storage.

    Returns (public_image_url, storage_backend).
    """
    raw_bytes, ext, normalized_ct = await validate_and_read_image(file)
    return save_image_bytes(raw_bytes, ext=ext, content_type=normalized_ct)
