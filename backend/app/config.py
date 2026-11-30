"""Environment-based settings shared by API and seed job."""
import os


def db_settings() -> dict:
    return {
        "host": os.getenv("DB_HOST", "localhost"),
        "port": int(os.getenv("DB_PORT", "5432")),
        "dbname": os.getenv("DB_NAME", "steam_analytics"),
        "user": os.getenv("DB_USER", "steam_user"),
        "password": os.getenv("DB_PASSWORD", ""),
        "connect_timeout": 10,
    }
