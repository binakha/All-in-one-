import telebot
from database.db import upsert_user, get_total_users
from utils.keyboards import main_menu_keyboard
from utils.decorators import safe_handler
from config import ADMIN_ID


def register(bot: telebot.TeleBot):

    @bot.message_handler(commands=["start"])
    @safe_handler
    def start(message):
        args = message.text.split()
        referrer_id = None
        if len(args) > 1:
            try:
                referrer_id = int(args[1])
                if referrer_id == message.from_user.id:
                    referrer_id = None
            except ValueError:
                pass

        upsert_user(
            message.from_user.id,
            message.from_user.username or "",
            message.from_user.first_name or "",
            referrer_id,
        )

        bot.send_message(
            message.chat.id,
            "👋 *Hi Sir, Welcome To My Super Utility Bot*\n"
            "Please Select A Feature From The Menu Below.",
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard(),
        )

    @bot.message_handler(commands=["admin"])
    @safe_handler
    def admin_panel(message):
        if message.from_user.id != ADMIN_ID:
            return
        total = get_total_users()
        bot.send_message(
            message.chat.id,
            f"🛠️ *Admin Panel*\n\n👥 Total Users: `{total}`",
            parse_mode="Markdown",
        )
