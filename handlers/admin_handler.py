from telebot import types
from config import is_admin , ADMIN_IDS
from database.connection import SessionLocal
from database.payment_model import Payment
from database.models import Registration, User , Event , Announcement
from services.excel_service import export_registrations_to_excel
from services.event_service import create_event , deactivate_event
from datetime import datetime
from services.event_service import get_inactive_events , reactivate_event
import jdatetime
from zoneinfo import ZoneInfo
from sqlalchemy import or_
from handlers.student_form_handler import show_main_menu

pending_events = {}

def get_admin_cancel_keyboard():

    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        one_time_keyboard=False
    )

    keyboard.add(
        types.KeyboardButton("❌ لغو عملیات")
    )

    return keyboard


def show_admin_panel_after_cancel(
    bot,
    chat_id,
    message_text="❌ عملیات لغو شد."
):

    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    keyboard.add(types.KeyboardButton("📋 ثبت‌نام‌کنندگان رویداد"))
    keyboard.add(types.KeyboardButton("➕ ایجاد رویداد جدید"))
    keyboard.add(types.KeyboardButton("⚙️ مدیریت رویدادها"))
    keyboard.add(types.KeyboardButton("📁 رویدادهای غیرفعال"))
    keyboard.add(types.KeyboardButton("📢 مدیریت اطلاعیه‌ها"))
    keyboard.add(types.KeyboardButton("➕ ایجاد اطلاعیه جدید"))
    keyboard.add(types.KeyboardButton("📂 اطلاعیه‌های غیرفعال"))
    keyboard.add(types.KeyboardButton("💬 مدیریت بازخوردها"))

    bot.send_message(
        chat_id,
        f"{message_text}\n\n"
        "🛠️ به پنل مدیریت بازگشتید.",
        reply_markup=keyboard
    )





def normalize_digits(value):
    persian_digits = "۰۱۲۳۴۵۶۷۸۹"
    arabic_digits = "٠١٢٣٤٥٦٧٨٩"

    for i in range(10):
        value = value.replace(persian_digits[i], str(i))
        value = value.replace(arabic_digits[i], str(i))

    return value





def approve_payment(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "شما اجازه انجام این عملیات را ندارید.",
            show_alert=True
        )
        return

    payment_id = int(
        call.data.replace("approve_payment_", "")
    )

    db = SessionLocal()

    try:
        payment = db.query(Payment).filter(
            Payment.id == payment_id
        ).with_for_update().first()

        if not payment:
            bot.answer_callback_query(
                call.id,
                "پرداخت پیدا نشد."
            )
            return

        if payment.status != "pending_review":
            bot.answer_callback_query(
                call.id,
                "این پرداخت قبلاً بررسی شده است."
            )
            return

        registration = db.query(Registration).filter(
            Registration.id == payment.registration_id
        ).first()

        if not registration:
            bot.answer_callback_query(
                call.id,
                "ثبت‌نام پیدا نشد."
            )
            return

        if registration.status != "pending_payment":
            bot.answer_callback_query(
                call.id,
                "وضعیت این ثبت‌نام قابل تأیید نیست.",
                show_alert=True
            )
            return

        event = db.query(Event).filter(
            Event.id == registration.event_id
        ).with_for_update().first()

        if not event:
            bot.answer_callback_query(
                call.id,
                "رویداد پیدا نشد.",
                show_alert=True
            )
            return

        registrations_count = db.query(Registration).filter(
            Registration.event_id == event.id,
            Registration.status.in_([
                "pending_payment",
                "pending_review",
                "confirmed"
            ])
        ).count()

        if (
            event.capacity is not None
            and registrations_count > event.capacity
        ):
            bot.answer_callback_query(
                call.id,
                "ظرفیت رویداد تکمیل شده است.",
                show_alert=True
            )
            return

        user = db.query(User).filter(
            User.id == registration.user_id
        ).first()

        if not user:
            bot.answer_callback_query(
                call.id,
                "کاربر پیدا نشد."
            )
            return

        # تأیید پرداخت و قطعی کردن ثبت‌نام
        payment.status = "approved"
        registration.status = "confirmed"

        db.commit()

        bot.answer_callback_query(
            call.id,
            "پرداخت با موفقیت تأیید شد."
        )

        # اطلاع‌رسانی به دانشجو
        # اطلاع‌رسانی به دانشجو و نمایش منوی اصلی
    # اطلاع‌رسانی به دانشجو و نمایش منوی اصلی
        try:
            show_main_menu(
                bot,
                user.telegram_id,
                "✅ پرداخت شما توسط انجمن تأیید شد.\n"
                "ثبت‌نام شما قطعی شد.\n\n"
                "به منوی اصلی بازگشتید."
            )

        except Exception as e:
            print(
                f"Error notifying user {user.telegram_id}: {e}"
            )
        # اطلاع‌رسانی به تمام ادمین‌ها
        admin_message = (
            "✅ ثبت‌نام یک دانشجو تأیید شد.\n\n"
            f"👤 نام: {user.first_name}\n"
            f"👤 نام خانوادگی: {user.last_name or 'ثبت نشده'}\n"
            f"🆔 آیدی تلگرام: {user.telegram_id}\n"
            f"📚 رویداد: {event.title}\n"
            f"📝 شناسه ثبت‌نام: {registration.id}\n"
            f"💳 شناسه پرداخت: {payment.id}\n\n"
            f"👨‍💼 تأییدکننده: {call.from_user.first_name}\n"
            f"🆔 آیدی ادمین: {call.from_user.id}"
        )

        for admin_id in ADMIN_IDS:
            try:
                bot.send_message(
                    admin_id,
                    admin_message
                )
            except Exception as e:
                print(
                    f"Error notifying admin {admin_id}: {e}"
                )

        # حذف دکمه‌های تأیید و رد از پیام رسید
        bot.edit_message_caption(
            caption=call.message.caption + "\n\n✅ پرداخت تأیید شد.",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=None
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()



def reject_payment(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "شما اجازه انجام این عملیات را ندارید.",
            show_alert=True
        )
        return

    payment_id = int(
        call.data.replace("reject_payment_", "")
    )

    db = SessionLocal()

    try:
        payment = db.query(Payment).filter(
            Payment.id == payment_id
        ).with_for_update().first()

        if not payment:
            bot.answer_callback_query(
                call.id,
                "پرداخت پیدا نشد."
            )
            return

        if payment.status != "pending_review":
            bot.answer_callback_query(
                call.id,
                "این پرداخت قبلاً بررسی شده است."
            )
            return

        registration = db.query(Registration).filter(
            Registration.id == payment.registration_id
        ).first()

        if not registration:
            bot.answer_callback_query(
                call.id,
                "ثبت‌نام پیدا نشد."
            )
            return

        if registration.status != "pending_payment":
            bot.answer_callback_query(
                call.id,
                "وضعیت این ثبت‌نام قابل تغییر نیست.",
                show_alert=True
            )
            return

        event = db.query(Event).filter(
            Event.id == registration.event_id
        ).with_for_update().first()

        if not event:
            bot.answer_callback_query(
                call.id,
                "رویداد پیدا نشد.",
                show_alert=True
            )
            return

        user = db.query(User).filter(
            User.id == registration.user_id
        ).first()

        if not user:
            bot.answer_callback_query(
                call.id,
                "کاربر پیدا نشد."
            )
            return

        # تغییر وضعیت پرداخت و ثبت‌نام
        payment.status = "rejected"
        registration.status = "rejected"

        db.commit()

        bot.answer_callback_query(
            call.id,
            "پرداخت رد شد."
        )

        # ساخت کیبورد منوی اصلی
        keyboard = types.ReplyKeyboardMarkup(
            resize_keyboard=True,
            row_width=2
        )

        keyboard.add(
            types.KeyboardButton("رویدادها و وبینارها"),
            types.KeyboardButton("ثبت نام رویداد"),
            types.KeyboardButton("اطلاعیه ها"),
            types.KeyboardButton("درباره انجمن"),
            types.KeyboardButton("وضعیت ثبت‌نام من"),
            types.KeyboardButton("💬 ارسال بازخورد")
        )

        # اطلاع‌رسانی به دانشجو
        try:
            bot.send_message(
                user.telegram_id,
                "❌ پرداخت شما توسط ادمین تأیید نشد.\n\n"
                "برای بررسی علت، به آیدی پشتیبان زیر پیام دهید:\n"
                "@EmadReza_EEUI\n\n"
                "برای ادامه فعالیت، لطفاً یکی از گزینه‌های منوی اصلی را انتخاب کنید.",
                reply_markup=keyboard
            )
        except Exception as e:
            print(
                f"Error notifying user {user.telegram_id}: {e}"
            )

        # اطلاع‌رسانی به تمام ادمین‌ها
        admin_message = (
            "❌ پرداخت و ثبت‌نام یک دانشجو رد شد.\n\n"
            f"👤 نام: {user.first_name}\n"
            f"👤 نام خانوادگی: {user.last_name or 'ثبت نشده'}\n"
            f"🆔 آیدی تلگرام: {user.telegram_id}\n"
            f"📚 رویداد: {event.title}\n"
            f"📝 شناسه ثبت‌نام: {registration.id}\n"
            f"💳 شناسه پرداخت: {payment.id}\n\n"
            f"👨‍💼 ردکننده: {call.from_user.first_name}\n"
            f"🆔 آیدی ادمین: {call.from_user.id}"
        )

        for admin_id in ADMIN_IDS:
            try:
                bot.send_message(
                    admin_id,
                    admin_message
                )
            except Exception as e:
                print(
                    f"Error notifying admin {admin_id}: {e}"
                )

        # حذف دکمه‌های تأیید و رد از پیام رسید
        bot.edit_message_caption(
            caption=call.message.caption + "\n\n❌ پرداخت رد شد.",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            reply_markup=None
        )

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()




def show_admin_events(bot, message):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    db = SessionLocal()

    try:
        events = db.query(Event).filter(
            Event.is_active == True
        ).order_by(Event.event_date.asc()).all()

        if not events:
            bot.send_message(
                message.chat.id,
                "هیچ رویداد فعالی وجود ندارد."
            )
            return

        keyboard = types.InlineKeyboardMarkup()

        for event in events:
            button = types.InlineKeyboardButton(
                text=event.title,
                callback_data=f"admin_event_{event.id}"
            )

            keyboard.add(button)

        bot.send_message(
            message.chat.id,
            "📋 فهرست رویدادها:\n\n"
            "رویداد موردنظر را انتخاب کن:",
            reply_markup=keyboard
        )

    finally:
        db.close()




def show_event_registrants(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    event_id = int(
        call.data.replace("admin_event_", "")
    )

    db = SessionLocal()

    try:
        event = db.query(Event).filter(
            Event.id == event_id
        ).first()

        if not event:
            bot.send_message(
                call.message.chat.id,
                "رویداد موردنظر پیدا نشد."
            )
            return

        registrations = db.query(Registration).filter(
            Registration.event_id == event_id
        ).order_by(Registration.id.asc()).all()

        if not registrations:
            bot.send_message(
                call.message.chat.id,
                "هنوز کسی در این رویداد ثبت‌نام نکرده است."
            )
            return

        bot.send_message(
            call.message.chat.id,
            f"📋 ثبت‌نام‌کنندگان رویداد:\n"
            f"{event.title}\n"
            f"تعداد: {len(registrations)}"
        )

        for registration in registrations:

            text = (
                f"👤 نام: {registration.full_name}\n"
                f"🆔 شماره دانشجویی: {registration.student_id}\n"
                f"📚 رشته: {registration.major}\n"
                f"📞 تلفن: {registration.phone_number}\n"
                f"📧 ایمیل: {registration.email}\n"
                f"📌 وضعیت: {registration.status}"
            )

            bot.send_message(
                call.message.chat.id,
                text
            )
        keyboard = types.InlineKeyboardMarkup()

        excel_button = types.InlineKeyboardButton(
        "📥 دریافت خروجی Excel",
        callback_data=f"export_excel_{event_id}"
)

        keyboard.add(excel_button)

        bot.send_message(
    call.message.chat.id,
    "برای دریافت فهرست ثبت‌نام‌کنندگان در قالب Excel، دکمه زیر را بزن:",
    reply_markup=keyboard
)







        

        bot.answer_callback_query(call.id)

    finally:
        db.close()




def send_registrations_excel(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    event_id = int(
        call.data.replace("export_excel_", "")
    )

    excel_file = export_registrations_to_excel(event_id)

    if not excel_file:
        bot.answer_callback_query(
            call.id,
            "رویداد موردنظر پیدا نشد."
        )
        return

    excel_file.name = f"registrations_event_{event_id}.xlsx"

    bot.send_document(
        call.message.chat.id,
        excel_file,
        caption="📊 فایل Excel ثبت‌نام‌کنندگان رویداد"
    )

    bot.answer_callback_query(
        call.id,
        "فایل Excel آماده شد."
    )



def start_create_event(bot, message):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "➕ ایجاد رویداد جدید\n\n"
        "لطفاً عنوان رویداد را وارد کن:",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        get_event_title,
        bot
    )


def get_event_title(message, bot):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    # بررسی لغو عملیات
    if message.text and message.text.strip() in [
        "/cancel",
        "❌ لغو عملیات"
    ]:
        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    if not message.text:
        msg = bot.send_message(
            message.chat.id,
            "❌ لطفاً عنوان رویداد را به‌صورت متنی وارد کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_title,
            bot
        )
        return

    title = message.text.strip()

    if not title:
        msg = bot.send_message(
            message.chat.id,
            "عنوان نمی‌تواند خالی باشد. لطفاً دوباره وارد کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_title,
            bot
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "عنوان دریافت شد.\n\n"
        "حالا توضیحات رویداد را وارد کن:",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        get_event_description,
        bot,
        title
    )


def get_event_description(message, bot, title):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    # بررسی لغو عملیات
    if message.text and message.text.strip() in [
        "/cancel",
        "❌ لغو عملیات"
    ]:
        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    if not message.text:
        msg = bot.send_message(
            message.chat.id,
            "❌ لطفاً توضیحات را به‌صورت متنی وارد کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_description,
            bot,
            title
        )
        return

    description = message.text.strip()

    if not description:
        msg = bot.send_message(
            message.chat.id,
            "توضیحات نمی‌تواند خالی باشد. لطفاً دوباره وارد کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_description,
            bot,
            title
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "توضیحات دریافت شد.\n\n"
        "حالا نام مدرس رویداد را وارد کن:",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        get_event_instructor,
        bot,
        title,
        description
    )

def get_event_instructor(message, bot, title, description):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    # بررسی لغو عملیات
    if message.text and message.text.strip() in [
        "/cancel",
        "❌ لغو عملیات"
    ]:
        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    if not message.text:
        msg = bot.send_message(
            message.chat.id,
            "لطفاً نام مدرس را به‌صورت متنی وارد کن.",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_instructor,
            bot,
            title,
            description
        )
        return

    instructor = message.text.strip()

    if not instructor:
        msg = bot.send_message(
            message.chat.id,
            "نام مدرس نمی‌تواند خالی باشد. لطفاً دوباره وارد کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_instructor,
            bot,
            title,
            description
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "✅ نام مدرس دریافت شد.\n\n"
        "حالا تاریخ و ساعت برگزاری رویداد را وارد کن.\n\n"
        "فرمت‌های قابل قبول:\n\n"
        "📅 تاریخ شمسی:\n"
        "۱۴۰۵/۱۰/۱۵ ۱۶:۳۰\n\n"
        "📅 تاریخ میلادی:\n"
        "2027-03-20 16:30\n\n"
        "📅 ساعت با AM/PM:\n"
        "2027-03-20 4:30 PM\n\n"
        "برای لغو فرایند، دکمه لغو عملیات را بزن.",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        get_event_date,
        bot,
        title,
        description,
        instructor
    )

def parse_event_datetime(date_text):
    date_text = normalize_digits(date_text)
    date_part, time_part = date_text.split(maxsplit=1)

    iran_timezone = ZoneInfo("Asia/Tehran")

    # تاریخ شمسی
    if "/" in date_part:
        year, month, day = map(int, date_part.split("/"))

        parsed_time = None

        for fmt in ("%H:%M", "%I:%M %p"):
            try:
                parsed_time = datetime.strptime(time_part.upper(), fmt)
                break
            except ValueError:
                continue

        if parsed_time is None:
            raise ValueError("Invalid time")

        jalali_date = jdatetime.datetime(
            year, month, day,
            parsed_time.hour,
            parsed_time.minute
        )

        return jalali_date.togregorian().replace(
            tzinfo=iran_timezone
        )

    # تاریخ میلادی
    for fmt in (
        "%Y-%m-%d %H:%M",
        "%Y-%m-%d %I:%M %p"
    ):
        try:
            return datetime.strptime(
                date_text.upper(), fmt
            ).replace(tzinfo=iran_timezone)
        except ValueError:
            continue

    raise ValueError("Invalid date")

def get_event_date(message, bot, title, description, instructor):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    # بررسی لغو عملیات
    if message.text and message.text.strip() in [
        "/cancel",
        "❌ لغو عملیات"
    ]:
        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    if not message.text:
        msg = bot.send_message(
            message.chat.id,
            "لطفاً تاریخ و ساعت را به‌صورت متنی وارد کن.",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_date,
            bot,
            title,
            description,
            instructor
        )
        return

    date_text = normalize_digits(message.text.strip())

    try:
        event_date = parse_event_datetime(date_text)
    except ValueError:
        event_date = None

    if event_date is None or event_date <= datetime.now(ZoneInfo("Asia/Tehran")):

        msg = bot.send_message(
            message.chat.id,
            "❌ تاریخ یا ساعت معتبر نیست یا در گذشته قرار دارد.\n\n"
            "چند نمونه قابل قبول:\n"
            "2027-03-20 16:30\n"
            "2027/03/20 16:30\n"
            "2027-03-20 4:30 PM\n"
            "۱۴۰۶/۰۱/۲۰ ۱۶:۳۰\n\n"
            "لطفاً دوباره وارد کن یا دکمه لغو عملیات را بزن.",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_date,
            bot,
            title,
            description,
            instructor
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "✅ تاریخ و ساعت دریافت شد.\n\n"
        "حالا ظرفیت رویداد را به‌صورت عدد وارد کن:",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        get_event_capacity,
        bot,
        title,
        description,
        instructor,
        event_date
    )

def get_event_capacity(
    message,
    bot,
    title,
    description,
    instructor,
    event_date
):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    # بررسی لغو عملیات
    if message.text and message.text.strip() in [
        "/cancel",
        "❌ لغو عملیات"
    ]:
        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    if not message.text:
        msg = bot.send_message(
            message.chat.id,
            "لطفاً ظرفیت را به‌صورت عدد وارد کن.",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_capacity,
            bot,
            title,
            description,
            instructor,
            event_date
        )
        return

    try:
        capacity = int(normalize_digits(message.text.strip()))

        if capacity <= 0:
            raise ValueError

    except ValueError:
        msg = bot.send_message(
            message.chat.id,
            "❌ ظرفیت باید عدد صحیح بزرگ‌تر از صفر باشد.\n"
            "مثلاً: 50",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_capacity,
            bot,
            title,
            description,
            instructor,
            event_date
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "✅ ظرفیت دریافت شد.\n\n"
        "حالا لینک برگزاری رویداد را وارد کن:",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        get_event_link,
        bot,
        title,
        description,
        instructor,
        event_date,
        capacity
    )

def get_event_link(
    message,
    bot,
    title,
    description,
    instructor,
    event_date,
    capacity
):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    # بررسی لغو عملیات
    if message.text and message.text.strip() in [
        "/cancel",
        "❌ لغو عملیات"
    ]:
        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    if not message.text:
        msg = bot.send_message(
            message.chat.id,
            "لطفاً لینک را به‌صورت متنی وارد کن.",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_link,
            bot,
            title,
            description,
            instructor,
            event_date,
            capacity
        )
        return

    meeting_link = message.text.strip()

    if not meeting_link.startswith(("http://", "https://")):
        msg = bot.send_message(
            message.chat.id,
            "❌ لینک معتبر نیست.\n\n"
            "لطفاً لینکی وارد کن که با http:// یا https:// شروع شود:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_link,
            bot,
            title,
            description,
            instructor,
            event_date,
            capacity
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "✅ لینک دریافت شد.\n\n"
        "حالا هزینه ثبت‌نام رویداد را به تومان وارد کن:\n\n"
        "برای رویداد رایگان عدد 0 را وارد کن.",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        get_event_price,
        bot,
        title,
        description,
        instructor,
        event_date,
        capacity,
        meeting_link
    )


def get_event_price(
    message,
    bot,
    title,
    description,
    instructor,
    event_date,
    capacity,
    meeting_link
):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    # بررسی لغو عملیات
    if message.text and message.text.strip() in [
        "/cancel",
        "❌ لغو عملیات"
    ]:
        pending_events.pop(
            (message.chat.id, message.from_user.id),
            None
        )

        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    if not message.text:
        msg = bot.send_message(
            message.chat.id,
            "لطفاً هزینه را به‌صورت عدد وارد کن.",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_price,
            bot,
            title,
            description,
            instructor,
            event_date,
            capacity,
            meeting_link
        )
        return

    try:
        price = int(normalize_digits(message.text.strip()))

        if price < 0:
            raise ValueError

    except ValueError:
        msg = bot.send_message(
            message.chat.id,
            "❌ هزینه باید عدد صحیح بزرگ‌تر یا مساوی صفر باشد.\n\n"
            "مثلاً: 500000\n"
            "برای رویداد رایگان: 0",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_event_price,
            bot,
            title,
            description,
            instructor,
            event_date,
            capacity,
            meeting_link
        )
        return

    pending_events[(message.chat.id, message.from_user.id)] = {
        "title": title,
        "description": description,
        "instructor": instructor,
        "event_date": event_date,
        "capacity": capacity,
        "meeting_link": meeting_link,
        "price": price
    }

    local_event_date = event_date.astimezone(
        ZoneInfo("Asia/Tehran")
    ).replace(tzinfo=None)

    jalali_date = jdatetime.datetime.fromgregorian(
        datetime=local_event_date
    )

    markup = types.InlineKeyboardMarkup(row_width=2)

    confirm_button = types.InlineKeyboardButton(
        "✅ تأیید ایجاد",
        callback_data="confirm_create_event"
    )

    cancel_button = types.InlineKeyboardButton(
        "❌ لغو",
        callback_data="cancel_create_event"
    )

    markup.add(confirm_button, cancel_button)

    msg = bot.send_message(
        message.chat.id,
        "📋 لطفاً اطلاعات رویداد را بررسی کن:\n\n"
        f"📌 عنوان: {title}\n"
        f"📝 توضیحات: {description}\n"
        f"👨‍🏫 مدرس: {instructor}\n"
        f"📅 تاریخ شمسی: {jalali_date.strftime('%Y/%m/%d %H:%M')}\n"
        f"📅 تاریخ میلادی: {event_date.strftime('%Y-%m-%d %H:%M')}\n"
        f"👥 ظرفیت: {capacity}\n"
        f"🔗 لینک: {meeting_link}\n"
        f"💰 هزینه: {price:,} تومان\n\n"
        "آیا ایجاد این رویداد را تأیید می‌کنی؟",
        reply_markup=markup
    )

    # حفظ کیبورد لغو در مرحله تأیید
    bot.register_next_step_handler(
    msg,
    handle_event_confirmation_message,
    bot
)



def show_announcements_for_management(bot, message):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    db = SessionLocal()

    try:
        announcements = db.query(Announcement).filter(
            Announcement.is_active == True
        ).order_by(Announcement.created_at.desc()).all()

        keyboard = types.InlineKeyboardMarkup()

        if not announcements:
            bot.send_message(
                message.chat.id,
                "در حال حاضر اطلاعیه فعالی وجود ندارد.",
                reply_markup=get_admin_cancel_keyboard()
            )
            return

        for announcement in announcements:

            button = types.InlineKeyboardButton(
                text=f"📢 {announcement.title}",
                callback_data=f"manage_announcement_{announcement.id}"
            )

            keyboard.add(button)

        # دکمه لغو عملیات
        cancel_button = types.InlineKeyboardButton(
            text="❌ لغو عملیات",
            callback_data="cancel_announcement_management"
        )

        keyboard.add(cancel_button)

        bot.send_message(
            message.chat.id,
            "اطلاعیه‌ای را برای مدیریت انتخاب کن:",
            reply_markup=keyboard
        )

    finally:
        db.close()



def show_inactive_announcements(bot, message):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    db = SessionLocal()

    try:
        announcements = db.query(Announcement).filter(
            Announcement.is_active == False
        ).order_by(
            Announcement.created_at.desc()
        ).all()

        if not announcements:

            show_admin_panel_after_cancel(
                bot,
                message.chat.id,
                "هیچ اطلاعیه غیرفعالی وجود ندارد."
            )
            return

        keyboard = types.InlineKeyboardMarkup()

        for announcement in announcements:

            button = types.InlineKeyboardButton(
                text=f"📢 {announcement.title}",
                callback_data=f"reactivate_announcement_{announcement.id}"
            )

            keyboard.add(button)

        bot.send_message(
            message.chat.id,
            "اطلاعیه‌ای را برای فعال‌سازی مجدد انتخاب کن:",
            reply_markup=keyboard
        )

        # نمایش دکمه لغو عملیات
        bot.send_message(
                message.chat.id,
            "❌ لغو عملیات:",
            reply_markup=get_admin_cancel_keyboard()
        )
        
    finally:
        db.close()

def reactivate_announcement(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    announcement_id = int(
        call.data.replace("reactivate_announcement_", "")
    )

    db = SessionLocal()

    try:
        announcement = db.query(Announcement).filter(
            Announcement.id == announcement_id
        ).first()

        if not announcement:
            bot.answer_callback_query(
                call.id,
                "اطلاعیه پیدا نشد."
            )
            return

        announcement.is_active = True

        db.commit()

        bot.answer_callback_query(
            call.id,
            "اطلاعیه دوباره فعال شد."
        )

        bot.send_message(
            call.message.chat.id,
            f"✅ اطلاعیه «{announcement.title}» دوباره فعال شد."
        )

    except Exception as e:
        db.rollback()

        bot.answer_callback_query(
            call.id,
            "خطا در فعال‌سازی اطلاعیه."
        )

        print(f"Reactivate announcement error: {e}")

    finally:
        db.close()


def show_events_for_management(bot, message):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    db = SessionLocal()

    try:
        events = db.query(Event).filter(
            Event.is_active == True
        ).order_by(Event.event_date.asc()).all()

        keyboard = types.InlineKeyboardMarkup()

        if not events:
            bot.send_message(
                message.chat.id,
                "در حال حاضر رویداد فعالی برای مدیریت وجود ندارد.",
                reply_markup=get_admin_cancel_keyboard()
            )
            return

        for event in events:
            button = types.InlineKeyboardButton(
                text=f"📌 {event.title}",
                callback_data=f"manage_event_{event.id}"
            )
            keyboard.add(button)

        cancel_button = types.InlineKeyboardButton(
            text="❌ لغو عملیات",
            callback_data="cancel_event_management"
        )
        keyboard.add(cancel_button)

        bot.send_message(
            message.chat.id,
            "رویدادی را برای مدیریت انتخاب کن:",
            reply_markup=keyboard
        )

    finally:
        db.close()
    

def show_event_management_menu(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز",
            show_alert=True
        )
        return

    event_id = int(
        call.data.replace("manage_event_", "")
    )

    db = SessionLocal()

    try:
        event = db.query(Event).filter(
            Event.id == event_id
        ).first()

        if not event:
            bot.answer_callback_query(
                call.id,
                "رویداد پیدا نشد.",
                show_alert=True
            )
            return

        keyboard = types.InlineKeyboardMarkup()

        edit_button = types.InlineKeyboardButton(
            "✏️ ویرایش رویداد",
            callback_data=f"edit_event_{event.id}"
        )

        deactivate_button = types.InlineKeyboardButton(
            "🚫 غیرفعال کردن رویداد",
            callback_data=f"deactivate_event_{event.id}"
        )

        cancel_button = types.InlineKeyboardButton(
            "❌ لغو عملیات",
            callback_data="cancel_event_management"
        )

        keyboard.add(edit_button)
        keyboard.add(deactivate_button)
        keyboard.add(cancel_button)

        bot.send_message(
            call.message.chat.id,
            f"⚙️ مدیریت رویداد:\n\n"
            f"📌 عنوان: {event.title}\n"
            f"👨‍🏫 مدرس: {event.instructor}\n"
            f"💰 هزینه: {event.price:,.0f} تومان",
            reply_markup=keyboard
        )

        bot.send_message(
            call.message.chat.id,
            "برای لغو عملیات از دکمه زیر استفاده کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.answer_callback_query(call.id)

    finally:
        db.close()
def show_announcement_management_menu(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    announcement_id = int(
        call.data.replace("manage_announcement_", "")
    )

    db = SessionLocal()

    try:
        announcement = db.query(Announcement).filter(
            Announcement.id == announcement_id
        ).first()

        if not announcement:
            bot.answer_callback_query(
                call.id,
                "اطلاعیه پیدا نشد."
            )
            return

        keyboard = types.InlineKeyboardMarkup()

        edit_button = types.InlineKeyboardButton(
            "✏️ ویرایش اطلاعیه",
            callback_data=f"edit_announcement_{announcement.id}"
        )

        keyboard.add(edit_button)

        deactivate_button = types.InlineKeyboardButton(
            "🚫 غیرفعال کردن اطلاعیه",
            callback_data=f"deactivate_announcement_{announcement.id}"
        )

        keyboard.add(deactivate_button)

        bot.send_message(
            call.message.chat.id,
            f"📢 مدیریت اطلاعیه:\n\n"
            f"📌 عنوان: {announcement.title}\n\n"
            f"📝 متن:\n{announcement.content}",
            reply_markup=keyboard
        )

        bot.send_message(
            call.message.chat.id,
            "برای لغو عملیات از دکمه زیر استفاده کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.answer_callback_query(call.id)

    finally:
        db.close()


def show_announcement_edit_menu(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    announcement_id = int(
        call.data.replace("edit_announcement_", "")
    )

    keyboard = types.InlineKeyboardMarkup()

    title_button = types.InlineKeyboardButton(
        "✏️ ویرایش عنوان",
        callback_data=f"edit_announcement_title_{announcement_id}"
    )

    content_button = types.InlineKeyboardButton(
        "📝 ویرایش متن",
        callback_data=f"edit_announcement_content_{announcement_id}"
    )

    photo_button = types.InlineKeyboardButton(
        "🖼️ تغییر تصویر",
        callback_data=f"edit_announcement_photo_{announcement_id}"
    )

    keyboard.add(title_button)
    keyboard.add(content_button)
    keyboard.add(photo_button)

    bot.send_message(
        call.message.chat.id,
        "کدام بخش اطلاعیه را می‌خواهی ویرایش کنی؟",
        reply_markup=keyboard
    )

    bot.send_message(
        call.message.chat.id,
        "برای لغو عملیات از دکمه زیر استفاده کن:",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.answer_callback_query(call.id)
def start_edit_announcement_title(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    announcement_id = int(
        call.data.replace("edit_announcement_title_", "")
    )

    msg = bot.send_message(
        call.message.chat.id,
        "عنوان جدید اطلاعیه را ارسال کن:",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        save_announcement_title,
        bot,
        announcement_id
    )

    bot.answer_callback_query(call.id)


def save_announcement_title(message, bot, announcement_id):

    if not is_admin(message.from_user.id):
        return

    # بررسی لغو عملیات
    if message.text and message.text.strip() == "❌ لغو عملیات":

        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    new_title = message.text.strip() if message.text else ""

    if not new_title:

        msg = bot.send_message(
            message.chat.id,
            "عنوان نمی‌تواند خالی باشد. دوباره عنوان را ارسال کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            save_announcement_title,
            bot,
            announcement_id
        )
        return

    if len(new_title) > 200:

        msg = bot.send_message(
            message.chat.id,
            "عنوان نباید بیشتر از ۲۰۰ کاراکتر باشد. دوباره ارسال کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            save_announcement_title,
            bot,
            announcement_id
        )
        return

    db = SessionLocal()

    try:
        announcement = db.query(Announcement).filter(
            Announcement.id == announcement_id
        ).first()

        if not announcement:
            bot.send_message(
                message.chat.id,
                "اطلاعیه پیدا نشد.",
                reply_markup=types.ReplyKeyboardRemove()
            )
            return

        announcement.title = new_title

        db.commit()

        show_admin_panel_after_cancel(
    bot,
    message.chat.id,
    "✅ عنوان اطلاعیه با موفقیت ویرایش شد."
)

    except Exception as e:
        db.rollback()
        print(f"Edit announcement title error: {e}")

        bot.send_message(
            message.chat.id,
            "❌ خطا در ویرایش عنوان اطلاعیه.",
            reply_markup=types.ReplyKeyboardRemove()
        )

    finally:
        db.close()

def start_edit_announcement_content(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    announcement_id = int(
        call.data.replace("edit_announcement_content_", "")
    )

    msg = bot.send_message(
        call.message.chat.id,
        "متن جدید اطلاعیه را ارسال کن:",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        save_announcement_content,
        bot,
        announcement_id
    )

    bot.answer_callback_query(call.id)


def save_announcement_content(message, bot, announcement_id):

    if not is_admin(message.from_user.id):
        return

    # بررسی لغو عملیات
    if message.text and message.text.strip() == "❌ لغو عملیات":

        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    new_content = message.text.strip() if message.text else ""

    if not new_content:

        msg = bot.send_message(
            message.chat.id,
            "متن اطلاعیه نمی‌تواند خالی باشد. دوباره ارسال کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            save_announcement_content,
            bot,
            announcement_id
        )
        return

    db = SessionLocal()

    try:
        announcement = db.query(Announcement).filter(
            Announcement.id == announcement_id
        ).first()

        if not announcement:
            bot.send_message(
                message.chat.id,
                "اطلاعیه پیدا نشد.",
                reply_markup=types.ReplyKeyboardRemove()
            )
            return

        announcement.content = new_content

        db.commit()

        show_admin_panel_after_cancel(
    bot,
    message.chat.id,
    "✅ متن اطلاعیه با موفقیت ویرایش شد."
)
    except Exception as e:
        db.rollback()

        print(f"Edit announcement content error: {e}")

        bot.send_message(
            message.chat.id,
            "❌ خطا در ویرایش متن اطلاعیه.",
            reply_markup=types.ReplyKeyboardRemove()
        )

    finally:
        db.close()


def start_edit_announcement_photo(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    announcement_id = int(
        call.data.replace("edit_announcement_photo_", "")
    )

    msg = bot.send_message(
        call.message.chat.id,
        "تصویر جدید اطلاعیه را ارسال کن.\n"
        "برای حذف تصویر فعلی، عبارت «حذف تصویر» را بفرست.",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        save_announcement_photo,
        bot,
        announcement_id
    )

    bot.answer_callback_query(call.id)


def save_announcement_photo(message, bot, announcement_id):

    if not is_admin(message.from_user.id):
        return

    # بررسی لغو عملیات
    if message.text and message.text.strip() == "❌ لغو عملیات":

        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    if message.text and message.text.strip() == "حذف تصویر":
        new_photo_file_id = None

    elif message.photo:
        new_photo_file_id = message.photo[-1].file_id

    else:
        msg = bot.send_message(
            message.chat.id,
            "❌ ورودی نامعتبر است.\n"
            "لطفاً یک تصویر ارسال کن یا عبارت «حذف تصویر» را بفرست:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            save_announcement_photo,
            bot,
            announcement_id
        )
        return

    db = SessionLocal()

    try:
        announcement = db.query(Announcement).filter(
            Announcement.id == announcement_id
        ).first()

        if not announcement:
            bot.send_message(
                message.chat.id,
                "اطلاعیه پیدا نشد.",
                reply_markup=types.ReplyKeyboardRemove()
            )
            return

        announcement.photo_file_id = new_photo_file_id

        db.commit()

        if new_photo_file_id is None:
            show_admin_panel_after_cancel(
    bot,
    message.chat.id,
    "✅ تصویر اطلاعیه با موفقیت حذف شد."
)
        else:
            show_admin_panel_after_cancel(
    bot,
    message.chat.id,
    "✅ تصویر اطلاعیه با موفقیت تغییر کرد."
)

    except Exception as e:
        db.rollback()

        print(f"Edit announcement photo error: {e}")

        bot.send_message(
            message.chat.id,
            "❌ خطا در تغییر تصویر اطلاعیه.",
            reply_markup=types.ReplyKeyboardRemove()
        )

    finally:
        db.close()


def show_edit_event_menu(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز",
            show_alert=True
        )
        return

    event_id = int(
        call.data.replace("edit_event_", "")
    )

    keyboard = types.InlineKeyboardMarkup()

    fields = {
        "عنوان": "title",
        "توضیحات": "description",
        "مدرس": "instructor",
        "تاریخ و ساعت": "event_date",
        "ظرفیت": "capacity",
        "لینک جلسه": "meeting_link",
        "هزینه": "price"
    }

    for label, field in fields.items():

        button = types.InlineKeyboardButton(
            f"✏️ ویرایش {label}",
            callback_data=f"edit_field_{field}_{event_id}"
        )

        keyboard.add(button)

    bot.send_message(
        call.message.chat.id,
        "📝 کدام بخش رویداد را می‌خواهید ویرایش کنید؟",
        reply_markup=keyboard
    )

    bot.send_message(
        call.message.chat.id,
        "برای لغو عملیات از دکمه زیر استفاده کن:",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.answer_callback_query(call.id)


def request_event_field_value(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    data = call.data.replace("edit_field_", "", 1)

    field, event_id = data.rsplit("_", 1)
    event_id = int(event_id)

    field_names = {
        "title": "عنوان",
        "description": "توضیحات",
        "instructor": "مدرس",
        "event_date": "تاریخ و ساعت",
        "capacity": "ظرفیت",
        "meeting_link": "لینک جلسه",
        "price": "هزینه"
    }

    if field not in field_names:
        bot.answer_callback_query(
            call.id,
            "فیلد نامعتبر است."
        )
        return

    db = SessionLocal()

    try:
        event = db.query(Event).filter(
            Event.id == event_id
        ).first()

        if not event:
            bot.answer_callback_query(
                call.id,
                "رویداد پیدا نشد."
            )
            return

        msg = bot.send_message(
            call.message.chat.id,
            f"مقدار جدید {field_names[field]} را وارد کنید:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            save_event_field_value,
            bot,
            event_id,
            field
        )

        bot.answer_callback_query(call.id)

    finally:
        db.close()

def save_event_field_value(
    message,
    bot,
    event_id,
    field
):

    if not is_admin(message.from_user.id):
        return

    # بررسی لغو عملیات
    if message.text and message.text.strip() == "❌ لغو عملیات":

        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    if not message.text:

        msg = bot.send_message(
            message.chat.id,
            "❌ لطفاً مقدار را به‌صورت متنی وارد کنید:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            save_event_field_value,
            bot,
            event_id,
            field
        )
        return

    value = message.text.strip()

    try:

        if field == "event_date":

            value = normalize_digits(value)

            value = parse_event_datetime(value)

            if value <= datetime.now(
                ZoneInfo("Asia/Tehran")
            ):
                raise ValueError

        elif field == "capacity":

            value = int(normalize_digits(value))

            if value <= 0:
                raise ValueError

        elif field == "price":

            value = int(normalize_digits(value))

            if value < 0:
                raise ValueError

        elif field == "meeting_link":

            if not value.startswith(("http://", "https://")):
                raise ValueError

    except ValueError:

        msg = bot.send_message(
            message.chat.id,
            "❌ مقدار واردشده معتبر نیست.\n"
            "لطفاً دوباره مقدار صحیح را وارد کنید:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            save_event_field_value,
            bot,
            event_id,
            field
        )

        return

    db = SessionLocal()

    try:

        event = db.query(Event).filter(
            Event.id == event_id
        ).first()

        if not event:

            show_admin_panel_after_cancel(
                bot,
                message.chat.id,
                "❌ رویداد پیدا نشد."
            )

            return

        setattr(event, field, value)

        db.commit()

    except Exception as e:

        db.rollback()

        show_admin_panel_after_cancel(
            bot,
            message.chat.id,
            f"❌ خطا در ذخیره اطلاعات: {e}"
        )

        return

    finally:
        db.close()

    show_admin_panel_after_cancel(
        bot,
        message.chat.id,
        "✅ اطلاعات رویداد با موفقیت ویرایش شد."
    )


def deactivate_event_handler(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    event_id = int(
        call.data.replace("deactivate_event_", "")
    )

    result = deactivate_event(event_id)

    if result:
        bot.answer_callback_query(
            call.id,
            "رویداد غیرفعال شد."
        )

        bot.send_message(
            call.message.chat.id,
            "✅ رویداد با موفقیت غیرفعال شد."
        )

    else:
        bot.answer_callback_query(
            call.id,
            "رویداد پیدا نشد یا قبلاً غیرفعال شده است."
        )

def show_inactive_events(bot, message):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    events = get_inactive_events()

    if not events:

        show_admin_panel_after_cancel(
            bot,
            message.chat.id,
            "هیچ رویداد غیرفعالی وجود ندارد."
        )
        return

    keyboard = types.InlineKeyboardMarkup()

    for event in events:

        button = types.InlineKeyboardButton(
            f"📁 {event.title}",
            callback_data=f"reactivate_event_{event.id}"
        )

        keyboard.add(button)

    bot.send_message(
        message.chat.id,
        "📁 رویدادهای غیرفعال:\n\n"
        "برای فعال‌سازی مجدد، رویداد موردنظر را انتخاب کنید:",
        reply_markup=keyboard
    )

    # نمایش دکمه لغو عملیات
    # نمایش کیبورد لغو عملیات
    bot.send_message(
        message.chat.id,
    "❌ لغو عملیات:",
    reply_markup=get_admin_cancel_keyboard()
)



def reactivate_event_handler(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    event_id = int(
        call.data.replace("reactivate_event_", "")
    )

    result = reactivate_event(event_id)

    if result:
        bot.answer_callback_query(
            call.id,
            "رویداد فعال شد."
        )

        bot.send_message(
            call.message.chat.id,
            "✅ رویداد با موفقیت دوباره فعال شد."
        )

    else:
        bot.answer_callback_query(
            call.id,
            "رویداد پیدا نشد."
        )



def confirm_create_event_callback(bot, call, event_data):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز",
            show_alert=True
        )
        return

    try:
        event = create_event(**event_data)

        bot.answer_callback_query(
            call.id,
            "رویداد با موفقیت ایجاد شد."
        )

        bot.edit_message_text(
            "✅ رویداد با موفقیت ایجاد شد!\n\n"
            f"📌 عنوان: {event.title}\n"
            f"👨‍🏫 مدرس: {event.instructor}\n"
            f"👥 ظرفیت: {event.capacity}\n"
            f"💰 هزینه: {event.price:,} تومان",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id
        )

    except Exception as e:
        print(f"Error creating event: {e}")

        bot.answer_callback_query(
            call.id,
            "خطا هنگام ایجاد رویداد",
            show_alert=True
        )




def confirm_create_event_callback(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز",
            show_alert=True
        )
        return

    # پاک کردن مرحله متنی قبلی
    bot.clear_step_handler_by_chat_id(
        call.message.chat.id
    )

    key = (call.message.chat.id, call.from_user.id)
    event_data = pending_events.pop(key, None)

    if event_data is None:
        bot.answer_callback_query(
            call.id,
            "اطلاعات رویداد پیدا نشد یا قبلاً پردازش شده است.",
            show_alert=True
        )
        return

    try:
        create_event(**event_data)

        bot.edit_message_text(
            "✅ رویداد با موفقیت ایجاد شد.",
            chat_id=call.message.chat.id,
            message_id=call.message.message_id
        )

        bot.send_message(
            call.message.chat.id,
            "🛠️ عملیات ایجاد رویداد با موفقیت به پایان رسید.",
            reply_markup=types.ReplyKeyboardRemove()
        )

        bot.answer_callback_query(call.id)

    except Exception as e:
        bot.send_message(
            call.message.chat.id,
            f"❌ خطا در ایجاد رویداد: {e}"
        )


def cancel_create_event_callback(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز",
            show_alert=True
        )
        return

    # پاک کردن مرحله متنی قبلی
    bot.clear_step_handler_by_chat_id(
        call.message.chat.id
    )

    key = (call.message.chat.id, call.from_user.id)
    event_data = pending_events.pop(key, None)

    if event_data is None:
        bot.answer_callback_query(
            call.id,
            "این فرایند قبلاً لغو یا تکمیل شده است.",
            show_alert=True
        )
        return

    bot.edit_message_text(
        "❌ ایجاد رویداد لغو شد.",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id
    )

    show_admin_panel_after_cancel(
        bot,
        call.message.chat.id
    )

    bot.answer_callback_query(call.id)


def handle_event_confirmation_message(message, bot):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    if message.text and message.text.strip() in [
        "/cancel",
        "❌ لغو عملیات"
    ]:

        pending_events.pop(
            (message.chat.id, message.from_user.id),
            None
        )

        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "⚠️ لطفاً برای ادامه از دکمه‌های تأیید یا لغو استفاده کن.\n\n"
        "برای لغو عملیات، دکمه زیر را بزن:",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        handle_event_confirmation_message,
        bot
    )


def start_create_announcement(bot, message):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "➕ ایجاد اطلاعیه جدید\n\n"
        "عنوان اطلاعیه را وارد کن:",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        get_announcement_title,
        bot
    )


def get_announcement_title(message, bot):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    if message.text and message.text.strip() in [
        "/cancel",
        "❌ لغو عملیات"
    ]:
        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    if not message.text:
        msg = bot.send_message(
            message.chat.id,
            "لطفاً عنوان اطلاعیه را به‌صورت متنی وارد کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_announcement_title,
            bot
        )
        return

    title = message.text.strip()

    if not title:
        msg = bot.send_message(
            message.chat.id,
            "عنوان نمی‌تواند خالی باشد. دوباره وارد کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_announcement_title,
            bot
        )
        return

    if len(title) > 200:
        msg = bot.send_message(
            message.chat.id,
            "عنوان حداکثر می‌تواند ۲۰۰ کاراکتر باشد. دوباره وارد کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_announcement_title,
            bot
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "متن اطلاعیه را وارد کن:",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        get_announcement_content,
        bot,
        title
    )
def get_announcement_content(message, bot, title):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    if message.text and message.text.strip() in [
        "/cancel",
        "❌ لغو عملیات"
    ]:
        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    if not message.text:
        msg = bot.send_message(
            message.chat.id,
            "لطفاً متن اطلاعیه را به‌صورت متنی وارد کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_announcement_content,
            bot,
            title
        )
        return

    content = message.text.strip()

    if not content:
        msg = bot.send_message(
            message.chat.id,
            "متن اطلاعیه نمی‌تواند خالی باشد. دوباره وارد کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_announcement_content,
            bot,
            title
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "اگر اطلاعیه تصویر یا پوستر دارد، آن را ارسال کن.\n"
        "در غیر این صورت عبارت «بدون تصویر» را بفرست.",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        get_announcement_photo,
        bot,
        title,
        content
    )

def get_announcement_photo(message, bot, title, content):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    if message.text and message.text.strip() in [
        "/cancel",
        "❌ لغو عملیات"
    ]:
        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    photo_file_id = None

    if message.photo:
        photo_file_id = message.photo[-1].file_id

    elif message.text and message.text.strip() == "بدون تصویر":
        photo_file_id = None

    else:
        msg = bot.send_message(
            message.chat.id,
            "لطفاً یک تصویر ارسال کن یا عبارت «بدون تصویر» را بفرست.",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_announcement_photo,
            bot,
            title,
            content
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "نوع اطلاعیه را انتخاب کن:\n\n"
        "1️⃣ عمومی (نمایش برای همه کاربران)\n"
        "2️⃣ اختصاصی رویداد (نمایش فقط برای ثبت‌نام‌کنندگان تأییدشده)\n\n"
        "لطفاً عدد ۱ یا ۲ را ارسال کن:",
        reply_markup=get_admin_cancel_keyboard()
    )

    bot.register_next_step_handler(
        msg,
        get_announcement_type,
        bot,
        title,
        content,
        photo_file_id
    )
def get_announcement_type(message, bot, title, content, photo_file_id):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    if message.text and message.text.strip() in [
        "/cancel",
        "❌ لغو عملیات"
    ]:
        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    choice = message.text.strip() if message.text else ""

    if choice not in ["1", "2", "۱", "۲"]:
        msg = bot.send_message(
            message.chat.id,
            "❌ انتخاب نامعتبر است.\n"
            "لطفاً عدد ۱ یا ۲ را ارسال کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_announcement_type,
            bot,
            title,
            content,
            photo_file_id
        )
        return

    # اطلاعیه عمومی
    if choice in ["1", "۱"]:

        db = SessionLocal()

        try:
            announcement = Announcement(
                title=title,
                content=content,
                photo_file_id=photo_file_id,
                event_id=None,
                is_active=True
            )

            db.add(announcement)
            db.commit()

            result_message = "✅ اطلاعیه عمومی با موفقیت ایجاد شد."

        except Exception as error:
            db.rollback()
            print(f"Announcement creation error: {error}")

            result_message = "❌ هنگام ذخیره اطلاعیه خطایی رخ داد."

        finally:
            db.close()

        show_admin_panel_after_cancel(
            bot,
            message.chat.id,
            result_message
        )

    # اطلاعیه اختصاصی رویداد
    elif choice in ["2", "۲"]:

        db = SessionLocal()

        try:
            events = db.query(Event).filter(
                Event.is_active == True
            ).order_by(
                Event.event_date.asc()
            ).all()

            if not events:
                show_admin_panel_after_cancel(
                    bot,
                    message.chat.id,
                    "❌ هیچ رویداد فعالی برای انتخاب وجود ندارد."
                )
                return

            events_text = (
                "📚 لطفاً شماره رویداد موردنظر را ارسال کن:\n\n"
            )

            event_ids = []

            for index, event in enumerate(events, start=1):
                events_text += f"{index}. {event.title}\n"
                event_ids.append(event.id)

            msg = bot.send_message(
                message.chat.id,
                events_text,
                reply_markup=get_admin_cancel_keyboard()
            )

            bot.register_next_step_handler(
                msg,
                get_announcement_event,
                bot,
                title,
                content,
                photo_file_id,
                event_ids
            )

        finally:
            db.close()

def get_announcement_event(
    message,
    bot,
    title,
    content,
    photo_file_id,
    event_ids
):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    # بررسی لغو عملیات
    if message.text and message.text.strip() in [
        "/cancel",
        "❌ لغو عملیات"
    ]:
        show_admin_panel_after_cancel(
            bot,
            message.chat.id
        )
        return

    # تبدیل اعداد فارسی به انگلیسی
    choice_text = message.text.strip() if message.text else ""

    choice_text = choice_text.translate(
        str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789")
    )

    try:
        choice = int(choice_text)
    except ValueError:
        choice = 0

    if choice < 1 or choice > len(event_ids):
        msg = bot.send_message(
            message.chat.id,
            "❌ شماره واردشده معتبر نیست.\n"
            "لطفاً یکی از شماره‌های فهرست را وارد کن:",
            reply_markup=get_admin_cancel_keyboard()
        )

        bot.register_next_step_handler(
            msg,
            get_announcement_event,
            bot,
            title,
            content,
            photo_file_id,
            event_ids
        )
        return

    event_id = event_ids[choice - 1]

    db = SessionLocal()

    try:
        event = db.query(Event).filter(
            Event.id == event_id,
            Event.is_active == True
        ).first()

        if not event:

            result_message = (
                "❌ رویداد موردنظر پیدا نشد یا غیرفعال شده است."
            )

        else:

            announcement = Announcement(
                title=title,
                content=content,
                photo_file_id=photo_file_id,
                event_id=event.id,
                is_active=True
            )

            db.add(announcement)
            db.commit()

            result_message = (
                "✅ اطلاعیه اختصاصی با موفقیت ایجاد شد.\n\n"
                f"📌 عنوان: {title}\n"
                f"📚 رویداد: {event.title}\n"
                "👥 مخاطبان: ثبت‌نام‌کنندگان تأییدشده"
            )

    except Exception as error:
        db.rollback()

        print(f"Announcement creation error: {error}")

        result_message = (
            "❌ هنگام ذخیره اطلاعیه خطایی رخ داد."
        )

    finally:
        db.close()

    show_admin_panel_after_cancel(
        bot,
        message.chat.id,
        result_message
    )

def show_announcements_to_users(bot, message):

    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.telegram_id == message.from_user.id
        ).first()

        query = db.query(Announcement).filter(
            Announcement.is_active.is_(True)
        )

        # اگر کاربر در دیتابیس وجود نداشته باشد،
        # فقط اطلاعیه‌های عمومی نمایش داده می‌شوند.
        if user:

            confirmed_event_ids = db.query(
                Registration.event_id
            ).filter(
                Registration.user_id == user.id,
                Registration.status == "confirmed"
            )

            query = query.filter(
                or_(
                    Announcement.event_id.is_(None),
                    Announcement.event_id.in_(confirmed_event_ids)
                )
            )

        else:
            query = query.filter(
                Announcement.event_id.is_(None)
            )

        announcements = query.order_by(
            Announcement.created_at.desc()
        ).all()

        if not announcements:
            bot.send_message(
                message.chat.id,
                "📢 در حال حاضر اطلاعیه‌ای برای شما وجود ندارد."
            )
            return

        bot.send_message(
            message.chat.id,
            "📢 اطلاعیه‌های انجمن علمی مهندسی برق:"
        )

        for announcement in announcements:

            text = (
                f"📌 {announcement.title}\n\n"
                f"{announcement.content}"
            )

            if announcement.photo_file_id:
                bot.send_photo(
                    message.chat.id,
                    announcement.photo_file_id
                )

            bot.send_message(
                message.chat.id,
                text
            )

    except Exception as error:
        print(f"Show announcements error: {error}")

        bot.send_message(
            message.chat.id,
            "❌ هنگام دریافت اطلاعیه‌ها خطایی رخ داد."
        )

    finally:
        db.close()



def deactivate_announcement(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    announcement_id = int(
        call.data.replace("deactivate_announcement_", "")
    )

    db = SessionLocal()

    try:
        announcement = db.query(Announcement).filter(
            Announcement.id == announcement_id
        ).first()

        if not announcement:
            bot.answer_callback_query(
                call.id,
                "اطلاعیه پیدا نشد."
            )
            return

        announcement.is_active = False

        db.commit()

        bot.answer_callback_query(
            call.id,
            "اطلاعیه با موفقیت غیرفعال شد."
        )

        bot.send_message(
            call.message.chat.id,
            f"✅ اطلاعیه «{announcement.title}» غیرفعال شد."
        )

    except Exception as e:
        db.rollback()

        bot.answer_callback_query(
            call.id,
            "خطا در غیرفعال‌سازی اطلاعیه."
        )

        print(f"Deactivate announcement error: {e}")

    finally:
        db.close()


def cancel_event_management_callback(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    bot.clear_step_handler_by_chat_id(
        call.message.chat.id
    )

    bot.answer_callback_query(
        call.id,
        "عملیات لغو شد."
    )

    bot.edit_message_text(
        "❌ عملیات مدیریت رویداد لغو شد.",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id
    )

    show_admin_panel_after_cancel(
        bot,
        call.message.chat.id
    )


def cancel_announcement_management_callback(bot, call):

    if not is_admin(call.from_user.id):
        bot.answer_callback_query(
            call.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    bot.clear_step_handler_by_chat_id(
        call.message.chat.id
    )

    bot.answer_callback_query(
        call.id,
        "عملیات لغو شد."
    )

    bot.edit_message_text(
        "❌ عملیات مدیریت اطلاعیه‌ها لغو شد.",
        chat_id=call.message.chat.id,
        message_id=call.message.message_id
    )

    show_admin_panel_after_cancel(
        bot,
        call.message.chat.id
    )