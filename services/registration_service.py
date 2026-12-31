from database.connection import SessionLocal
from database.models import Registration, Event
from database.payment_model import Payment

from datetime import datetime, timezone


def register_user(
    user_id,
    event_id,
    full_name,
    student_id,
    major,
    phone_number,
    email
):
    db = SessionLocal()

    try:
        event = db.query(Event).filter(
            Event.id == event_id,
            Event.is_active == True
        ).with_for_update().first()

        if not event:
            return "event_not_found"

        # بررسی زمان شروع وبینار
        now = datetime.now(timezone.utc)

        event_date = event.event_date

        # سازگاری با datetime بدون timezone
        if event_date.tzinfo is None:
            now = now.replace(tzinfo=None)

        if event_date <= now:
            return "registration_closed"

        # بررسی ثبت‌نام قبلی کاربر
        existing_registration = db.query(Registration).filter(
            Registration.user_id == user_id,
            Registration.event_id == event_id
        ).first()

        if existing_registration:

            if existing_registration.status in [
                "pending_review",
                "confirmed"
            ]:
                return "already_registered"

            old_pending_payments = db.query(Payment).filter(
                Payment.registration_id == existing_registration.id,
                Payment.status == "pending"
            ).all()

            for old_payment in old_pending_payments:
                old_payment.status = "cancelled"

        # بررسی ظرفیت رویداد
        capacity_query = db.query(Registration).filter(
            Registration.event_id == event_id,
            Registration.status.in_([
                "pending_payment",
                "pending_review",
                "confirmed"
            ])
        )

        # ثبت‌نام قبلی همین کاربر دوباره شمرده نشود
        if existing_registration:
            capacity_query = capacity_query.filter(
                Registration.id != existing_registration.id
            )

        registrations_count = capacity_query.count()

        if event.capacity is not None:

            if event.capacity <= 0:
                return "event_full"

            if registrations_count >= event.capacity:
                return "event_full"

        # ایجاد یا به‌روزرسانی ثبت‌نام
        if existing_registration:

            existing_registration.full_name = full_name
            existing_registration.student_id = student_id
            existing_registration.major = major
            existing_registration.phone_number = phone_number
            existing_registration.email = email
            existing_registration.status = "pending_payment"

        else:
            registration = Registration(
                user_id=user_id,
                event_id=event_id,
                full_name=full_name,
                student_id=student_id,
                major=major,
                phone_number=phone_number,
                email=email,
                status="pending_payment"
            )

            db.add(registration)

        db.commit()

        return "success"

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()


def get_user_registrations(user_id):
    db = SessionLocal()

    try:
        registrations = db.query(Registration, Event).join(
            Event,
            Registration.event_id == Event.id
        ).filter(
            Registration.user_id == user_id
        ).order_by(
            Event.event_date.asc()
        ).all()

        return registrations

    finally:
        db.close()


