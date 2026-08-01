from dotenv import load_dotenv
import os

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")

def _read_admin_id() -> int:
    raw = os.getenv("ADMIN_ID", "").strip()
    if not raw:
        return 0
    try:
        return int(raw)
    except ValueError:
        return 0

ADMIN_ID: int = _read_admin_id()
