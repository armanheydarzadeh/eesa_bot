from database.connection import SessionLocal
from database.models import User


def save_user(telegram_user):

    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.telegram_id == telegram_user.id
        ).first()

        if user:
            user.first_name = telegram_user.first_name
            user.last_name = telegram_user.last_name
            user.username = telegram_user.username

        else:
            new_user = User(
                telegram_id=telegram_user.id,
                first_name=telegram_user.first_name,
                last_name=telegram_user.last_name,
                username=telegram_user.username
            )

            db.add(new_user)

        db.commit()

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()