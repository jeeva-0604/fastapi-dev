from dotenv import load_dotenv
import os

load_dotenv()

class Settings:
    # DB_USER = os.getenv("DB_USER", "postgres")
    # DB_PASS = os.getenv("DB_PASS", "postgres123")
    # DB_HOST = os.getenv("DB_HOST", "127.0.0.1")
    # DB_PORT = os.getenv("DB_PORT", "5432")
    # DB_NAME = os.getenv("DB_NAME", "credit_society")
    DB_USER = "postgres"
    DB_PASS = "postgres123"
    DB_HOST = "127.0.0.1"
    DB_PORT = "5432"
    DB_NAME = "credit_society"

settings = Settings()