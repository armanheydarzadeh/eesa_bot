from datetime import datetime, timedelta
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from services.reminder_service import process_event_reminders


IRAN_TZ = ZoneInfo("Asia/Tehran")


class FakeQuery:

    def __init__(self, data=None):
        self.data = data

    def join(self, *args, **kwargs):
        return self

    def filter(self, *args, **kwargs):
        return self

    def all(self):
        return self.data

    def first(self):
        return self.data


class FakeSession:

    def __init__(self, registrations):
        self.registrations = registrations
        self.query_count = 0
        self.added_objects = []
        self.committed = False

    def query(self, *models):
        self.query_count += 1

        if self.query_count == 1:
            return FakeQuery(self.registrations)

        return FakeQuery(None)

    def add(self, obj):
        self.added_objects.append(obj)

    def commit(self):
        if not hasattr(self, "commit_attempts"):
            self.commit_attempts = 0

        self.commit_attempts += 1

        if self.commit_attempts == 1:
            raise Exception("Simulated database error")

        self.committed = True

    def close(self):
        pass

    def rollback(self):
        self.added_objects.clear()


class FakeBot:

    def send_message(self, chat_id, text):
        print("Message sent successfully!")
        print("Chat ID:", chat_id)
        print("-" * 40)
        print(text)
        print("-" * 40)


registration1 = SimpleNamespace(
    id=100,
    status="confirmed"
)
registration2 = SimpleNamespace(id = 101 ,
                                status = "confirmed")

event = SimpleNamespace(
    title="وبینار آزمایشی مخابرات",
    instructor="استاد آزمایشی",
    event_date=datetime.now(IRAN_TZ) - timedelta(seconds=20),
    meeting_link="https://example.com/meeting",
    is_active=True
)

user = SimpleNamespace(
    telegram_id=123456789
)

fake_session = FakeSession([
    (registration1, event, user),
    (registration2 , event , user)
])

import services.reminder_service as reminder_service

original_session_local = reminder_service.SessionLocal

reminder_service.SessionLocal = lambda: fake_session

try:
    process_event_reminders(FakeBot())

finally:
    reminder_service.SessionLocal = original_session_local


print("Saved logs:", len(fake_session.added_objects))
print("Database commit:", fake_session.committed)

if fake_session.added_objects:
    print(
        "Reminder type:",
        fake_session.added_objects[0].reminder_type
    )


