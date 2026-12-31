from database.connection import SessionLocal
from database.models import User

db = SessionLocal()

try:
    users = db.query(User).order_by(User.id.desc()).limit(10).all()

    for user in users:
        print(
            f"ID: {user.id} | "
            f"Telegram ID: {user.telegram_id} | "
            f"Username: {user.username}"
        )

finally:
    db.close()