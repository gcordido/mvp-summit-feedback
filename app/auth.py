import hashlib
import secrets
from fastapi import Request, HTTPException


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return f"{salt}${h.hex()}"


def verify_password(plain_password: str, hashed_password: str) -> bool:
    salt, stored_hash = hashed_password.split("$", 1)
    h = hashlib.pbkdf2_hmac("sha256", plain_password.encode(), salt.encode(), 100_000)
    return secrets.compare_digest(h.hex(), stored_hash)


SESSION_COOKIE_NAME = "admin_session"


def require_admin(request: Request):
    session_user = request.session.get("admin_user")
    if not session_user:
        raise HTTPException(status_code=303, headers={"Location": "/admin/login"})
    return session_user
