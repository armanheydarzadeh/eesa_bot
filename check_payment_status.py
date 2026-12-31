from database.connection import SessionLocal
from database.models import Registration
from database.payment_model import Payment

db = SessionLocal()

try:
    registrations = db.query(Registration).order_by(
        Registration.id.desc()
    ).limit(10).all()

    for registration in registrations:

        print("-------------------------")
        print("Registration ID:", registration.id)
        print("User ID:", registration.user_id)
        print("Event ID:", registration.event_id)
        print("Registration Status:", registration.status)

        payments = db.query(Payment).filter(
            Payment.registration_id == registration.id
        ).order_by(Payment.id.desc()).all()

        for payment in payments:
            print("Payment ID:", payment.id)
            print("Payment Status:", payment.status)

finally:
    db.close()