"""Secure CLI tool for provisioning EcoBite Admin accounts outside public registration.

Usage:
    python -m app.core.create_admin --name "Platform Admin" --email admin@ecobite.example
    python -m app.core.create_admin --name "Platform Admin" --email admin@ecobite.example --password "..."
"""

from __future__ import annotations

import argparse
import getpass
import sys

from app.core.database import SessionLocal
from app.schemas.auth import AdminCreateRequest
from app.services.auth_service import create_admin_user


def provision_admin(
    *,
    name: str,
    email: str,
    password: str,
    phone: str | None = None,
) -> int:
    """Validate inputs and create an Admin user in the database."""
    payload = AdminCreateRequest(name=name, email=email, password=password, phone=phone)
    with SessionLocal() as db:
        user = create_admin_user(db, payload)
        return user.id


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Create an EcoBite Admin user securely.")
    parser.add_argument("--name", required=True, help="Administrator full name")
    parser.add_argument("--email", required=True, help="Administrator email address")
    parser.add_argument("--phone", default=None, help="Optional contact phone number")
    parser.add_argument(
        "--password",
        default=None,
        help="Administrator password (if omitted, prompts securely without echoing)",
    )
    args = parser.parse_args(argv)

    password = args.password
    if not password:
        password = getpass.getpass("Admin password: ")
        confirm = getpass.getpass("Confirm admin password: ")
        if password != confirm:
            print("Error: Passwords do not match.", file=sys.stderr)
            return 1

    try:
        user_id = provision_admin(
            name=args.name,
            email=args.email,
            password=password,
            phone=args.phone,
        )
    except Exception as exc:
        print(f"Error creating admin user: {exc}", file=sys.stderr)
        return 1

    print(f"Admin account created successfully (user_id={user_id}, email={args.email.strip().lower()}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
