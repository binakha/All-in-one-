import io
import telebot
from utils.keyboards import photo_menu_keyboard, back_button
from utils.helpers import remove_background
from utils.decorators import safe_handler
from config import REMOVE_BG_API_KEY

_waiting = {}


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_photo")
    @safe_handler
    def photo_menu(call):
        bot.edit_message_text(
            "🖼️ *AI Photo Editor*\n\nChoose an editing option:",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=photo_menu_keyboard(),
        )

    @bot.callback_query_handler(func=lambda c: c.data in
        ["photo_rembg", "photo_cartoon", "photo_hd"])
    @safe_handler
    def photo_select_mode(call):
        mode_labels = {
            "photo_rembg":   "Background Remover",
            "photo_cartoon": "Cartoon / Anime Style",
            "photo_hd":      "HD Enhancer",
        }
        _waiting[call.from_user.id] = call.data
        bot.edit_message_text(
            f"🖼️ *{mode_labels[call.data]}*\n\nSend me the photo to edit:",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_photo"),
        )

    @bot.message_handler(
        content_types=["photo"],
        func=lambda m: m.from_user.id in _waiting,
    )
    @safe_handler
    def process_photo(message):
        mode = _waiting.pop(message.from_user.id, None)
        if not mode:
            return

        status = bot.send_message(message.chat.id, "⚙️ Processing your photo...")

        photo = message.photo[-1]
        file_info = bot.get_file(photo.file_id)
        img_bytes = bot.download_file(file_info.file_path)

        try:
            if mode == "photo_rembg":
                if not REMOVE_BG_API_KEY:
                    bot.edit_message_text(
                        "⚠️ REMOVE_BG_API_KEY not set. Get a free key at remove.bg",
                        message.chat.id, status.message_id,
                    )
                    return
                result = remove_background(img_bytes, REMOVE_BG_API_KEY)
                if result:
                    bot.delete_message(message.chat.id, status.message_id)
                    bot.send_document(
                        message.chat.id,
                        io.BytesIO(result),
                        visible_file_name="no_background.png",
                        caption="✅ Background removed!",
                    )
                else:
                    bot.edit_message_text("❌ Failed to remove background.", message.chat.id, status.message_id)

            elif mode == "photo_cartoon":
                # Apply cartoon effect using OpenCV
                import cv2
                import numpy as np
                nparr = np.frombuffer(img_bytes, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
                gray = cv2.medianBlur(gray, 5)
                edges = cv2.adaptiveThreshold(
                    gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 9, 9
                )
                color = cv2.bilateralFilter(img, 9, 300, 300)
                cartoon = cv2.bitwise_and(color, color, mask=edges)
                _, buf = cv2.imencode(".jpg", cartoon)
                bot.delete_message(message.chat.id, status.message_id)
                bot.send_photo(
                    message.chat.id,
                    io.BytesIO(buf.tobytes()),
                    caption="🎨 Cartoon effect applied!",
                )

            elif mode == "photo_hd":
                # Simple sharpening as HD enhancement
                import cv2
                import numpy as np
                nparr = np.frombuffer(img_bytes, np.uint8)
                img = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
                kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]])
                sharpened = cv2.filter2D(img, -1, kernel)
                # Upscale 2x
                h, w = sharpened.shape[:2]
                upscaled = cv2.resize(sharpened, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
                _, buf = cv2.imencode(".jpg", upscaled, [cv2.IMWRITE_JPEG_QUALITY, 95])
                bot.delete_message(message.chat.id, status.message_id)
                bot.send_photo(
                    message.chat.id,
                    io.BytesIO(buf.tobytes()),
                    caption="✨ HD enhanced!",
                )

        except Exception as e:
            bot.edit_message_text(f"❌ Error: {e}", message.chat.id, status.message_id)

        bot.send_message(message.chat.id, "🏠 Back:", reply_markup=back_button("menu_photo"))
