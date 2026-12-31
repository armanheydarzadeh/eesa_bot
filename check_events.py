from database.connection import SessionLocal
from database.models import Event

db = SessionLocal()

try:
    events = db.query(Event).order_by(Event.id.asc()).all()

    for event in events:
        print(
            f"ID: {event.id} | "
            f"Title: {event.title} | "
            f"Active: {event.is_active}"
        )

finally:
    db.close()