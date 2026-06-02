from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from urllib.parse import quote_plus
from api.core.config import settings
from sqlalchemy.orm import declarative_base

Base = declarative_base()
# Encode password (important if special chars like @)
password = quote_plus(settings.DB_PASS)

DATABASE_URL = f"postgresql://{settings.DB_USER}:{password}@{settings.DB_HOST}:{settings.DB_PORT}/{settings.DB_NAME}"

engine = create_engine(DATABASE_URL, echo=False)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ✅ THIS FUNCTION HERE
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()