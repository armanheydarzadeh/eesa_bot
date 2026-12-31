import telebot
from telebot import types
from config import BOT_TOKEN
from services.user_service import save_user
from handlers.registration_handler import show_events
from handlers.registration_handler import register_event_callback
from handlers.registration_handler import handle_registration
from handlers.registration_handler import show_user_registrations
from handlers.admin_handler import approve_payment , reject_payment
from handlers.feedback_handler import start_feedback , show_feedbacks
from config import is_admin
from handlers.admin_handler import(show_admin_events , 
                                   show_event_registrants ,
                                     send_registrations_excel ,
                                       start_create_event , 
                                       show_event_management_menu ,
                                       show_edit_event_menu ,
                                       request_event_field_value ,
                                       deactivate_event_handler ,
                                       show_inactive_events ,
                                       reactivate_event_handler,
                                       confirm_create_event_callback ,
                                       cancel_create_event_callback ,
                                       show_announcements_for_management ,
                                       start_create_announcement ,
                                       show_announcements_to_users ,
                                       show_announcement_management_menu ,
                                       deactivate_announcement ,
                                       show_inactive_announcements ,
                                       reactivate_announcement ,
                                       show_announcement_edit_menu ,
                                       start_edit_announcement_title ,
                                       start_edit_announcement_content ,
                                       start_edit_announcement_photo ,
                                       cancel_event_management_callback ,
                                       show_admin_panel_after_cancel ,
                                       cancel_announcement_management_callback ,
                                       show_events_for_management
                                       
                                       )
from apscheduler.schedulers.background import BackgroundScheduler
from zoneinfo import ZoneInfo
from services.reminder_service import process_event_reminders



bot = telebot.TeleBot(
    BOT_TOKEN,
    use_class_middlewares=True
)

from collections import defaultdict, deque
from time import monotonic
from threading import Lock
from telebot.handler_backends import BaseMiddleware, SkipHandler


class AntiSpamMiddleware(BaseMiddleware):

    def __init__(self):

        self.update_types = ["message"]

        self.user_messages = defaultdict(deque)
        self.last_warning = {}

        self.lock = Lock()

        self.max_messages = 5
        self.time_window = 10

    def pre_process(self, message, data):

        if not message.from_user:
            return

        user_id = message.from_user.id


        now = monotonic()

        with self.lock:

            timestamps = self.user_messages[user_id]

            # حذف پیام‌های خارج از بازه ۱۰ ثانیه
            while timestamps and now - timestamps[0] >= self.time_window:
                timestamps.popleft()

            # بررسی محدودیت ارسال
            if len(timestamps) >= self.max_messages:

                last_warning = self.last_warning.get(
                    user_id,
                    0
                )

                if now - last_warning >= self.time_window:

                    bot.send_message(
                        message.chat.id,
                        "⚠️ تعداد پیام‌های ارسالی شما بیش از حد مجاز است.\n"
                        "لطفاً کمی صبر کنید و دوباره تلاش کنید."
                    )

                    self.last_warning[user_id] = now

                return SkipHandler()

            timestamps.append(now)

    def post_process(self, message, data, exception):
        pass



bot.setup_middleware(AntiSpamMiddleware())




@bot.message_handler(commands=['start'])
def start(message):
    save_user(message.from_user)
    mark_up = types.ReplyKeyboardMarkup(resize_keyboard=True , row_width=2)
    events = types.KeyboardButton("رویدادها و وبینارها")
    btn5 =  types.KeyboardButton("وضعیت ثبت‌نام من")
    register = types.KeyboardButton("راهنمای ثبت نام در رویداد")
    announcements = types.KeyboardButton("اطلاعیه ها")
    about = types.KeyboardButton("درباره انجمن")
    feedback = types.KeyboardButton("💬 ارسال بازخورد")
    mark_up.add(events , register , announcements , about , btn5 , feedback)
    bot.send_message(message.chat.id , "سلام! به دستیار انجمن علمی مهندسی برق دانشگاه اصفهان خوش آمدید" ,
                      reply_markup=mark_up)
   



@bot.message_handler(
    func=lambda message: message.text == "رویدادها و وبینارها"
)
def events_handler(message):
    show_events(bot, message)



@bot.message_handler(func=lambda message: message.text == "راهنمای ثبت نام در رویداد")
def registration_handler(message):

    registration_guide = (
        "📝 <b>راهنمای ثبت‌نام در رویداد</b>\n\n"

        "برای ثبت‌نام در رویداد مورد نظر خود، از منوی ربات "
        "گزینه «رویدادها و وبینارها» را انتخاب کنید.\n\n"

        "سپس از لیست نمایش‌داده‌شده، رویداد مورد نظر خود را انتخاب "
        "کرده و گزینه «ثبت‌نام» را بزنید.\n\n"

        "اطلاعات درخواستی ربات را وارد کرده و مراحل ثبت‌نام را تکمیل کنید.\n\n"

        "📌 <b>نکات مهم:</b>\n\n"

        "• در هر مرحله‌ای که ربات از شما درخواست ارسال اطلاعات می‌کند، "
        "از انتخاب گزینه‌های دیگر منوی ربات خودداری کنید؛ "
        "زیرا ربات آن گزینه را به‌عنوان پاسخ شما در نظر می‌گیرد.\n\n"

        "• اگر در روند ثبت‌نام اطلاعات اشتباهی ارسال کردید، "
        "فرایند ثبت‌نام را از ابتدا و از طریق منوی ربات شروع کنید."
    )

    bot.send_message(
        message.chat.id,
        registration_guide,
        parse_mode="HTML"
    )


@bot.message_handler(func = lambda 
                     message : message.text == "اطلاعیه ها")
def announcements_handler(message):
    show_announcements_to_users(bot, message)




@bot.message_handler(func=lambda message: message.text == "درباره انجمن")
def about_handler(message):

    about_text = (
        "⚡️ <b>درباره انجمن علمی مهندسی برق دانشگاه اصفهان</b>\n\n"

        "انجمن علمی مهندسی برق با هدف ارتقای سطح علمی و تخصصی دانشجویان "
        "و ایجاد بستری برای یادگیری، تعامل و کسب تجربه فعالیت می‌کند.\n\n"

        "🔹 <b>فعالیت‌های انجمن:</b>\n\n"
        "• برگزاری دوره‌ها و کارگاه‌های آموزشی\n"
        "• وبینارها و نشست‌های تخصصی\n"
        "• بازدیدهای علمی و صنعتی\n"
        "• مسابقات و رویدادهای دانشجویی\n\n"

        "✨ تلاش ما فراهم کردن فرصت‌هایی برای رشد علمی، فنی و تقویت "
        "ارتباط میان دانشجویان است.\n\n"

        "📣 برای همکاری، ارائه پیشنهاد یا اطلاع از برنامه‌های انجمن "
        "با ما در ارتباط باشید:\n\n"

        "👤 <b>روابط عمومی:</b> "
        '<a href="https://t.me/media_EESA_UI">@media_EESA_UI</a>\n\n'

        "🌐 <b>ما را در فضای مجازی دنبال کنید:</b>\n\n"

        '⚡️ تلگرام: <a href="https://t.me/EESA_UI">EESA_UI</a>\n'
        '📸 اینستاگرام: <a href="https://www.instagram.com/eesa_ui">eesa_ui</a>\n'
        '💬 بله: <a href="https://ble.ir/EESA_UI">EESA_UI</a>\n'
        '▶️ یوتیوب: <a href="https://www.youtube.com/@EESA_ui">EESA_ui</a>\n'
        '💼 لینکدین: <a href="https://www.linkedin.com/company/ui-eesa/">EESA UI</a>'
    )

    bot.send_message(
        message.chat.id,
        about_text,
        parse_mode="HTML",
        disable_web_page_preview=True
    )


@bot.message_handler(
    func=lambda message: message.text == "💬 ارسال بازخورد"
)
def feedback_handler(message):
    start_feedback(bot, message)




print("EESA Bot is running ...")



@bot.callback_query_handler(
    func=lambda call: call.data.startswith("event_")
)
def event_callback_handler(call):
    register_event_callback(bot, call)

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("register_")
)
def registration_callback_handler(call):
    handle_registration(bot, call)



@bot.message_handler(
    func=lambda message: message.text == "وضعیت ثبت‌نام من"
)
def user_registrations_handler(message):
    show_user_registrations(bot, message)



@bot.callback_query_handler(
    func=lambda call: call.data.startswith("approve_payment_")
)
def approve_payment_callback(call):
    approve_payment(bot, call)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("reject_payment_")
)
def reject_payment_callback(call):
    reject_payment(bot, call)


@bot.message_handler(commands=['admin'])
def admin_panel(message):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ شما دسترسی به پنل مدیریت ندارید."
        )
        return

    keyboard = types.ReplyKeyboardMarkup(
        resize_keyboard=True
    )

    keyboard.add(
        types.KeyboardButton("📋 ثبت‌نام‌کنندگان رویداد")
    )
    keyboard.add(
    types.KeyboardButton("➕ ایجاد رویداد جدید")
)
    keyboard.add(
    types.KeyboardButton("⚙️ مدیریت رویدادها")
)
    keyboard.add(types.KeyboardButton("📁 رویدادهای غیرفعال"))
    keyboard.add(
    types.KeyboardButton("📢 مدیریت اطلاعیه‌ها")

)
    keyboard.add(
    types.KeyboardButton("➕ ایجاد اطلاعیه جدید")
)
    keyboard.add(
    types.KeyboardButton("📂 اطلاعیه‌های غیرفعال")
)
    keyboard.add(
    types.KeyboardButton("💬 مدیریت بازخوردها")
)

    bot.send_message(
        message.chat.id,
        "🛠 پنل مدیریت انجمن برق\n\n"
        "لطفاً یکی از گزینه‌ها را انتخاب کنید:",
        reply_markup=keyboard
    )


@bot.message_handler(
    func=lambda message: message.text == "📋 ثبت‌نام‌کنندگان رویداد"
)
def admin_events_handler(message):
    show_admin_events(bot, message)



@bot.callback_query_handler(
    func=lambda call: call.data.startswith("admin_event_")
)
def admin_event_callback(call):
    show_event_registrants(bot, call)

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("export_excel_")
)
def export_excel_callback(call):
    send_registrations_excel(bot, call)



@bot.message_handler(
    func=lambda message: message.text == "➕ ایجاد رویداد جدید"
)
def create_event_handler(message):
    start_create_event(bot, message)



@bot.message_handler(
    func=lambda message: message.text == "⚙️ مدیریت رویدادها"
)
def manage_events_handler(message):
    show_events_for_management(bot, message)


@bot.message_handler(
    func=lambda message: message.text == "📢 مدیریت اطلاعیه‌ها"
)
def manage_announcements_handler(message):
    show_announcements_for_management(bot, message)

@bot.message_handler(
    func=lambda message: message.text == "➕ ایجاد اطلاعیه جدید"
)
def create_announcement_handler(message):
    start_create_announcement(bot, message)

@bot.message_handler(
    func=lambda message: message.text == "📂 اطلاعیه‌های غیرفعال"
)
def inactive_announcements_handler(message):
    show_inactive_announcements(bot, message)

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("manage_announcement_")
)
def manage_announcement_callback(call):
    show_announcement_management_menu(bot, call)

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("deactivate_announcement_")
)
def deactivate_announcement_callback(call):
    deactivate_announcement(bot, call)

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("reactivate_announcement_")
)
def reactivate_announcement_callback(call):
    reactivate_announcement(bot, call)

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("edit_announcement_")
    and not call.data.startswith("edit_announcement_title_")
    and not call.data.startswith("edit_announcement_content_")
    and not call.data.startswith("edit_announcement_photo_")
)
def edit_announcement_callback(call):
    show_announcement_edit_menu(bot, call)

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("edit_announcement_title_")
)
def edit_announcement_title_callback(call):
    start_edit_announcement_title(bot, call)

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("edit_announcement_content_")
)
def edit_announcement_content_callback(call):
    start_edit_announcement_content(bot, call)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("edit_announcement_photo_")
)
def edit_announcement_photo_callback(call):
    start_edit_announcement_photo(bot, call)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("manage_event_")
)
def manage_event_callback(call):
    show_event_management_menu(bot, call)



@bot.callback_query_handler(
    func=lambda call: call.data.startswith("edit_event_")
)
def edit_event_callback(call):
    show_edit_event_menu(bot, call)


@bot.callback_query_handler(
    func=lambda call: call.data.startswith("edit_field_")
)
def edit_field_callback(call):
    request_event_field_value(bot, call)



@bot.callback_query_handler(
    func=lambda call: call.data.startswith("deactivate_event_")
)
def deactivate_event_callback(call):
    deactivate_event_handler(bot, call)



@bot.message_handler(
    func=lambda message: message.text == "📁 رویدادهای غیرفعال"
)

def inactive_events_handler(message):
    show_inactive_events(bot, message)

@bot.callback_query_handler(
    func=lambda call: call.data.startswith("reactivate_event_")
)
def reactivate_event_callback(call):
    reactivate_event_handler(bot, call)




@bot.callback_query_handler(func=lambda call: call.data == "confirm_create_event")
def confirm_create_event_handler(call):
    confirm_create_event_callback(bot, call)


@bot.callback_query_handler(func=lambda call: call.data == "cancel_create_event")
def cancel_create_event_handler(call):
    cancel_create_event_callback(bot, call)

@bot.message_handler(
    func=lambda message: message.text == "💬 مدیریت بازخوردها"
)
def feedback_management_handler(message):
    show_feedbacks(bot, message)


@bot.callback_query_handler(
    func=lambda call: call.data == "cancel_event_management"
)
def handle_cancel_event_management(call):

    cancel_event_management_callback(
        bot,
        call
    )

@bot.message_handler(
    func=lambda message: message.text == "❌ لغو عملیات"
)
def handle_admin_cancel_message(message):

    if not is_admin(message.from_user.id):
        return

    bot.clear_step_handler_by_chat_id(
        message.chat.id
    )

    show_admin_panel_after_cancel(
        bot,
        message.chat.id
    )


@bot.callback_query_handler(
    func=lambda call: call.data == "cancel_announcement_management"
)
def handle_cancel_announcement_management(call):

    cancel_announcement_management_callback(
        bot,
        call
    )

def run_bot():

    scheduler = BackgroundScheduler(
        timezone=ZoneInfo("Asia/Tehran")
    )

    scheduler.add_job(
        process_event_reminders,
        trigger="interval",
        minutes=1,
        args=[bot],
        id="event_reminders",
        replace_existing=True,
        max_instances=1,
        coalesce=True,
        misfire_grace_time=60
    )

    scheduler.start()

    print("Event reminder scheduler started.")
    print("Reminder scheduler is waiting for its first execution.")

    try:
        bot.infinity_polling()

    finally:
        scheduler.shutdown(wait=False)
        print("Event reminder scheduler stopped.")






