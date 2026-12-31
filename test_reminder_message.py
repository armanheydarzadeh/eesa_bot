from types import SimpleNamespace
from services.reminder_service import send_event_reminder
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

IRAN_TZ = ZoneInfo("Asia/Tehran")


class FakeBot:
    def send_message(self, chat_id, text):
        print("Message generated successfully.")
        print("-" * 40)
        print(text)
        print("-" * 40)


bot = FakeBot()

user = SimpleNamespace(
    telegram_id=123456789
)

event = SimpleNamespace(
    title="وبینار آزمایشی مخابرات",
    instructor="استاد آزمایشی",
    event_date=datetime.now(IRAN_TZ) + timedelta(hours=24),
    meeting_link="https://example.com/meeting"
)

for reminder_type in ["24_hours", "1_hour", "start"]:
    print(f"\nTesting: {reminder_type}")

    send_event_reminder(
        bot,
        user,
        event,
        reminder_type
    )

