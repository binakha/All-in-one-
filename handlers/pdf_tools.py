import io
import os
import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from utils.keyboards import pdf_menu_keyboard, back_button
from utils.decorators import safe_handler

_waiting = {}   # user_id -> {"mode": ..., "files": [...]}


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_pdf")
    @safe_handler
    def pdf_menu(call):
        bot.edit_message_text(
            "📄 *PDF Tools*\n\nWhat would you like to do?",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=pdf_menu_keyboard(),
        )

    @bot.callback_query_handler(func=lambda c: c.data in
        ["pdf_merge", "pdf_split", "pdf_images", "pdf_to_img"])
    @safe_handler
    def pdf_start_mode(call):
        mode = call.data
        instructions = {
            "pdf_merge":  "📎 Send me the PDF files one by one, then type /done",
            "pdf_split":  "📎 Send me one PDF file to split",
            "pdf_images": "🖼️ Send me images one by one, then type /done",
            "pdf_to_img": "📎 Send me one PDF file to convert to images",
        }
        _waiting[call.from_user.id] = {"mode": mode, "files": []}
        bot.edit_message_text(
            f"📄 *PDF Mode: {mode.replace('pdf_', '').title()}*\n\n{instructions[mode]}",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button(),
        )

    @bot.message_handler(
        content_types=["document", "photo"],
        func=lambda m: m.from_user.id in _waiting,
    )
    @safe_handler
    def collect_pdf_files(message):
        state = _waiting.get(message.from_user.id)
        if not state:
            return

        if message.document:
            state["files"].append(("doc", message.document.file_id, message.document.file_name or "file"))
        elif message.photo:
            state["files"].append(("photo", message.photo[-1].file_id, "image.jpg"))

        bot.send_message(
            message.chat.id,
            f"✅ Received {len(state['files'])} file(s). Send more or type /done."
        )

    @bot.message_handler(commands=["done"], func=lambda m: m.from_user.id in _waiting)
    @safe_handler
    def process_pdf(message):
        state = _waiting.pop(message.from_user.id, {})
        mode = state.get("mode")
        files = state.get("files", [])

        if not files:
            bot.send_message(message.chat.id, "⚠️ No files received.")
            return

        status = bot.send_message(message.chat.id, "⚙️ Processing...")

        try:
            if mode == "pdf_merge":
                _merge_pdfs(bot, message, files, status)
            elif mode == "pdf_split":
                _split_pdf(bot, message, files[0], status)
            elif mode == "pdf_images":
                _images_to_pdf(bot, message, files, status)
            elif mode == "pdf_to_img":
                _pdf_to_images(bot, message, files[0], status)
        except Exception as e:
            bot.edit_message_text(
                f"❌ Error: {e}", message.chat.id, status.message_id
            )

        bot.send_message(message.chat.id, "🏠 Back:", reply_markup=back_button())


def _download_file(bot, file_id, suffix):
    file_info = bot.get_file(file_id)
    downloaded = bot.download_file(file_info.file_path)
    path = f"/tmp/{file_id}{suffix}"
    with open(path, "wb") as f:
        f.write(downloaded)
    return path


def _merge_pdfs(bot, message, files, status):
    from pypdf import PdfWriter
    writer = PdfWriter()
    paths = []
    for kind, fid, fname in files:
        path = _download_file(bot, fid, ".pdf")
        paths.append(path)
        from pypdf import PdfReader
        reader = PdfReader(path)
        for page in reader.pages:
            writer.add_page(page)

    out = f"/tmp/merged_{message.from_user.id}.pdf"
    with open(out, "wb") as f:
        writer.write(f)

    bot.delete_message(message.chat.id, status.message_id)
    with open(out, "rb") as f:
        bot.send_document(message.chat.id, f, visible_file_name="merged.pdf",
                          caption="✅ Merged PDF ready!")
    for p in paths + [out]:
        try: os.remove(p)
        except: pass


def _split_pdf(bot, message, file_tuple, status):
    from pypdf import PdfReader, PdfWriter
    kind, fid, fname = file_tuple
    path = _download_file(bot, fid, ".pdf")
    reader = PdfReader(path)
    bot.delete_message(message.chat.id, status.message_id)

    for i, page in enumerate(reader.pages):
        writer = PdfWriter()
        writer.add_page(page)
        out = f"/tmp/page_{i+1}_{message.from_user.id}.pdf"
        with open(out, "wb") as f:
            writer.write(f)
        with open(out, "rb") as f:
            bot.send_document(message.chat.id, f,
                              visible_file_name=f"page_{i+1}.pdf")
        os.remove(out)
    os.remove(path)


def _images_to_pdf(bot, message, files, status):
    from PIL import Image
    images = []
    paths = []
    for kind, fid, fname in files:
        path = _download_file(bot, fid, ".jpg")
        paths.append(path)
        img = Image.open(path).convert("RGB")
        images.append(img)

    out = f"/tmp/from_images_{message.from_user.id}.pdf"
    if images:
        images[0].save(out, save_all=True, append_images=images[1:])

    bot.delete_message(message.chat.id, status.message_id)
    with open(out, "rb") as f:
        bot.send_document(message.chat.id, f, visible_file_name="images.pdf",
                          caption="✅ Images converted to PDF!")
    for p in paths + [out]:
        try: os.remove(p)
        except: pass


def _pdf_to_images(bot, message, file_tuple, status):
    import fitz  # PyMuPDF
    kind, fid, fname = file_tuple
    path = _download_file(bot, fid, ".pdf")
    doc = fitz.open(path)
    bot.delete_message(message.chat.id, status.message_id)

    for i, page in enumerate(doc):
        pix = page.get_pixmap(dpi=150)
        img_path = f"/tmp/page_{i+1}_{message.from_user.id}.png"
        pix.save(img_path)
        with open(img_path, "rb") as f:
            bot.send_photo(message.chat.id, f, caption=f"📄 Page {i+1}")
        os.remove(img_path)

    doc.close()
    os.remove(path)
