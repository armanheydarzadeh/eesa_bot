from database.connection import SessionLocal
from database.models import Event, Registration, User

session = SessionLocal()

try:
    results = (
        session.query(Registration, Event, User)
        .join(Event, Registration.event_id == Event.id)
        .join(User, Registration.user_id == User.id)
        .filter(
            Registration.status == "confirmed",
            Event.is_active == True
        )
        .all()
    )

    print(f"Confirmed registrations: {len(results)}")

    for registration, event, user in results:
        print("-" * 40)
        print("Registration ID:", registration.id)
        print("Event:", event.title)
        print("Event date:", event.event_date)
        print("Active:", event.is_active)
        print("User found:", user is not None)

finally:
    session.close()
