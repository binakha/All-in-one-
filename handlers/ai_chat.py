import telebot
from utils.keyboards import back_button
from utils.helpers import openrouter_chat
from utils.decorators import safe_handler
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton

# Conversation history per user
_conversations = {}
_active_users = set()


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_ai_chat")
    @safe_handler
    def ai_chat_menu(call):
        _active_users.add(call.from_user.id)
        _conversations[call.from_user.id] = [
            {"role": "system", "content": "You are a helpful, friendly AI assistant."}
        ]
        kb = InlineKeyboardMarkup()
        kb.add(
            InlineKeyboardButton("🗑️ Clear Chat", callback_data="chat_clear"),
            InlineKeyboardButton("🔙 Back",       callback_data="chat_exit"),
        )
        bot.edit_message_text(
            "🤖 *AI Chat Mode*\n\nHello! I'm your AI assistant. Ask me anything!\n"
            "Type your message below:",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=kb,
        )

    @bot.callback_query_handler(func=lambda c: c.data == "chat_clear")
    @safe_handler
    def clear_chat(call):
        _conversations[call.from_user.id] = [
            {"role": "system", "content": "You are a helpful, friendly AI assistant."}
        ]
        bot.answer_callback_query(call.id, "✅ Chat cleared!")

    @bot.callback_query_handler(func=lambda c: c.data == "chat_exit")
    @safe_handler
    def exit_chat(call):
        _active_users.discard(call.from_user.id)
        from utils.keyboards import main_menu_keyboard
        bot.edit_message_text(
            "👋 *Hi Sir, Welcome To My Super Utility Bot*\n"
            "Please Select A Feature From The Menu Below.",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=main_menu_keyboard(),
        )

    @bot.message_handler(
        func=lambda m: m.from_user.id in _active_users and m.text
    )
    @safe_handler
    def handle_ai_message(message):
        if message.from_user.id not in _active_users:
            return

        user_text = message.text.strip()
        history = _conversations.setdefault(message.from_user.id, [
            {"role": "system", "content": "You are a helpful AI assistant."}
        ])
        history.append({"role": "user", "content": user_text})

        typing = bot.send_message(message.chat.id, "🤔 Thinking...")
        reply = openrouter_chat(history)
        history.append({"role": "assistant", "content": reply})

        # Keep context manageable
        if len(history) > 21:
            history = [history[0]] + history[-20:]
            _conversations[message.from_user.id] = history

        bot.delete_message(message.chat.id, typing.message_id)

        kb = InlineKeyboardMarkup()
        kb.add(
            InlineKeyboardButton("🗑️ Clear Chat", callback_data="chat_clear"),
            InlineKeyboardButton("🔙 Exit Chat",  callback_data="chat_exit"),
        )
        bot.send_message(
            message.chat.id,
            f"🤖 {reply}",
            reply_markup=kb,
        )
