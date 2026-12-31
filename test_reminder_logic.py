from datetime import datetime, timedelta

from services.reminder_service import (
    get_due_reminder_type,
    IRAN_TZ
)

now = datetime.now(IRAN_TZ)

test_cases = [
    ("24 hours", now + timedelta(hours=24)),
    ("1 hour", now + timedelta(hours=1)),
    ("Start", now - timedelta(seconds=1)),
    ("14 minutes after start", now - timedelta(minutes=14)),
    ("Old event", now - timedelta(hours=2)),
]

for name, event_date in test_cases:
    result = get_due_reminder_type(event_date)
    print(f"{name}: {result}")


    