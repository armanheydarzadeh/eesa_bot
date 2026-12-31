from database.connection import SessionLocal
from database.payment_model import Payment
from database.models import Registration
from database.models import Event


def create_payment(registration_id):

    db = SessionLocal()

    try:
        registration = db.query(Registration).filter(
            Registration.id == registration_id
        ).with_for_update().first()

        if not registration:
            return "registration_not_found"

        event = db.query(Event).filter(
            Event.id == registration.event_id
        ).first()

        if not event:
            return "event_not_found"

        existing_payment = db.query(Payment).filter(
    Payment.registration_id == registration_id,
    Payment.status.in_(["pending", "pending_review"])
        ).first()

        if existing_payment:
            return "pending_payment_exists"

        payment = Payment(
            registration_id=registration_id,
            amount=event.price,
            status="pending"
        )

        db.add(payment)
        db.commit()
        db.refresh(payment)

        return payment

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()