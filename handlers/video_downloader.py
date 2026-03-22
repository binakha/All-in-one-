import os
import telebot
from utils.keyboards import video_menu_keyboard, back_button
from utils.decorators import safe_handler

# user state: waiting for URL
_waiting = {}


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_video")
    @safe_handler
    def video_menu(call):
        bot.edit_message_text(
            "🎬 *Video Downloader*\n\nChoose a platform or mode:",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="Markdown",
            reply_markup=video_menu_keyboard(),
        )

    @bot.callback_query_handler(func=lambda c: c.data in
        ["vid_youtube", "vid_tiktok", "vid_facebook", "vid_audio"])
    @safe_handler
    def ask_video_url(call):
        platform_map = {
            "vid_youtube":  "YouTube",
            "vid_tiktok":   "TikTok",
            "vid_facebook": "Facebook",
            "vid_audio":    "YouTube (Audio Only)",
        }
        platform = platform_map[call.data]
        _waiting[call.from_user.id] = call.data
        bot.edit_message_text(
            f"🔗 Send me the *{platform}* video URL:",
            call.message.chat.id,
            call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button(),
        )

    @bot.message_handler(
        func=lambda m: m.from_user.id in _waiting and m.text and m.text.startswith("http")
    )
    @safe_handler
    def download_video(message):
        mode = _waiting.pop(message.from_user.id, None)
        url = message.text.strip()

        status = bot.send_message(message.chat.id, "⏳ Downloading... Please wait.")

        try:
            import yt_dlp

            audio_only = (mode == "vid_audio")
            ydl_opts = {
                "format": "bestaudio/best" if audio_only else "best[filesize<50M]/best",
                "outtmpl": f"/tmp/%(id)s.%(ext)s",
                "quiet": True,
                "noplaylist": True,
                "merge_output_format": "mp4",
            }
            if audio_only:
                ydl_opts["postprocessors"] = [{
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                }]

            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                fname = ydl.prepare_filename(info)
                if audio_only:
                    fname = os.path.splitext(fname)[0] + ".mp3"

            bot.delete_message(message.chat.id, status.message_id)

            if audio_only:
                with open(fname, "rb") as f:
                    bot.send_audio(message.chat.id, f, title=info.get("title", "Audio"))
            else:
                with open(fname, "rb") as f:
                    bot.send_video(
                        message.chat.id, f,
                        caption=f"🎬 {info.get('title', 'Video')}",
                        supports_streaming=True,
                    )
            os.remove(fname)

        except Exception as e:
            bot.edit_message_text(
                f"❌ Download failed: `{e}`\n\nMake sure the URL is valid and the video is public.",
                message.chat.id, status.message_id, parse_mode="Markdown"
            )

        bot.send_message(
            message.chat.id,
            "🏠 Back to menu:",
            reply_markup=back_button(),
        )
