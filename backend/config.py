
import os
from passlib.context import CryptContext

SECRET_KEY = os.getenv("INTENT_SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError("INTENT_SECRET_KEY is not configured")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)
