import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from utils.keyboards import study_menu_keyboard, back_button
from utils.decorators import safe_handler
from database.db import (
    save_note, get_notes, delete_note,
    save_quiz_score, get_quiz_history
)

_waiting = {}  # user_id -> mode

QUIZ_QUESTIONS = [
    {"q": "What is the capital of France?",     "options": ["Berlin","Paris","Madrid","Rome"],         "ans": 1},
    {"q": "H₂O is the formula for?",           "options": ["Salt","Water","Oxygen","Hydrogen"],        "ans": 1},
    {"q": "How many continents are there?",     "options": ["5","6","7","8"],                          "ans": 2},
    {"q": "Who wrote Romeo and Juliet?",        "options": ["Dickens","Shakespeare","Twain","Austen"],  "ans": 1},
    {"q": "Speed of light (approx)?",          "options": ["300k km/s","150k km/s","500k km/s","1m km/s"], "ans": 0},
]

_quiz_state = {}  # user_id -> {"idx": 0, "score": 0}


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_study")
    @safe_handler
    def study_menu(call):
        bot.edit_message_text(
            "📚 *Study Tools*\n\nWhat would you like to do?",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=study_menu_keyboard(),
        )

    # ── Quiz ──────────────────────────────────────────────────────────────────

    @bot.callback_query_handler(func=lambda c: c.data == "study_quiz")
    @safe_handler
    def start_quiz(call):
        _quiz_state[call.from_user.id] = {"idx": 0, "score": 0}
        send_quiz_question(bot, call.message.chat.id, call.from_user.id)

    def send_quiz_question(bot, chat_id, user_id):
        state = _quiz_state.get(user_id)
        if not state or state["idx"] >= len(QUIZ_QUESTIONS):
            finish_quiz(bot, chat_id, user_id)
            return

        q = QUIZ_QUESTIONS[state["idx"]]
        kb = InlineKeyboardMarkup(row_width=2)
        for i, opt in enumerate(q["options"]):
            kb.add(InlineKeyboardButton(opt, callback_data=f"quiz_ans_{i}"))
        bot.send_message(
            chat_id,
            f"❓ *Q{state['idx']+1}/{len(QUIZ_QUESTIONS)}:* {q['q']}",
            parse_mode="Markdown",
            reply_markup=kb,
        )

    def finish_quiz(bot, chat_id, user_id):
        state = _quiz_state.pop(user_id, {})
        score = state.get("score", 0)
        total = len(QUIZ_QUESTIONS)
        save_quiz_score(user_id, score, total)
        emoji = "🏆" if score == total else "✅" if score >= total // 2 else "😅"
        bot.send_message(
            chat_id,
            f"{emoji} *Quiz Complete!*\n\nScore: *{score}/{total}*",
            parse_mode="Markdown",
            reply_markup=back_button("menu_study"),
        )

    @bot.callback_query_handler(func=lambda c: c.data.startswith("quiz_ans_"))
    @safe_handler
    def handle_quiz_answer(call):
        user_id = call.from_user.id
        state = _quiz_state.get(user_id)
        if not state:
            return

        idx = state["idx"]
        chosen = int(call.data.replace("quiz_ans_", ""))
        correct = QUIZ_QUESTIONS[idx]["ans"]

        if chosen == correct:
            state["score"] += 1
            bot.answer_callback_query(call.id, "✅ Correct!")
        else:
            correct_text = QUIZ_QUESTIONS[idx]["options"][correct]
            bot.answer_callback_query(call.id, f"❌ Wrong! Answer: {correct_text}")

        state["idx"] += 1
        send_quiz_question(bot, call.message.chat.id, user_id)

    # ── Notes ─────────────────────────────────────────────────────────────────

    @bot.callback_query_handler(func=lambda c: c.data == "study_note")
    @safe_handler
    def save_note_start(call):
        _waiting[call.from_user.id] = "note_title"
        bot.edit_message_text(
            "📝 *Save Note*\n\nSend me the note title:",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_study"),
        )

    @bot.callback_query_handler(func=lambda c: c.data == "study_notes_list")
    @safe_handler
    def list_notes(call):
        notes = get_notes(call.from_user.id)
        if not notes:
            bot.edit_message_text(
                "📋 No notes yet. Start saving notes!",
                call.message.chat.id, call.message.message_id,
                reply_markup=back_button("menu_study"),
            )
            return

        kb = InlineKeyboardMarkup(row_width=1)
        for n in notes:
            kb.add(InlineKeyboardButton(
                f"📝 {n['title']}", callback_data=f"note_view_{n['id']}"
            ))
        kb.add(InlineKeyboardButton("🔙 Back", callback_data="menu_study"))
        bot.edit_message_text(
            f"📋 *Your Notes ({len(notes)}):*",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=kb,
        )

    @bot.callback_query_handler(func=lambda c: c.data.startswith("note_view_"))
    @safe_handler
    def view_note(call):
        note_id = call.data.replace("note_view_", "")
        notes = get_notes(call.from_user.id)
        note = next((n for n in notes if str(n["id"]) == note_id), None)
        if not note:
            bot.answer_callback_query(call.id, "Note not found")
            return

        kb = InlineKeyboardMarkup()
        kb.add(
            InlineKeyboardButton("🗑️ Delete", callback_data=f"note_del_{note_id}"),
            InlineKeyboardButton("🔙 Back",   callback_data="study_notes_list"),
        )
        bot.edit_message_text(
            f"📝 *{note['title']}*\n\n{note['content']}\n\n🕐 {note['created_at']}",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=kb,
        )

    @bot.callback_query_handler(func=lambda c: c.data.startswith("note_del_"))
    @safe_handler
    def delete_note_cb(call):
        note_id = int(call.data.replace("note_del_", ""))
        delete_note(note_id, call.from_user.id)
        bot.answer_callback_query(call.id, "🗑️ Note deleted")
        list_notes(call)

    @bot.callback_query_handler(func=lambda c: c.data == "study_history")
    @safe_handler
    def quiz_history(call):
        history = get_quiz_history(call.from_user.id)
        if not history:
            bot.edit_message_text(
                "📊 No quiz history yet.",
                call.message.chat.id, call.message.message_id,
                reply_markup=back_button("menu_study"),
            )
            return
        text = "📊 *Quiz History:*\n\n"
        for h in history:
            text += f"• {h['score']}/{h['total']} — {h['played_at'][:10]}\n"
        bot.edit_message_text(
            text, call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_study"),
        )

    @bot.message_handler(
        func=lambda m: m.from_user.id in _waiting and m.text
    )
    @safe_handler
    def handle_note_input(message):
        mode = _waiting.get(message.from_user.id)
        if mode == "note_title":
            _waiting[message.from_user.id] = ("note_content", message.text.strip())
            bot.send_message(message.chat.id, "✅ Title saved! Now send the note content:")
        elif isinstance(mode, tuple) and mode[0] == "note_content":
            title = mode[1]
            content = message.text.strip()
            save_note(message.from_user.id, title, content)
            del _waiting[message.from_user.id]
            bot.send_message(
                message.chat.id,
                f"✅ *Note saved!*\n📝 Title: {title}",
                parse_mode="Markdown",
                reply_markup=back_button("menu_study"),
            )

    @bot.callback_query_handler(func=lambda c: c.data == "study_reminder")
    @safe_handler
    def reminder_info(call):
        bot.edit_message_text(
            "⏰ *Study Reminder*\n\n"
            "Send your reminder in this format:\n"
            "`YYYY-MM-DD HH:MM | Your reminder text`\n\n"
            "_Example:_ `2025-12-01 09:00 | Study Python chapter 5`",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_study"),
        )
