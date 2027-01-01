import os
import secrets
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATA_FILE = Path(os.getenv("GMS_DATA_FILE", BASE_DIR / "data" / "gym.json"))
SECRET_KEY = os.getenv("GMS_SECRET_KEY") or secrets.token_hex(32)
HTTPS_ONLY = os.getenv("GMS_HTTPS_ONLY", "false").lower() == "true"
