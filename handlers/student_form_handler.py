from database.connection import SessionLocal
from database.models import User , Registration , Event
from services.registration_service import register_user
from services.payment_service import create_payment
from config import ASSOCIATION_CARD_NUMBER , ADMIN_IDS
from database.payment_model import Payment
from telebot import types


from datetime import datetime, timezone

def normalize_digits(value):

    persian_digits = "۰۱۲۳۴۵۶۷۸۹"
    arabic_digits = "٠١٢٣٤٥٦٧٨٩"
    english_digits = "0123456789"

    translation = str.maketrans(
        persian_digits + arabic_digits,
        english_digits + english_digits
    )

    return value.translate(translation)


def start_student_form(bot, message, event_id):

    db = SessionLocal()

    try:
        event = db.query(Event).filter(
            Event.id == event_id,
            Event.is_active == True
        ).first()

        if not event:
            bot.send_message(
                message.chat.id,
                "❌ این رویداد دیگر در دسترس نیست."
            )
            return

        # بررسی زمان شروع رویداد
        now = datetime.now(timezone.utc)

        event_date = event.event_date

        if event_date.tzinfo is None:
            now = now.replace(tzinfo=None)

        if event_date <= now:
            show_main_menu(
                bot,
                message.chat.id,
                "⛔ مهلت ثبت‌نام این رویداد به پایان رسیده است.\n\n"
                "با توجه به شروع رویداد، امکان ثبت‌نام جدید وجود ندارد."
            )
            return

    finally:
        db.close()

    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        one_time_keyboard=False
    )

    keyboard.add(
        types.KeyboardButton("❌ لغو ثبت‌نام")
    )

    msg = bot.send_message(
        message.chat.id,
        "لطفاً نام و نام خانوادگی خود را وارد کنید:",
        reply_markup=keyboard
    )

    bot.register_next_step_handler(
        msg,
        get_full_name,
        bot,
        event_id
    )

def get_full_name(message, bot, event_id):

    if message.text and message.text.strip() == "❌ لغو ثبت‌نام":

        show_main_menu(
        bot,
        message.chat.id,
        "❌ فرایند ثبت‌نام لغو شد.\n\n"
        "به منوی اصلی بازگشتید.\n"
        "برای انجام عملیات دیگری، لطفاً یکی از گزینه‌های زیر را انتخاب کنید."
    )

        return

    if not message.text or not message.text.strip():
        msg = bot.send_message(
            message.chat.id,
            "لطفاً نام و نام خانوادگی خود را به‌صورت متنی وارد کنید:"
        )

        bot.register_next_step_handler(
            msg,
            get_full_name,
            bot,
            event_id
        )
        return

    full_name = message.text.strip()

    msg = bot.send_message(
        message.chat.id,
        "لطفاً شماره دانشجویی خود را وارد کنید:"
    )

    bot.register_next_step_handler(
        msg,
        get_student_id,
        bot,
        event_id,
        full_name
    )

def get_student_id(message, bot, event_id, full_name):

    if message.text and message.text.strip() == "❌ لغو ثبت‌نام":

        show_main_menu(
            bot,
            message.chat.id,
            "❌ فرایند ثبت‌نام لغو شد.\n\n"
            "به منوی اصلی بازگشتید.\n"
            "برای انجام عملیات دیگری، لطفاً یکی از گزینه‌های زیر را انتخاب کنید."
        )
        return

    student_id = message.text.strip() if message.text else ""

    # تبدیل ارقام فارسی و عربی به انگلیسی
    student_id = normalize_digits(student_id)

    if not student_id.isdigit():

        msg = bot.send_message(
            message.chat.id,
            "❌ شماره دانشجویی نامعتبر است.\n"
            "لطفاً فقط عدد وارد کنید:"
        )

        bot.register_next_step_handler(
            msg,
            get_student_id,
            bot,
            event_id,
            full_name
        )
        return

    msg = bot.send_message(
        message.chat.id,
        "لطفاً رشته تحصیلی، نام دانشگاه و سال ورودی خود را وارد کنید:"
    )

    bot.register_next_step_handler(
        msg,
        get_major,
        bot,
        event_id,
        full_name,
        student_id
    )


def get_major(message, bot, event_id, full_name, student_id):

    if message.text and message.text.strip() == "❌ لغو ثبت‌نام":

        show_main_menu(
        bot,
        message.chat.id,
        "❌ فرایند ثبت‌نام لغو شد.\n\n"
        "به منوی اصلی بازگشتید.\n"
        "برای انجام عملیات دیگری، لطفاً یکی از گزینه‌های زیر را انتخاب کنید."
    )

        return

    if not message.text or not message.text.strip():

        msg = bot.send_message(
            message.chat.id,
            "لطفاً رشته تحصیلی، نام دانشگاه و سال ورودی خود را وارد کنید:"
        )

        bot.register_next_step_handler(
            msg,
            get_major,
            bot,
            event_id,
            full_name,
            student_id
        )
        return

    education_info = message.text.strip()

    msg = bot.send_message(
        message.chat.id,
        "لطفاً شماره تلفن همراه خود را وارد کنید:"
    )

    bot.register_next_step_handler(
        msg,
        get_phone_number,
        bot,
        event_id,
        full_name,
        student_id,
        education_info
    )


def get_phone_number(
    message,
    bot,
    event_id,
    full_name,
    student_id,
    education_info
):

    if message.text and message.text.strip() == "❌ لغو ثبت‌نام":

        show_main_menu(
            bot,
            message.chat.id,
            "❌ فرایند ثبت‌نام لغو شد.\n\n"
            "به منوی اصلی بازگشتید.\n"
            "برای انجام عملیات دیگری، لطفاً یکی از گزینه‌های زیر را انتخاب کنید."
        )
        return

    phone_number = message.text.strip() if message.text else ""

    # تبدیل ارقام فارسی و عربی به انگلیسی
    phone_number = normalize_digits(phone_number)

    if not phone_number.isdigit():

        msg = bot.send_message(
            message.chat.id,
            "❌ شماره تلفن نامعتبر است.\n"
            "لطفاً شماره تلفن همراه خود را فقط با عدد وارد کنید:"
        )

        bot.register_next_step_handler(
            msg,
            get_phone_number,
            bot,
            event_id,
            full_name,
            student_id,
            education_info
        )
        return

    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        one_time_keyboard=False
    )

    keyboard.add(
        types.KeyboardButton("❌ لغو ثبت‌نام")
    )

    msg = bot.send_message(
        message.chat.id,
        "لطفاً آدرس ایمیل خود را وارد کنید.\n\n"
        "در صورت تمایل نداشتن به ثبت ایمیل، عبارت «بدون ایمیل» را ارسال کنید.",
        reply_markup=keyboard
    )

    bot.register_next_step_handler(
        msg,
        get_email,
        bot,
        event_id,
        full_name,
        student_id,
        education_info,
        phone_number
    )




def get_email(message, bot, event_id, full_name, student_id, education_info, phone_number):

    if message.text and message.text.strip() == "❌ لغو ثبت‌نام":

        show_main_menu(
        bot,
        message.chat.id,
        "❌ فرایند ثبت‌نام لغو شد.\n\n"
        "به منوی اصلی بازگشتید.\n"
        "برای انجام عملیات دیگری، لطفاً یکی از گزینه‌های زیر را انتخاب کنید."
    )

        return

    if not message.text or not message.text.strip():
        email = None
    elif message.text.strip() == "بدون ایمیل":
        email = None
    else:
        email = message.text.strip()

    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.telegram_id == message.from_user.id
        ).first()

        if not user:
            bot.send_message(
                message.chat.id,
                "ابتدا باید دستور /start را اجرا کنید."
            )
            return

        result = register_user(
            user_id=user.id,
            event_id=event_id,
            full_name=full_name,
            student_id=student_id,
            major=education_info,
            phone_number=phone_number,
            email=email
        )

        if result == "success":

            registration = db.query(Registration).filter(
                Registration.user_id == user.id,
                Registration.event_id == event_id
            ).first()

            if not registration:
                bot.send_message(
                    message.chat.id,
                    "ثبت‌نام پیدا نشد."
                )
                return

            payment = create_payment(registration.id)

            if payment == "registration_not_found":
                bot.send_message(
                    message.chat.id,
                    "ثبت‌نام برای ایجاد پرداخت پیدا نشد."
                )
                return
            if payment == "pending_payment_exists":

                bot.send_message(
                message.chat.id,
        "⚠️ برای این ثبت‌نام یک پرداخت در انتظار بررسی وجود دارد.\n"
        "لطفاً منتظر بررسی پرداخت قبلی توسط ادمین باشید."
    )
                return
            keyboard = types.ReplyKeyboardMarkup(
                resize_keyboard=True,
                one_time_keyboard=False
            )

            keyboard.add(
                types.KeyboardButton("❌ لغو ثبت‌نام")
            )

            msg = bot.send_message(
                message.chat.id,
                f"✅ ثبت‌نام اولیه شما با موفقیت انجام شد.\n\n"
                f"💰 مبلغ قابل پرداخت: {payment.amount:,.0f} تومان\n"
                f"💳 شماره کارت انجمن:\n"
                f"{ASSOCIATION_CARD_NUMBER}\n\n"
                f"⚠️ ثبت‌نام شما هنوز نهایی نشده است.\n\n"
                f"لطفاً تصویر رسید پرداخت را ارسال کنید. "
                f"پس از بررسی و تأیید ادمین، ثبت‌نام شما نهایی خواهد شد.",
                reply_markup=keyboard
            )

            bot.register_next_step_handler(
                msg,
                get_payment_receipt,
                bot,
                payment.id
            )


    

        # اطلاع‌رسانی به دانشجو و نمایش منوی اصلی
        elif result == "already_registered":
            show_main_menu(
        bot,
        message.chat.id,
        "⚠️ شما قبلاً برای این رویداد ثبت‌نام کرده‌اید.\n\n"
        "به منوی اصلی بازگشتید."
    )

        elif result == "registration_closed":

           show_main_menu(
        bot,
        message.chat.id,
        "⛔ مهلت ثبت‌نام این وبینار به پایان رسیده است.\n\n"
        "با توجه به شروع وبینار، امکان ثبت‌نام جدید وجود ندارد.\n\n"
        "به منوی اصلی بازگشتید."
    )

        elif result == "event_full":
            bot.send_message(
                message.chat.id,
                "ظرفیت این رویداد تکمیل شده است."
            )

        elif result == "event_not_found":
            bot.send_message(
                message.chat.id,
                "این رویداد دیگر در دسترس نیست."
            )

        else:
            bot.send_message(
                message.chat.id,
                "خطایی در ثبت‌نام رخ داد. لطفاً دوباره تلاش کنید."
            )

    finally:
        db.close()








def get_payment_receipt(message, bot, payment_id):

    if message.text and message.text.strip() == "❌ لغو ثبت‌نام":
        cancel_registration(message, bot, payment_id)
        return

    if not message.photo:
        msg = bot.send_message(
            message.chat.id,
            "لطفاً تصویر رسید پرداخت را به‌صورت عکس ارسال کنید."
        )

        bot.register_next_step_handler(
            msg,
            get_payment_receipt,
            bot,
            payment_id
        )
        return

    receipt_file_id = message.photo[-1].file_id

    db = SessionLocal()

    try:
        payment = db.query(Payment).filter(
            Payment.id == payment_id
        ).first()

        if not payment:
            bot.send_message(
                message.chat.id,
                "اطلاعات پرداخت پیدا نشد."
            )
            return

        registration = db.query(Registration).filter(
            Registration.id == payment.registration_id
        ).first()

        if not registration:
            bot.send_message(
                message.chat.id,
                "اطلاعات ثبت‌نام پیدا نشد."
            )
            return

        user = db.query(User).filter(
            User.id == registration.user_id
        ).first()

        event = db.query(Event).filter(
            Event.id == registration.event_id
        ).first()

        if not user or not event:
            bot.send_message(
                message.chat.id,
                "اطلاعات دانشجو یا رویداد پیدا نشد."
            )
            return

        payment.receipt_file_id = message.photo[-1].file_id
        payment.status = "pending_review"

        db.commit()

        caption = (
            "🔔 درخواست بررسی پرداخت جدید\n\n"
            f"👤 نام دانشجو: {registration.full_name}\n"
            f"🆔 شماره دانشجویی: {registration.student_id}\n"
            f"📚 رشته: {registration.major}\n"
            f"📞 شماره تماس: {registration.phone_number}\n"
            f"📧 ایمیل: {registration.email}\n\n"
            f"📌 رویداد: {event.title}\n"
            f"💰 مبلغ: {payment.amount:,.0f} تومان\n"
        )

        keyboard = types.InlineKeyboardMarkup()

        approve_button = types.InlineKeyboardButton(
            "✅ تأیید پرداخت",
            callback_data=f"approve_payment_{payment.id}"
        )

        reject_button = types.InlineKeyboardButton(
            "❌ رد پرداخت",
            callback_data=f"reject_payment_{payment.id}"
        )

        keyboard.add(approve_button, reject_button)

        for admin_id in ADMIN_IDS:
            try:
                bot.send_photo(
                   admin_id,
                   receipt_file_id,
                   caption=caption,
                   reply_markup=keyboard
        )
            except Exception as e:
                print(f"Error sending receipt to admin {admin_id}: {e}")

        show_main_menu(
    bot,
    message.chat.id,
    "✅ تصویر رسید با موفقیت دریافت شد.\n"
    "اطلاعات پرداخت برای بررسی به ادمین ارسال شد.\n\n"
    "پس از بررسی ادمین، نتیجه به شما اطلاع داده خواهد شد."
)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()



def cancel_registration(message, bot, payment_id):

    db = SessionLocal()

    try:
        payment = db.query(Payment).filter(
            Payment.id == payment_id
        ).with_for_update().first()

        if not payment:
            bot.send_message(
                message.chat.id,
                "اطلاعات پرداخت پیدا نشد."
            )
            return

        registration = db.query(Registration).filter(
            Registration.id == payment.registration_id
        ).with_for_update().first()

        if not registration:
            bot.send_message(
                message.chat.id,
                "اطلاعات ثبت‌نام پیدا نشد."
            )
            return

        if payment.status not in ["pending"]:
            bot.send_message(
                message.chat.id,
                "امکان لغو این پرداخت وجود ندارد."
            )
            return

        payment.status = "cancelled"
        registration.status = "cancelled"

        db.commit()

        show_main_menu(
    bot,
    message.chat.id,
    "❌ ثبت‌نام شما با موفقیت لغو شد.\n\n"
    "به منوی اصلی بازگشتید.\n"
    "برای انجام عملیات دیگری، لطفاً یکی از گزینه‌های زیر را انتخاب کنید."
)

    except Exception:
        db.rollback()
        raise

    finally:
        db.close()




def show_main_menu(bot, chat_id, text="عملیات فعلی لغو شد.\n\n"
                                      "به منوی اصلی ربات بازگشتید.\n"
                                      "برای ادامه، لطفاً یکی از گزینه‌های زیر را انتخاب کنید."):

    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        row_width=2
    )

    events = types.KeyboardButton("رویدادها و وبینارها")
    register = types.KeyboardButton("راهنمای ثبت نام در رویداد")
    announcements = types.KeyboardButton("اطلاعیه ها")
    about = types.KeyboardButton("درباره انجمن")
    status = types.KeyboardButton("وضعیت ثبت‌نام من")
    feedback = types.KeyboardButton("💬 ارسال بازخورد")

    keyboard.add(
        events,
        register,
        announcements,
        about,
        status,
        feedback
    )

    bot.send_message(
        chat_id,
        text,
        reply_markup=keyboard
    )