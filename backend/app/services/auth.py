from __future__ import annotations

import base64
from datetime import datetime, timezone
import hashlib
import hmac
import json
import re
import secrets
import time
from typing import Optional
import uuid

from app.config import Settings, get_settings
from app.schemas.auth import UserPublic
from app.services.storage import ResearchStorage


EMAIL_REGEX = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9_.-]{3,30}$")


class AuthError(ValueError):
    """Domain error raised for invalid auth inputs or credentials."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.status_code = status_code


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000)
    return f"pbkdf2_sha256${salt}${digest.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, salt, expected_hex = stored_hash.split("$", 2)
    except ValueError:
        return False
    if algo != "pbkdf2_sha256":
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200_000)
    return hmac.compare_digest(digest.hex(), expected_hex)


class AuthService:
    """Handles user registration, password verification, and HMAC bearer tokens."""

    def __init__(self, storage: ResearchStorage, settings: Optional[Settings] = None):
        self.storage = storage
        self.settings = settings or get_settings()
        self.storage.init_db()
        self._secret = self._load_or_create_secret()

    def _load_or_create_secret(self) -> bytes:
        configured = self.settings.auth_secret_key.strip()
        if configured:
            return configured.encode("utf-8")

        secret_file = self.settings.resolved_database_path.parent / ".auth_secret"
        secret_file.parent.mkdir(parents=True, exist_ok=True)
        if secret_file.exists():
            content = secret_file.read_text(encoding="utf-8").strip()
            if content:
                return content.encode("utf-8")

        generated = secrets.token_urlsafe(48)
        secret_file.write_text(generated, encoding="utf-8")
        return generated.encode("utf-8")

    @staticmethod
    def _row_to_user(row: dict) -> UserPublic:
        return UserPublic(
            user_id=row["user_id"],
            name=row["name"],
            email=row["email"],
            username=row["username"],
            created_at=datetime.fromisoformat(row["created_at"]),
        )

    def register_user(
        self,
        name: str,
        email: str,
        username: str,
        password: str,
        confirm_password: str,
    ) -> UserPublic:
        clean_name = name.strip()
        clean_email = email.strip().lower()
        clean_username = username.strip().lower()

        if len(clean_name) < 2:
            raise AuthError("Name must be at least 2 characters.", status_code=400)
        if not EMAIL_REGEX.match(clean_email):
            raise AuthError("Please enter a valid email address.", status_code=400)
        if not USERNAME_REGEX.match(clean_username):
            raise AuthError(
                "Username must be 3–30 characters (letters, numbers, _, ., or -).",
                status_code=400,
            )
        if len(password) < 6:
            raise AuthError("Password must be at least 6 characters.", status_code=400)
        if password != confirm_password:
            raise AuthError("Password and Confirm Password do not match.", status_code=400)

        if self.storage.get_user_by_email(clean_email) is not None:
            raise AuthError("An account with this email already exists.", status_code=409)
        if self.storage.get_user_by_username(clean_username) is not None:
            raise AuthError("This username is already taken.", status_code=409)

        now = datetime.now(timezone.utc)
        user_id = uuid.uuid4().hex[:16]
        row = self.storage.create_user(
            user_id=user_id,
            name=clean_name,
            email=clean_email,
            username=clean_username,
            password_hash=hash_password(password),
            created_at=now,
        )
        return self._row_to_user(row)

    def authenticate_user(self, identifier: str, password: str) -> tuple[str, UserPublic]:
        clean = identifier.strip().lower()
        row = self.storage.get_user_by_email(clean)
        if row is None:
            row = self.storage.get_user_by_username(clean)
        if row is None or not verify_password(password, row["password_hash"]):
            raise AuthError("Invalid email/username or password.", status_code=401)

        user = self._row_to_user(row)
        token = self.create_access_token(user.user_id)
        return token, user

    def create_access_token(self, user_id: str) -> str:
        exp = int(time.time()) + self.settings.auth_token_expire_hours * 3600
        payload_bytes = json.dumps({"sub": user_id, "exp": exp}, separators=(",", ":")).encode("utf-8")
        payload_b64 = _b64url_encode(payload_bytes)
        sig = hmac.new(self._secret, payload_b64.encode("ascii"), hashlib.sha256).digest()
        return f"{payload_b64}.{_b64url_encode(sig)}"

    def get_user_from_token(self, token: str) -> Optional[UserPublic]:
        if not token or "." not in token:
            return None
        try:
            payload_b64, sig_b64 = token.split(".", 1)
            expected_sig = hmac.new(self._secret, payload_b64.encode("ascii"), hashlib.sha256).digest()
            actual_sig = _b64url_decode(sig_b64)
            if not hmac.compare_digest(expected_sig, actual_sig):
                return None

            payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
            if int(payload.get("exp", 0)) < int(time.time()):
                return None
            user_id = payload.get("sub")
            if not user_id:
                return None
        except Exception:
            return None

        row = self.storage.get_user_by_id(user_id)
        return self._row_to_user(row) if row is not None else None
