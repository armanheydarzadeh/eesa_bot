from database.connection import SessionLocal
from database.models import Feedback, User
from config import ADMIN_IDS, is_admin
from handlers.student_form_handler import show_main_menu
from telebot import types

def start_feedback(bot, message):

    markup = types.ReplyKeyboardMarkup(
        resize_keyboard=True,
        one_time_keyboard=True
    )

    cancel_button = types.KeyboardButton("❌ لغو ارسال بازخورد")
    markup.add(cancel_button)

    msg = bot.send_message(
        message.chat.id,
        "💬 لطفاً بازخورد، پیشنهاد یا انتقاد خود را در یک پیام متنی ارسال کنید:\n\n"
        "برای لغو فرایند، دکمه زیر را بزنید.",
        reply_markup=markup
    )

    bot.register_next_step_handler(
        msg,
        save_feedback,
        bot
    )


def save_feedback(message, bot):
    if message.text and message.text.strip() == "❌ لغو ارسال بازخورد":

        show_main_menu(
            bot,
            message.chat.id,
            "❌ ارسال بازخورد لغو شد.\n\n"
            "به منوی اصلی بازگشتید.\n"
            "برای ادامه، لطفاً یکی از گزینه‌های زیر را انتخاب کنید."
        )

        return

    if not message.text or not message.text.strip():
        bot.send_message(
            message.chat.id,
            "❌ بازخورد باید به‌صورت پیام متنی ارسال شود."
        )
        return

    db = SessionLocal()

    try:
        user = db.query(User).filter(
            User.telegram_id == message.from_user.id
        ).first()

        if not user:
            bot.send_message(
                message.chat.id,
                "❌ اطلاعات کاربری شما پیدا نشد. لطفاً ابتدا /start را بزنید."
            )
            return

        feedback = Feedback(
            user_id=user.id,
            message=message.text.strip()
        )

        db.add(feedback)
        db.commit()

        show_main_menu(
    bot,
    message.chat.id,
    "✅ بازخورد شما با موفقیت ثبت شد.\n"
    "از مشارکت شما سپاسگزاریم.\n\n"
    "به منوی اصلی بازگشتید."
)

        # Send feedback to all admins
        for admin_id in ADMIN_IDS:
            try:
                bot.send_message(
                    admin_id,
                    f"💬 بازخورد جدید دریافت شد!\n\n"
                    f"👤 نام: {user.first_name}\n"
                    f"👤 نام خانوادگی: {user.last_name or 'ثبت نشده'}\n"
                    f"🆔 آیدی تلگرام: {user.telegram_id}\n"
                    f"📨 پیام:\n{feedback.message}"
                )

            except Exception as e:
                print(
                    f"Error sending feedback to admin {admin_id}: {e}"
                )

    except Exception as e:
        db.rollback()

        print("Error saving feedback:", e)

        bot.send_message(
            message.chat.id,
            "❌ هنگام ثبت بازخورد مشکلی پیش آمد. لطفاً دوباره تلاش کنید."
        )

    finally:
        db.close()


def show_feedbacks(bot, message):

    if not is_admin(message.from_user.id):
        bot.send_message(
            message.chat.id,
            "⛔ دسترسی غیرمجاز"
        )
        return

    db = SessionLocal()

    try:
        feedbacks = db.query(Feedback).order_by(
            Feedback.created_at.desc()
        ).all()

        if not feedbacks:
            bot.send_message(
                message.chat.id,
                "📭 هنوز هیچ بازخوردی ثبت نشده است."
            )
            return

        bot.send_message(
            message.chat.id,
            f"💬 تعداد بازخوردهای ثبت‌شده: {len(feedbacks)}"
        )

        for feedback in feedbacks:

            user = db.query(User).filter(
                User.id == feedback.user_id
            ).first()

            bot.send_message(
                message.chat.id,
                f"🆔 شماره بازخورد: {feedback.id}\n"
                f"👤 کاربر: {user.first_name if user else 'نامشخص'}\n"
                f"📨 متن بازخورد:\n{feedback.message}"
            )

    except Exception as e:
        print("Error showing feedbacks:", e)

        bot.send_message(
            message.chat.id,
            "❌ هنگام دریافت بازخوردها مشکلی پیش آمد."
        )

    finally:
        db.close()






