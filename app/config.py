import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = Path(os.getenv("GMS_DATA_FILE", BASE_DIR / "data" / "gym.json"))
HTTPS_ONLY = os.getenv("GMS_HTTPS_ONLY", "false").lower() == "true"


def load_secret_key(data_file=DATA_FILE):
    """Use GMS_SECRET_KEY, else a key stored next to the data file so logins survive restarts."""
    env_key = os.getenv("GMS_SECRET_KEY")
    if env_key:
        return env_key
    key_file = Path(data_file).parent / ".secret_key"
    if key_file.exists():
        stored = key_file.read_text(encoding="utf-8").strip()
        if stored:
            return stored
    key_file.parent.mkdir(parents=True, exist_ok=True)
    key = secrets.token_hex(32)
    key_file.write_text(key, encoding="utf-8")
    return key
