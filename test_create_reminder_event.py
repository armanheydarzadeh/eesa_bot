from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from database.connection import SessionLocal
from database.models import Event, Registration

IRAN_TZ = ZoneInfo("Asia/Tehran")

db = SessionLocal()

try:
    event = Event(
        title="وبینار آزمایشی سیستم یادآوری",
        description="این رویداد صرفاً برای تست Reminder Scheduler است.",
        instructor="تست سیستم",
        event_date=datetime.now(IRAN_TZ) + timedelta(hours=1),
        meeting_link="https://example.com/eesa-test",
        capacity=10,
        is_active=True,
        price=0
    )

    db.add(event)
    db.flush()

    registration = Registration(
        user_id=1,
        event_id=event.id,
        full_name="کاربر آزمایشی",
        student_id="TEST001",
        major="مهندسی برق",
        phone_number="0000000000",
        email="test@example.com",
        status="confirmed"
    )

    db.add(registration)
    db.commit()

    print("Test event created successfully.")
    print("Event ID:", event.id)
    print("Registration ID:", registration.id)
    print("Event date:", event.event_date)

except Exception:
    db.rollback()
    raise

finally:
    db.close()