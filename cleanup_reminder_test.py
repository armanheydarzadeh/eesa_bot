from database.connection import SessionLocal
from database.models import Event, Registration, ReminderLog
from database.payment_model import Payment

db = SessionLocal()

try:
    registration = db.query(Registration).filter(
        Registration.id == 9,
        Registration.event_id == 9
    ).first()

    event = db.query(Event).filter(
        Event.id == 9,
        Event.title == "وبینار آزمایشی سیستم یادآوری"
    ).first()

    if not event:
        print("Test event not found.")
    elif not registration:
        print("Test registration not found.")
    else:
        db.query(ReminderLog).filter(
            ReminderLog.registration_id == registration.id
        ).delete(synchronize_session=False)

        db.query(Payment).filter(
            Payment.registration_id == registration.id
        ).delete(synchronize_session=False)

        db.delete(registration)
        db.flush()

        db.delete(event)
        db.commit()

        print("Test data cleaned successfully.")

except Exception:
    db.rollback()
    raise

finally:
    db.close()