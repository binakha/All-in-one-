import asyncio
import io
import os
import telebot
import edge_tts
from utils.keyboards import back_button
from utils.decorators import safe_handler

_waiting = {}

VOICES = {
    "🇺🇸 English Male":   "en-US-GuyNeural",
    "🇺🇸 English Female": "en-US-JennyNeural",
    "🇬🇧 British":        "en-GB-SoniaNeural",
    "🇦🇪 Arabic":         "ar-SA-HamedNeural",
    "🇩🇪 German":         "de-DE-KatjaNeural",
    "🇫🇷 French":         "fr-FR-DeniseNeural",
}


def tts_voice_keyboard():
    from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
    kb = InlineKeyboardMarkup(row_width=2)
    for label, voice in VOICES.items():
        kb.add(InlineKeyboardButton(label, callback_data=f"tts_voice_{voice}"))
    kb.add(InlineKeyboardButton("🔙 Back", callback_data="back_main"))
    return kb


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_tts")
    @safe_handler
    def tts_menu(call):
        bot.edit_message_text(
            "🔊 *Text To Speech*\n\nSelect a voice:",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=tts_voice_keyboard(),
        )

    @bot.callback_query_handler(func=lambda c: c.data.startswith("tts_voice_"))
    @safe_handler
    def tts_pick_voice(call):
        voice = call.data.replace("tts_voice_", "")
        _waiting[call.from_user.id] = voice
        bot.edit_message_text(
            f"🎤 Voice selected. Now send me the text you want to convert:",
            call.message.chat.id, call.message.message_id,
            reply_markup=back_button(),
        )

    @bot.message_handler(func=lambda m: m.from_user.id in _waiting and m.text)
    @safe_handler
    def convert_tts(message):
        voice = _waiting.pop(message.from_user.id)
        text = message.text.strip()

        if len(text) > 1000:
            bot.send_message(message.chat.id, "⚠️ Text too long. Max 1000 characters.")
            return

        status = bot.send_message(message.chat.id, "🔊 Converting text to speech...")

        async def _generate():
            out_path = f"/tmp/tts_{message.from_user.id}.mp3"
            communicate = edge_tts.Communicate(text, voice)
            await communicate.save(out_path)
            return out_path

        try:
            out_path = asyncio.run(_generate())
            bot.delete_message(message.chat.id, status.message_id)
            with open(out_path, "rb") as f:
                bot.send_voice(message.chat.id, f, caption="🔊 Here's your audio!")
            os.remove(out_path)
        except Exception as e:
            bot.edit_message_text(
                f"❌ TTS Error: {e}", message.chat.id, status.message_id
            )

        bot.send_message(message.chat.id, "🏠 Back:", reply_markup=back_button())
