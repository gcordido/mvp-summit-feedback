import os
import jwt
from datetime import datetime, timezone, timedelta


def verify_admin(username, password):
    expected_user = os.environ.get("ADMIN_USERNAME", "admin")
    expected_pass = os.environ.get("ADMIN_PASSWORD", "change-me")
    return username == expected_user and password == expected_pass


def create_token(username):
    secret = os.environ["JWT_SECRET"]
    payload = {
        "sub": username,
        "role": "admin",
        "exp": datetime.now(timezone.utc) + timedelta(hours=24),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def verify_token(token):
    secret = os.environ["JWT_SECRET"]
    try:
        return jwt.decode(token, secret, algorithms=["HS256"])
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None


def get_admin_from_request(req):
    # Try custom header first (SWA strips standard Authorization header)
    token = req.headers.get("X-Auth-Token", "")
    if not token:
        # Fall back to standard Authorization header (for local dev)
        auth_header = req.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[7:]
    if not token:
        return None
    return verify_token(token)
