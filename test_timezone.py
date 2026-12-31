from datetime import timedelta
from database.connection import SessionLocal
from database.models import Event
from services.reminder_service import get_due_reminder_type
from zoneinfo import ZoneInfo

IRAN_TZ = ZoneInfo("Asia/Tehran")

session = SessionLocal()

try:
    event = (
        session.query(Event)
        .filter(Event.title == "تست منطقه زمانی")
        .order_by(Event.id.desc())
        .first()
    )

    if event is None:
        print("Test event not found.")

    else:
        event_date = event.event_date.astimezone(IRAN_TZ)

        print("Event time in Tehran:", event_date)

        test_cases = [
            ("24 hours", timedelta(hours=24), "24_hours"),
            ("1 hour", timedelta(hours=1), "1_hour"),
            ("Start", timedelta(seconds=0), "start"),
        ]

        for name, remaining, expected in test_cases:
            simulated_now = event_date - remaining

            result = get_due_reminder_type(
                event.event_date,
                now=simulated_now
            )

            print(f"{name}: Expected={expected}, Actual={result}")

finally:
    session.close()