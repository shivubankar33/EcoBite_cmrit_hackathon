"""Tests for backend Google Maps server-key configuration and non-leakage."""

from __future__ import annotations

import json
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.core.config import Settings, settings  # noqa: E402
from app.routes.health import get_health  # noqa: E402


def test_backend_loads_google_maps_server_key_without_exposing_secret(tmp_path: Path):
    env_file = tmp_path / ".env"
    env_file.write_text(
        "GOOGLE_MAPS_SERVER_KEY=test-private-server-key-12345\n",
        encoding="utf-8",
    )

    loaded = Settings(_env_file=env_file)
    assert loaded.GOOGLE_MAPS_SERVER_KEY == "test-private-server-key-12345"
    assert loaded.resolved_google_maps_server_key == "test-private-server-key-12345"

    # Legacy fallback works if only GOOGLE_MAPS_API_KEY is supplied
    legacy_env = tmp_path / ".env.legacy"
    legacy_env.write_text(
        "GOOGLE_MAPS_API_KEY=legacy-server-key-67890\n",
        encoding="utf-8",
    )
    legacy_loaded = Settings(_env_file=legacy_env)
    assert legacy_loaded.resolved_google_maps_server_key == "legacy-server-key-67890"


def test_real_backend_env_loads_server_key_and_health_only_reports_boolean():
    # Ensure backend/.env value is loaded cleanly when run from backend directory
    env_loaded = Settings(_env_file=BACKEND_DIR / ".env")
    assert len(env_loaded.resolved_google_maps_server_key) > 0

    health_payload = get_health().model_dump()
    assert isinstance(health_payload["google_maps_server_configured"], bool)

    serialized = json.dumps(health_payload)
    if settings.resolved_google_maps_server_key:
        assert settings.resolved_google_maps_server_key not in serialized
    assert env_loaded.resolved_google_maps_server_key not in serialized
