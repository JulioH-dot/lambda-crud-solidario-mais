import jwt
import datetime
from datetime import timedelta
import json

from app.infra.jwt import JWT_ALGORITHM, JWT_EXP_DELTA_SECONDS, JWT_REFRESH_EXP_DELTA_DAYS, JWT_SECRET

# -------------------------
# Access token
# -------------------------
def create_jwt(user_id: str) -> str:
    payload = {
        "user_id": str(user_id),
        "exp": datetime.datetime.utcnow() + timedelta(seconds=JWT_EXP_DELTA_SECONDS)
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    return token

def decode_jwt(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None

def require_jwt(headers: dict):
    auth_header = headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        return None, {"statusCode": 401, "body": json.dumps({"message": "Missing token"})}
    token = auth_header.split(" ")[1]
    payload = decode_jwt(token)
    if not payload:
        return None, {"statusCode": 401, "body": json.dumps({"message": "Invalid or expired token"})}
    return payload, None

# -------------------------
# Refresh token
# -------------------------
def create_refresh_token(user_id: str) -> str:
    expire = datetime.datetime.utcnow() + timedelta(days=JWT_REFRESH_EXP_DELTA_DAYS)
    payload = {"user_id": str(user_id), "exp": expire}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)

def decode_refresh_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except jwt.ExpiredSignatureError:
        return None
    except jwt.InvalidTokenError:
        return None
