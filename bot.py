import logging
import threading
import time
import telebot

from config import BOT_TOKEN
from database.db import init_db
from utils.keyboards import main_menu_keyboard
from utils.decorators import safe_handler
from handlers import ALL_HANDLERS
from database.db import get_pending_posts, mark_post_sent

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler("bot.log"),
    ]
)
logger = logging.getLogger(__name__)

# ─── Bot Instance ─────────────────────────────────────────────────────────────
if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN is not set! Add it to your environment variables.")

bot = telebot.TeleBot(BOT_TOKEN, parse_mode=None)

# ─── Register all handlers ────────────────────────────────────────────────────
for handler_module in ALL_HANDLERS:
    handler_module.register(bot)
    logger.info(f"✅ Registered: {handler_module.__name__}")

# ─── Global back-to-main callback ────────────────────────────────────────────
@bot.callback_query_handler(func=lambda c: c.data == "back_main")
@safe_handler
def back_to_main(call):
    bot.edit_message_text(
        "👋 *Hi Sir, Welcome To My Super Utility Bot*\n"
        "Please Select A Feature From The Menu Below.",
        call.message.chat.id,
        call.message.message_id,
        parse_mode="Markdown",
        reply_markup=main_menu_keyboard(),
    )


# ─── Scheduled post checker ───────────────────────────────────────────────────
def scheduled_post_worker():
    """Background thread: check and send scheduled posts every 60 seconds."""
    while True:
        try:
            posts = get_pending_posts()
            for post in posts:
                try:
                    bot.send_message(post["channel"], post["content"])
                    mark_post_sent(post["id"])
                    logger.info(f"📢 Sent scheduled post #{post['id']} to {post['channel']}")
                except Exception as e:
                    logger.error(f"Failed to send post #{post['id']}: {e}")
        except Exception as e:
            logger.error(f"Scheduler error: {e}")
        time.sleep(60)


# ─── Main ─────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    # Initialize database
    init_db()
    logger.info("✅ Database initialized")

    # Start scheduled post thread
    scheduler = threading.Thread(target=scheduled_post_worker, daemon=True)
    scheduler.start()
    logger.info("✅ Scheduler started")

    logger.info("🤖 Bot is running...")

    bot.infinity_polling(
        timeout=30,
        long_polling_timeout=30,
        logger_level=logging.WARNING,
        allowed_updates=["message", "callback_query", "chat_member"],
    )
