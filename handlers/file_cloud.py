import telebot
from utils.keyboards import cloud_menu_keyboard, back_button
from utils.decorators import safe_handler
from database.db import save_file, get_user_files
from config import FILE_CLOUD_CHANNEL
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

_waiting = set()


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_cloud")
    @safe_handler
    def cloud_menu(call):
        bot.edit_message_text(
            "☁️ *Personal File Cloud*\n\nUpload and retrieve your files securely:",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=cloud_menu_keyboard(),
        )

    @bot.callback_query_handler(func=lambda c: c.data == "cloud_upload")
    @safe_handler
    def cloud_upload(call):
        _waiting.add(call.from_user.id)
        bot.edit_message_text(
            "📤 *Upload File*\n\nSend me any file (document, photo, video, audio):",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button(),
        )

    @bot.message_handler(
        content_types=["document", "photo", "video", "audio", "voice"],
        func=lambda m: m.from_user.id in _waiting,
    )
    @safe_handler
    def receive_cloud_file(message):
        _waiting.discard(message.from_user.id)

        # Forward to private storage channel or save file_id
        file_id, file_name, file_type, stored_msg_id = None, "file", "document", None

        if message.document:
            file_id = message.document.file_id
            file_name = message.document.file_name or "document"
            file_type = "document"
        elif message.photo:
            file_id = message.photo[-1].file_id
            file_name = "photo.jpg"
            file_type = "photo"
        elif message.video:
            file_id = message.video.file_id
            file_name = message.video.file_name or "video.mp4"
            file_type = "video"
        elif message.audio:
            file_id = message.audio.file_id
            file_name = message.audio.file_name or "audio.mp3"
            file_type = "audio"
        elif message.voice:
            file_id = message.voice.file_id
            file_name = "voice.ogg"
            file_type = "voice"

        if not file_id:
            bot.send_message(message.chat.id, "❌ Unsupported file type.")
            return

        # Try forwarding to cloud channel
        if FILE_CLOUD_CHANNEL:
            try:
                fwd = bot.forward_message(FILE_CLOUD_CHANNEL, message.chat.id, message.message_id)
                stored_msg_id = fwd.message_id
            except Exception:
                stored_msg_id = 0
        else:
            stored_msg_id = 0

        save_file(message.from_user.id, file_id, file_name, file_type, stored_msg_id)

        bot.send_message(
            message.chat.id,
            f"✅ *File saved to your cloud!*\n\n📄 Name: `{file_name}`\n📁 Type: {file_type}",
            parse_mode="Markdown",
            reply_markup=back_button("menu_cloud"),
        )

    @bot.callback_query_handler(func=lambda c: c.data == "cloud_list")
    @safe_handler
    def cloud_list(call):
        files = get_user_files(call.from_user.id)
        if not files:
            bot.edit_message_text(
                "☁️ Your cloud is empty. Upload files first!",
                call.message.chat.id, call.message.message_id,
                reply_markup=back_button("menu_cloud"),
            )
            return

        kb = InlineKeyboardMarkup(row_width=1)
        for f in files:
            kb.add(InlineKeyboardButton(
                f"📄 {f['file_name']} ({f['file_type']})",
                callback_data=f"cloud_get_{f['id']}"
            ))
        kb.add(InlineKeyboardButton("🔙 Back", callback_data="menu_cloud"))

        bot.edit_message_text(
            f"☁️ *Your Files ({len(files)}):*",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=kb,
        )

    @bot.callback_query_handler(func=lambda c: c.data.startswith("cloud_get_"))
    @safe_handler
    def cloud_send_file(call):
        file_db_id = call.data.replace("cloud_get_", "")
        files = get_user_files(call.from_user.id)
        target = next((f for f in files if str(f["id"]) == file_db_id), None)

        if not target:
            bot.answer_callback_query(call.id, "❌ File not found")
            return

        fid = target["file_id"]
        ftype = target["file_type"]

        send_map = {
            "document": bot.send_document,
            "photo":    bot.send_photo,
            "video":    bot.send_video,
            "audio":    bot.send_audio,
            "voice":    bot.send_voice,
        }
        sender = send_map.get(ftype, bot.send_document)
        sender(call.message.chat.id, fid, caption=f"📄 {target['file_name']}")
