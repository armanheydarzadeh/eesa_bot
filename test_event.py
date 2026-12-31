from datetime import datetime, timezone

from services.event_service import create_event

event = create_event(
    title="وبینار آزمایشی مخابرات",
    description="آزمایش سیستم ثبت‌نام انجمن برق",
    instructor="مدرس آزمایشی",
    event_date=datetime(2027, 2, 15, 18, 0, tzinfo=timezone.utc),
    meeting_link="https://example.com/meeting",
    capacity=2
)

print("Event created successfully!")
print("Event ID:", event.id)