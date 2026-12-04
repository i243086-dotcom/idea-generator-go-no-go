"""Local-only settings helper; credentials remain in ignored .env and process memory."""
import os
from dotenv import dotenv_values


def configure(database_name: str = "idea_generator") -> None:
    values = dotenv_values(".env")
    os.environ.setdefault("DATABASE_URL", f"postgresql+psycopg://app:{values['POSTGRES_PASSWORD']}@127.0.0.1:55432/{database_name}")
    os.environ.setdefault("REDIS_URL", "redis://127.0.0.1:56379/0")
    for name in ("INTERNAL_SERVICE_TOKEN", "JWT_SECRET"):
        if values.get(name):
            os.environ.setdefault(name, str(values[name]))
