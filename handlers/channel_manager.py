import telebot
from utils.keyboards import channel_menu_keyboard, back_button
from utils.decorators import safe_handler
from database.db import save_scheduled_post, get_pending_posts, mark_post_sent
from config import ADMIN_ID

_waiting = {}


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_channel")
    @safe_handler
    def channel_menu(call):
        bot.edit_message_text(
            "📢 *Channel Manager*\n\nManage your channels:",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=channel_menu_keyboard(),
        )

    @bot.callback_query_handler(func=lambda c: c.data == "chan_post_now")
    @safe_handler
    def post_now_start(call):
        _waiting[call.from_user.id] = {"mode": "post_now", "step": "channel"}
        bot.edit_message_text(
            "📢 *Post Now*\n\nSend the channel username (e.g. @mychannel):",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_channel"),
        )

    @bot.callback_query_handler(func=lambda c: c.data == "chan_schedule")
    @safe_handler
    def schedule_start(call):
        _waiting[call.from_user.id] = {"mode": "schedule", "step": "channel"}
        bot.edit_message_text(
            "⏰ *Schedule Post*\n\nSend the channel username (e.g. @mychannel):",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_channel"),
        )

    @bot.callback_query_handler(func=lambda c: c.data == "chan_welcome")
    @safe_handler
    def welcome_message(call):
        bot.edit_message_text(
            "👋 *Welcome Message System*\n\n"
            "To auto-send welcome messages:\n\n"
            "1. Add the bot to your group as admin\n"
            "2. The bot will automatically greet new members",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_channel"),
        )

    @bot.callback_query_handler(func=lambda c: c.data == "chan_pending")
    @safe_handler
    def show_pending(call):
        posts = get_pending_posts()
        if not posts:
            bot.edit_message_text(
                "📋 No pending scheduled posts.",
                call.message.chat.id, call.message.message_id,
                reply_markup=back_button("menu_channel"),
            )
            return
        text = "📋 *Pending Scheduled Posts:*\n\n"
        for p in posts[:5]:
            text += f"• {p['channel']} — {p['post_at']}\n  _{p['content'][:50]}..._\n\n"
        bot.edit_message_text(text, call.message.chat.id, call.message.message_id,
                              parse_mode="Markdown", reply_markup=back_button("menu_channel"))

    @bot.message_handler(
        func=lambda m: m.from_user.id in _waiting and m.text
    )
    @safe_handler
    def handle_channel_input(message):
        state = _waiting.get(message.from_user.id)
        if not state:
            return

        mode = state["mode"]
        step = state["step"]

        if step == "channel":
            state["channel"] = message.text.strip()
            state["step"] = "content"
            bot.send_message(message.chat.id, "✏️ Now send the post content:")

        elif step == "content":
            state["content"] = message.text.strip()
            if mode == "post_now":
                try:
                    bot.send_message(state["channel"], state["content"])
                    del _waiting[message.from_user.id]
                    bot.send_message(
                        message.chat.id, "✅ Posted successfully!",
                        reply_markup=back_button("menu_channel")
                    )
                except Exception as e:
                    bot.send_message(message.chat.id, f"❌ Failed: {e}")
            elif mode == "schedule":
                state["step"] = "time"
                bot.send_message(
                    message.chat.id,
                    "⏰ Send the post time in format:\n`YYYY-MM-DD HH:MM`",
                    parse_mode="Markdown"
                )

        elif step == "time":
            post_at = message.text.strip()
            save_scheduled_post(
                message.from_user.id,
                state["channel"],
                state["content"],
                post_at,
            )
            del _waiting[message.from_user.id]
            bot.send_message(
                message.chat.id,
                f"✅ Post scheduled for `{post_at}` in {state['channel']}",
                parse_mode="Markdown",
                reply_markup=back_button("menu_channel"),
            )

    # ── Auto welcome for new members ──────────────────────────────────────────

    @bot.message_handler(content_types=["new_chat_members"])
    @safe_handler
    def welcome_new_member(message):
        for user in message.new_chat_members:
            if user.is_bot:
                continue
            name = user.first_name or "there"
            bot.send_message(
                message.chat.id,
                f"👋 Welcome, *{name}*! Glad to have you here! 🎉",
                parse_mode="Markdown",
            )
