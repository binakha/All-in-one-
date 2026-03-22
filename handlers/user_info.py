import telebot
from utils.keyboards import back_button
from utils.decorators import safe_handler
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

_waiting = {}


def user_info_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("👤 My Info",         callback_data="info_self"),
        InlineKeyboardButton("🔍 User by ID",      callback_data="info_user"),
        InlineKeyboardButton("📢 Channel Info",    callback_data="info_channel"),
        InlineKeyboardButton("👥 Group Info",      callback_data="info_group"),
    )
    kb.add(InlineKeyboardButton("🔙 Back", callback_data="back_main"))
    return kb


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_info")
    @safe_handler
    def info_menu(call):
        bot.edit_message_text(
            "🔍 *User / Channel Info Finder*\n\nWhat info do you need?",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=user_info_keyboard(),
        )

    @bot.callback_query_handler(func=lambda c: c.data == "info_self")
    @safe_handler
    def my_info(call):
        u = call.from_user
        text = (
            f"👤 *Your Info:*\n\n"
            f"🆔 ID: `{u.id}`\n"
            f"👤 Name: {u.first_name} {u.last_name or ''}\n"
            f"📛 Username: @{u.username or 'N/A'}\n"
            f"🌐 Language: {u.language_code or 'N/A'}\n"
            f"🤖 Is Bot: {'Yes' if u.is_bot else 'No'}"
        )
        bot.edit_message_text(
            text, call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_info"),
        )

    @bot.callback_query_handler(func=lambda c: c.data in
        ["info_user", "info_channel", "info_group"])
    @safe_handler
    def ask_target(call):
        labels = {
            "info_user":    "Send the user's Telegram ID:",
            "info_channel": "Send the channel username (e.g. @channel):",
            "info_group":   "Forward any message from the group:",
        }
        _waiting[call.from_user.id] = call.data
        bot.edit_message_text(
            f"🔍 {labels[call.data]}",
            call.message.chat.id, call.message.message_id,
            reply_markup=back_button("menu_info"),
        )

    @bot.message_handler(
        func=lambda m: m.from_user.id in _waiting and m.text
    )
    @safe_handler
    def get_info(message):
        mode = _waiting.pop(message.from_user.id, None)
        target = message.text.strip()

        try:
            if mode == "info_user":
                chat = bot.get_chat(int(target))
            else:
                chat = bot.get_chat(target)

            count = "N/A"
            try:
                count = bot.get_chat_members_count(chat.id)
            except Exception:
                pass

            text = (
                f"ℹ️ *Info:*\n\n"
                f"🆔 ID: `{chat.id}`\n"
                f"📛 Title: {chat.title or (chat.first_name or '') + ' ' + (chat.last_name or '')}\n"
                f"👤 Username: @{chat.username or 'N/A'}\n"
                f"📝 Type: {chat.type}\n"
                f"👥 Members: {count}\n"
            )
            if chat.description:
                text += f"📄 Description: {chat.description[:200]}\n"

            bot.send_message(
                message.chat.id, text,
                parse_mode="Markdown",
                reply_markup=back_button("menu_info"),
            )
        except Exception as e:
            bot.send_message(
                message.chat.id,
                f"❌ Couldn't get info: {e}",
                reply_markup=back_button("menu_info"),
            )
