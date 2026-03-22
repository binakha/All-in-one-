import io
import telebot
from utils.keyboards import back_button
from utils.helpers import generate_ai_image
from utils.decorators import safe_handler
from config import STABILITY_API_KEY

_waiting = {}


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_ai_image")
    @safe_handler
    def ai_image_menu(call):
        _waiting[call.from_user.id] = True
        bot.edit_message_text(
            "🎨 *AI Image Generator*\n\n"
            "Describe the image you want to create:\n"
            "_Example: A futuristic city at sunset, cyberpunk style_",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button(),
        )

    @bot.message_handler(func=lambda m: m.from_user.id in _waiting and m.text)
    @safe_handler
    def generate_image(message):
        if not _waiting.pop(message.from_user.id, False):
            return
        prompt = message.text.strip()
        status = bot.send_message(message.chat.id, "🎨 Generating image... Please wait ~30s")

        img_bytes = generate_ai_image(prompt, STABILITY_API_KEY)

        bot.delete_message(message.chat.id, status.message_id)

        if img_bytes:
            bot.send_photo(
                message.chat.id,
                io.BytesIO(img_bytes),
                caption=f"🎨 *Generated Image*\n📝 _{prompt}_",
                parse_mode="Markdown",
            )
        else:
            bot.send_message(
                message.chat.id,
                "❌ Image generation failed. Check your Stability AI API key.",
            )

        bot.send_message(message.chat.id, "🏠 Back:", reply_markup=back_button())
