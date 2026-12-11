import os
from zoneinfo import ZoneInfo
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
ADMIN_ID_RAW = os.getenv("ADMIN_ID", "").strip()
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is not set. Copy .env.example to .env and configure it.")
if not ADMIN_ID_RAW.isdigit():
    raise RuntimeError("ADMIN_ID must be a numeric Telegram user ID.")
ADMIN_ID = int(ADMIN_ID_RAW)

TIMEZONE = ZoneInfo("Europe/Moscow")
DB_PATH = os.getenv("DB_PATH", "data/account_market.sqlite3")
SUPPORT_USERNAME = os.getenv("SUPPORT_USERNAME", "").strip().lstrip("@")
SHOP_NAME = os.getenv("SHOP_NAME", "ACCOUNT MARKET")
