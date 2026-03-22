import json
import base64
import telebot
from utils.keyboards import dev_menu_keyboard, back_button
from utils.helpers import generate_password
from utils.decorators import safe_handler

_waiting = {}


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_dev")
    @safe_handler
    def dev_menu(call):
        bot.edit_message_text(
            "🛠️ *Developer Tools*\n\nChoose a tool:",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=dev_menu_keyboard(),
        )

    @bot.callback_query_handler(func=lambda c: c.data in
        ["dev_json", "dev_b64enc", "dev_b64dec", "dev_code"])
    @safe_handler
    def dev_start_mode(call):
        mode_labels = {
            "dev_json":   "JSON Formatter — Send raw JSON:",
            "dev_b64enc": "Base64 Encode — Send text to encode:",
            "dev_b64dec": "Base64 Decode — Send Base64 to decode:",
            "dev_code":   "Code Formatter — Send your code:",
        }
        _waiting[call.from_user.id] = call.data
        bot.edit_message_text(
            f"🛠️ *{mode_labels[call.data]}*",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_dev"),
        )

    @bot.callback_query_handler(func=lambda c: c.data == "dev_passgen")
    @safe_handler
    def gen_password(call):
        pwd = generate_password(16)
        bot.edit_message_text(
            f"🔑 *Generated Password:*\n\n`{pwd}`\n\n_16 characters, mixed case + symbols_",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_dev"),
        )

    @bot.message_handler(
        func=lambda m: m.from_user.id in _waiting and m.text
    )
    @safe_handler
    def handle_dev_input(message):
        mode = _waiting.pop(message.from_user.id, None)
        text = message.text.strip()
        result = ""

        if mode == "dev_json":
            try:
                parsed = json.loads(text)
                result = f"```json\n{json.dumps(parsed, indent=2, ensure_ascii=False)}\n```"
            except json.JSONDecodeError as e:
                result = f"❌ Invalid JSON: {e}"

        elif mode == "dev_b64enc":
            encoded = base64.b64encode(text.encode()).decode()
            result = f"🔐 *Encoded:*\n`{encoded}`"

        elif mode == "dev_b64dec":
            try:
                decoded = base64.b64decode(text.encode()).decode()
                result = f"🔓 *Decoded:*\n`{decoded}`"
            except Exception as e:
                result = f"❌ Decode error: {e}"

        elif mode == "dev_code":
            result = f"💻 *Formatted Code:*\n```\n{text}\n```"

        bot.send_message(
            message.chat.id, result,
            parse_mode="Markdown",
            reply_markup=back_button("menu_dev"),
        )
