from threading import Thread

from main import run_bot
from web_server import app


bot_thread = Thread(
    target=run_bot,
    daemon=True
)

bot_thread.start()