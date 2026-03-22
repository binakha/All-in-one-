from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton


def main_menu_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    buttons = [
        ("1️⃣ Video Downloader",    "menu_video"),
        ("2️⃣ AI Image Generator",  "menu_ai_image"),
        ("3️⃣ Text To Speech",      "menu_tts"),
        ("4️⃣ PDF Tools",           "menu_pdf"),
        ("5️⃣ URL Shortener",       "menu_url"),
        ("6️⃣ AI Chat",             "menu_ai_chat"),
        ("7️⃣ Personal File Cloud", "menu_cloud"),
        ("8️⃣ Study Tools",         "menu_study"),
        ("9️⃣ Earn / Task System",  "menu_earn"),
        ("🔟 Movie Search",         "menu_movie"),
        ("1️⃣1️⃣ AI Photo Editor",   "menu_photo"),
        ("1️⃣2️⃣ Channel Manager",   "menu_channel"),
        ("1️⃣3️⃣ Developer Tools",   "menu_dev"),
        ("1️⃣4️⃣ Language Translator","menu_translate"),
        ("1️⃣5️⃣ User/Channel Info", "menu_info"),
    ]
    for text, data in buttons:
        kb.add(InlineKeyboardButton(text, callback_data=data))
    return kb


def back_button(callback="back_main"):
    kb = InlineKeyboardMarkup()
    kb.add(InlineKeyboardButton("🔙 Back to Main Menu", callback_data=callback))
    return kb


# ─── Video Downloader ─────────────────────────────────────────────────────────

def video_menu_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("▶️ YouTube",  callback_data="vid_youtube"),
        InlineKeyboardButton("🎵 TikTok",   callback_data="vid_tiktok"),
        InlineKeyboardButton("📘 Facebook", callback_data="vid_facebook"),
        InlineKeyboardButton("🎧 Audio Only", callback_data="vid_audio"),
    )
    kb.add(InlineKeyboardButton("🔙 Back", callback_data="back_main"))
    return kb


# ─── PDF Tools ───────────────────────────────────────────────────────────────

def pdf_menu_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🔗 Merge PDFs",        callback_data="pdf_merge"),
        InlineKeyboardButton("✂️ Split PDF",          callback_data="pdf_split"),
        InlineKeyboardButton("🖼️ Images → PDF",      callback_data="pdf_images"),
        InlineKeyboardButton("📄 PDF → Images",       callback_data="pdf_to_img"),
    )
    kb.add(InlineKeyboardButton("🔙 Back", callback_data="back_main"))
    return kb


# ─── Study Tools ─────────────────────────────────────────────────────────────

def study_menu_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("📝 Take Quiz",       callback_data="study_quiz"),
        InlineKeyboardButton("🗒️ Save Note",       callback_data="study_note"),
        InlineKeyboardButton("📋 My Notes",        callback_data="study_notes_list"),
        InlineKeyboardButton("⏰ Set Reminder",    callback_data="study_reminder"),
        InlineKeyboardButton("📊 Quiz History",    callback_data="study_history"),
    )
    kb.add(InlineKeyboardButton("🔙 Back", callback_data="back_main"))
    return kb


# ─── Earn System ─────────────────────────────────────────────────────────────

def earn_menu_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("✅ Join Channel Task", callback_data="earn_join"),
        InlineKeyboardButton("👥 Referral Link",     callback_data="earn_referral"),
        InlineKeyboardButton("💰 My Balance",        callback_data="earn_balance"),
        InlineKeyboardButton("💸 Withdraw",          callback_data="earn_withdraw"),
        InlineKeyboardButton("📜 Withdraw History",  callback_data="earn_history"),
    )
    kb.add(InlineKeyboardButton("🔙 Back", callback_data="back_main"))
    return kb


# ─── Photo Editor ─────────────────────────────────────────────────────────────

def photo_menu_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("🧹 Remove BG",     callback_data="photo_rembg"),
        InlineKeyboardButton("🎨 Cartoon Style", callback_data="photo_cartoon"),
        InlineKeyboardButton("✨ HD Enhance",    callback_data="photo_hd"),
    )
    kb.add(InlineKeyboardButton("🔙 Back", callback_data="back_main"))
    return kb


# ─── Developer Tools ─────────────────────────────────────────────────────────

def dev_menu_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("📦 JSON Format",       callback_data="dev_json"),
        InlineKeyboardButton("🔐 Base64 Encode",     callback_data="dev_b64enc"),
        InlineKeyboardButton("🔓 Base64 Decode",     callback_data="dev_b64dec"),
        InlineKeyboardButton("💻 Format Code",        callback_data="dev_code"),
        InlineKeyboardButton("🔑 Generate Password", callback_data="dev_passgen"),
    )
    kb.add(InlineKeyboardButton("🔙 Back", callback_data="back_main"))
    return kb


# ─── Cloud ───────────────────────────────────────────────────────────────────

def cloud_menu_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("📤 Upload File",  callback_data="cloud_upload"),
        InlineKeyboardButton("📂 My Files",     callback_data="cloud_list"),
    )
    kb.add(InlineKeyboardButton("🔙 Back", callback_data="back_main"))
    return kb


# ─── Channel Manager ─────────────────────────────────────────────────────────

def channel_menu_keyboard():
    kb = InlineKeyboardMarkup(row_width=2)
    kb.add(
        InlineKeyboardButton("📢 Post Now",        callback_data="chan_post_now"),
        InlineKeyboardButton("⏰ Schedule Post",   callback_data="chan_schedule"),
        InlineKeyboardButton("👋 Welcome Message", callback_data="chan_welcome"),
        InlineKeyboardButton("📋 Pending Posts",   callback_data="chan_pending"),
    )
    kb.add(InlineKeyboardButton("🔙 Back", callback_data="back_main"))
    return kb


# ─── Language selection (sample 20) ──────────────────────────────────────────

LANGUAGES = {
    "English": "en", "Arabic": "ar", "French": "fr", "Spanish": "es",
    "German": "de", "Hindi": "hi", "Urdu": "ur", "Turkish": "tr",
    "Russian": "ru", "Chinese": "zh-CN", "Japanese": "ja", "Korean": "ko",
    "Italian": "it", "Portuguese": "pt", "Dutch": "nl", "Polish": "pl",
    "Bengali": "bn", "Tamil": "ta", "Persian": "fa", "Indonesian": "id",
}


def language_keyboard():
    kb = InlineKeyboardMarkup(row_width=3)
    for lang, code in LANGUAGES.items():
        kb.add(InlineKeyboardButton(lang, callback_data=f"lang_{code}"))
    kb.add(InlineKeyboardButton("🔙 Back", callback_data="back_main"))
    return kb
