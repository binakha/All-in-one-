import telebot
from utils.keyboards import back_button
from utils.helpers import shorten_url, is_valid_url
from utils.decorators import safe_handler

_waiting = set()


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_url")
    @safe_handler
    def url_menu(call):
        _waiting.add(call.from_user.id)
        bot.edit_message_text(
            "🔗 *URL Shortener*\n\nSend me the long URL to shorten:",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button(),
        )

    @bot.message_handler(
        func=lambda m: m.from_user.id in _waiting and m.text
    )
    @safe_handler
    def do_shorten(message):
        if message.from_user.id not in _waiting:
            return
        _waiting.discard(message.from_user.id)
        url = message.text.strip()

        if not is_valid_url(url):
            bot.send_message(message.chat.id, "❌ Invalid URL. Please include https://")
            return

        short = shorten_url(url)
        bot.send_message(
            message.chat.id,
            f"✅ *Shortened URL:*\n`{short}`\n\nOriginal: {url}",
            parse_mode="Markdown",
            reply_markup=back_button(),
        )
