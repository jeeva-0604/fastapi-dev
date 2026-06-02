from datetime import datetime, timedelta
from os import environ
from jose import jwt

SECRET_KEY = environ.get("AUTH_SECRET_KEY", "supersecretkey")
ALGORITHM = environ.get("AUTH_ALGORITHM", "HS256")

ACCESS_TOKEN_EXPIRE_MINUTES = int(
    environ.get("ACCESS_TOKEN_EXPIRE_MINUTES") or 30
)

def create_access_token(data: dict):
    to_encode = data.copy()

    expire = datetime.utcnow() + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    to_encode.update({"exp": expire})

    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)