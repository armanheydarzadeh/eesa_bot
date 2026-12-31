from datetime import datetime, timedelta

from database.connection import SessionLocal

from database.models import (
    Event,
    User,
    Registration,
    ReminderLog
)
from zoneinfo import ZoneInfo

IRAN_TZ = ZoneInfo("Asia/Tehran")

def get_confirmed_event_registrations():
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

        return results

    finally:
        session.close()



def reminder_already_sent(session, registration_id, reminder_type):
    return (
        session.query(ReminderLog)
        .filter(
            ReminderLog.registration_id == registration_id,
            ReminderLog.reminder_type == reminder_type
        )
        .first()
        is not None
    )


def save_reminder_log(session, registration_id, reminder_type):
    try:
        reminder_log = ReminderLog(
            registration_id=registration_id,
            reminder_type=reminder_type
        )

        session.add(reminder_log)
        session.commit()

        return True

    except Exception:
        session.rollback()
        raise



def get_due_reminder_type(event_date, now=None):

    if event_date.tzinfo is None:
        event_date = event_date.replace(tzinfo=IRAN_TZ)
    else:
        event_date = event_date.astimezone(IRAN_TZ)

    if now is None:
        now = datetime.now(IRAN_TZ)

    elif now.tzinfo is None:
        now = now.replace(tzinfo=IRAN_TZ)

    else:
        now = now.astimezone(IRAN_TZ)

    time_left = event_date - now

    # یادآوری شروع: از لحظه شروع تا یک دقیقه بعد
    if timedelta(minutes=-1) <= time_left <= timedelta(minutes=0):
        return "start"

    # یادآوری یک ساعت قبل
    if (
        timedelta(minutes=45) <= time_left
        <= timedelta(hours=1, minutes=1)
    ):
        return "1_hour"

    # یادآوری ۲۴ ساعت قبل
    if (
        timedelta(hours=23, minutes=45) <= time_left
        <= timedelta(hours=24, minutes=1)
    ):
        return "24_hours"

    return None


def send_event_reminder(bot, user, event, reminder_type):

    if reminder_type == "24_hours":
        message = (
            "⏰ یادآوری وبینار\n\n"
            f"فقط ۲۴ ساعت تا شروع رویداد «{event.title}» باقی مانده است.\n\n"
            f"👨‍🏫 مدرس: {event.instructor}\n"
            f"📅 زمان شروع: {event.event_date.astimezone(IRAN_TZ).strftime('%Y-%m-%d %H:%M')}"
        )

    elif reminder_type == "1_hour":
        message = (
            "⏰ یادآوری وبینار\n\n"
            f"یک ساعت تا شروع رویداد «{event.title}» باقی مانده است.\n\n"
            f"📅 زمان شروع: {event.event_date.astimezone(IRAN_TZ).strftime('%Y-%m-%d %H:%M')}"
        )

    elif reminder_type == "start":
        message = (
            "🔔 وبینار آغاز شد!\n\n"
            f"رویداد «{event.title}» اکنون شروع شده است.\n\n"
            f"🔗 لینک ورود:\n{event.meeting_link}"
        )

    else:
        return False

    bot.send_message(user.telegram_id, message)

    return True




def process_event_reminders(bot):
    session = SessionLocal()
    print("Processing event reminders...")

    try:
        registrations = (
            session.query(Registration, Event, User)
            .join(Event, Registration.event_id == Event.id)
            .join(User, Registration.user_id == User.id)
            .filter(
                Registration.status == "confirmed",
                Event.is_active == True
            )
            .all()
        )

        for registration, event, user in registrations:

            reminder_type = get_due_reminder_type(
                event.event_date
            )

            if reminder_type is None:
                continue

            if reminder_already_sent(
                session,
                registration.id,
                reminder_type
            ):
                continue

            try:
                sent = send_event_reminder(
                    bot,
                    user,
                    event,
                    reminder_type
                )

                if sent:
                    save_reminder_log(
                        session,
                        registration.id,
                        reminder_type
                    )

            except Exception as error:
                 session.rollback()

                 print(
                  f"Reminder error for registration "
                 f"{registration.id}: {error}"
                     )

    finally:
        session.close()


