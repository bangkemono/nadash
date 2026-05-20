import os
import jwt as pyjwt

JWT_SECRET = os.getenv("JWT_SECRET", "change-me-to-a-32-byte-secret!")
JWT_ALGORITHM = "HS256"


def verify_token(token: str) -> dict | None:
    try:
        payload = pyjwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
        return payload
    except Exception:
        return None
