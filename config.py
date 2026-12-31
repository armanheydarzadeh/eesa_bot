#project_settings
import os
from dotenv import load_dotenv
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
ASSOCIATION_CARD_NUMBER = os.getenv("ASSOCIATION_CARD_NUMBER")
ADMIN_IDS = [
    int(admin_id.strip())
    for admin_id in os.getenv(
        "ADMIN_IDS",
        os.getenv("ADMIN_ID", "")
    ).split(",")
    if admin_id.strip()
]


def is_admin(user_id):
    return user_id in ADMIN_IDS