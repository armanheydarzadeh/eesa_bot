from telebot import types

from services.event_service import get_all_events
from services.event_service import get_event_by_id
from services.registration_service import get_user_registrations
from database.connection import SessionLocal
from database.models import User
from handlers.student_form_handler import start_student_form
import jdatetime
from zoneinfo import ZoneInfo
from datetime import datetime, timedelta



def show_events(bot, message):

    events = get_all_events()

    if not events:
        bot.send_message(
            message.chat.id,
            "در حال حاضر رویداد فعالی وجود ندارد."
        )
        return

    markup = types.InlineKeyboardMarkup()

    for event in events:

        button = types.InlineKeyboardButton(
            text=event.title,
            callback_data=f"event_{event.id}"
        )

        markup.add(button)

    bot.send_message(
        message.chat.id,
        "یکی از رویدادهای زیر را انتخاب کن:",
        reply_markup=markup
    )

def register_event_callback(bot, call):

    event_id = int(call.data.split("_")[1])

    bot.answer_callback_query(call.id)

    event = get_event_by_id(event_id)

    if not event:
        bot.send_message(
            call.message.chat.id,
            "این رویداد در دسترس نیست."
        )
        return

    # تبدیل تاریخ میلادی به شمسی
    event_date = event.event_date.astimezone(
        ZoneInfo("Asia/Tehran")
    )

    jalali_date = jdatetime.datetime.fromgregorian(
        datetime=event_date
    )

    formatted_date = jalali_date.strftime(
        "%Y/%m/%d - %H:%M"
    )

    event_info = (
        f"📌 عنوان: {event.title}\n"
        f"📝 توضیحات: {event.description}\n"
        f"👨‍🏫 مدرس: {event.instructor}\n"
        f"📅 تاریخ: {formatted_date}\n"
        f"👥 ظرفیت: {event.capacity}\n"
        f"💰 هزینه: {event.price:,.0f}"
    )

    markup = types.InlineKeyboardMarkup()

    register_button = types.InlineKeyboardButton(
        text="ثبت‌نام در رویداد",
        callback_data=f"register_{event.id}"
    )

    markup.add(register_button)

    bot.send_message(
        call.message.chat.id,
        event_info,
        reply_markup=markup
    )




from services.registration_service import register_user

def handle_registration(bot, call):

    event_id = int(call.data.split("_")[1])

    bot.answer_callback_query(call.id)

    event = get_event_by_id(event_id)

    if not event:
        bot.send_message(
            call.message.chat.id,
            "این رویداد در دسترس نیست."
        )
        return

    # بررسی زمان ثبت‌نام
    now = datetime.now(
        ZoneInfo("Asia/Tehran")
    )

    event_date = event.event_date.astimezone(
        ZoneInfo("Asia/Tehran")
    )

    registration_deadline = event_date - timedelta(hours=1)

    # بررسی ظرفیت رویداد
    db = SessionLocal()

    try:
        from database.models import Registration

        registered_count = db.query(Registration).filter(
            Registration.event_id == event_id,
            Registration.status == "confirmed"
        ).count()

        if (
            now >= registration_deadline
            or registered_count >= event.capacity
        ):
            bot.send_message(
                call.message.chat.id,
                "⛔ مهلت ثبت‌نام این رویداد به پایان رسیده است.\n\n"
                "با توجه به زمان شروع رویداد یا تکمیل ظرفیت، "
                "امکان ثبت‌نام جدید وجود ندارد.\n\n"
                "برای ثبت‌نام از آیدی پشتیبان استعلام بگیرید:\n"
                "پشتیبانی: @EmadRezaEslami"
            )
            return

    finally:
        db.close()

    start_student_form(
        bot,
        call.message,
        event_id
    )

def show_user_registrations(bot, message):

    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.telegram_id == message.from_user.id
        ).first()

        if not user:
            bot.send_message(
                message.chat.id,
                "ابتدا ربات را با دستور /start فعال کن."
            )
            return

        registrations = get_user_registrations(user.id)

        if not registrations:
            bot.send_message(
                message.chat.id,
                "شما هنوز در هیچ رویدادی ثبت‌نام نکرده‌اید."
            )
            return

        response = "📋 فهرست ثبت‌نام‌های شما:\n\n"

        for registration, event in registrations:
            response += (
                f"📌 عنوان: {event.title}\n"
                f"📅 تاریخ: {event.event_date}\n"
                f"👨‍🏫 مدرس: {event.instructor}\n"
                "--------------------\n"
            )

        bot.send_message(
            message.chat.id,
            response
        )

    finally:
        db.close()