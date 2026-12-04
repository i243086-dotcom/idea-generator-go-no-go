"""Create ignored development secrets once. Never print their values."""
from pathlib import Path
import secrets

path = Path(".env")
if path.exists():
    raise SystemExit(".env already exists; preserved without modification")
path.write_text("POSTGRES_PASSWORD=" + secrets.token_hex(24) + "\nINTERNAL_SERVICE_TOKEN=" + secrets.token_hex(32) + "\nJWT_SECRET=" + secrets.token_hex(32) + "\n", encoding="utf-8")
print("Created ignored .env; secret values withheld")
