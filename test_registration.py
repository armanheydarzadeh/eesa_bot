from database.connection import SessionLocal
from database.models import User
from services.registration_service import register_user

db = SessionLocal()

try:
    user = db.query(User).filter(
        User.telegram_id == 777777777
    ).first()

    if not user:
        user = User(
            telegram_id=777777777,
            first_name="Fifth",
            last_name="Student",
            username="fifth_student"
        )

        db.add(user)
        db.commit()
        db.refresh(user)

    result = register_user(
        user_id=user.id,
        event_id=2,
        full_name="Fifth Student",
        student_id="403123457",
        major="Electrical Engineering",
        phone_number="09121111111",
        email="fifth@example.com"
    )

    print("Registration result:", result)

finally:
    db.close()