import asyncio
import io
import os
import telebot
from utils.keyboards import language_keyboard, back_button, LANGUAGES
from utils.helpers import translate_text
from utils.decorators import safe_handler
import edge_tts

_waiting = {}  # user_id -> {"text": ..., "lang": ...}


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_translate")
    @safe_handler
    def translate_menu(call):
        _waiting[call.from_user.id] = {}
        bot.edit_message_text(
            "🌍 *Language Translator*\n\nSend me the text you want to translate:",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button(),
        )

    @bot.message_handler(
        func=lambda m: m.from_user.id in _waiting
            and isinstance(_waiting.get(m.from_user.id), dict)
            and "text" not in _waiting[m.from_user.id]
            and m.text
    )
    @safe_handler
    def receive_translate_text(message):
        _waiting[message.from_user.id]["text"] = message.text.strip()
        bot.send_message(
            message.chat.id,
            "🌍 Now choose the target language:",
            reply_markup=language_keyboard(),
        )

    @bot.callback_query_handler(func=lambda c: c.data.startswith("lang_"))
    @safe_handler
    def do_translate(call):
        state = _waiting.get(call.from_user.id, {})
        text = state.get("text")
        if not text:
            bot.answer_callback_query(call.id, "⚠️ Send text first!")
            return

        lang_code = call.data.replace("lang_", "")
        lang_name = next((k for k, v in LANGUAGES.items() if v == lang_code), lang_code)

        status = bot.send_message(call.message.chat.id, f"🌍 Translating to {lang_name}...")
        translated = translate_text(text, lang_code)
        bot.delete_message(call.message.chat.id, status.message_id)

        # Voice translation (TTS in target language)
        from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
        kb = InlineKeyboardMarkup()
        kb.add(
            InlineKeyboardButton("🔊 Listen", callback_data=f"tts_translated_{lang_code}"),
            InlineKeyboardButton("🔙 Back",   callback_data="back_main"),
        )

        _waiting[call.from_user.id]["translated"] = translated
        _waiting[call.from_user.id]["lang"] = lang_code

        bot.send_message(
            call.message.chat.id,
            f"🌍 *Translation ({lang_name}):*\n\n{translated}",
            parse_mode="Markdown",
            reply_markup=kb,
        )

    @bot.callback_query_handler(func=lambda c: c.data.startswith("tts_translated_"))
    @safe_handler
    def voice_translation(call):
        state = _waiting.get(call.from_user.id, {})
        translated = state.get("translated")
        lang_code = state.get("lang", "en")

        if not translated:
            bot.answer_callback_query(call.id, "⚠️ No translation found")
            return

        # Map lang code to edge-tts voice
        voice_map = {
            "en": "en-US-JennyNeural",
            "ar": "ar-SA-HamedNeural",
            "fr": "fr-FR-DeniseNeural",
            "de": "de-DE-KatjaNeural",
            "es": "es-ES-ElviraNeural",
            "hi": "hi-IN-SwaraNeural",
            "tr": "tr-TR-EmelNeural",
            "ru": "ru-RU-DariyaNeural",
        }
        voice = voice_map.get(lang_code, "en-US-JennyNeural")

        async def _gen():
            out = f"/tmp/tts_trans_{call.from_user.id}.mp3"
            await edge_tts.Communicate(translated, voice).save(out)
            return out

        status = bot.send_message(call.message.chat.id, "🔊 Generating voice...")
        try:
            out = asyncio.run(_gen())
            bot.delete_message(call.message.chat.id, status.message_id)
            with open(out, "rb") as f:
                bot.send_voice(call.message.chat.id, f, caption="🔊 Voice translation")
            os.remove(out)
        except Exception as e:
            bot.edit_message_text(f"❌ TTS Error: {e}", call.message.chat.id, status.message_id)
