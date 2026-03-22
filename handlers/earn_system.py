import telebot
from telebot.types import InlineKeyboardMarkup, InlineKeyboardButton
from utils.keyboards import earn_menu_keyboard, back_button
from utils.decorators import safe_handler
from database.db import (
    get_user, add_coins, deduct_coins,
    has_completed_task, complete_task,
    create_withdrawal, get_withdrawals,
)
from config import FORCE_JOIN_CHANNEL, TASK_REWARD, REFERRAL_BONUS, MIN_WITHDRAW

_waiting = {}


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_earn")
    @safe_handler
    def earn_menu(call):
        bot.edit_message_text(
            "💰 *Earn & Task System*\n\nComplete tasks to earn coins!",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=earn_menu_keyboard(),
        )

    @bot.callback_query_handler(func=lambda c: c.data == "earn_balance")
    @safe_handler
    def show_balance(call):
        user = get_user(call.from_user.id)
        coins = user["coins"] if user else 0
        bot.edit_message_text(
            f"💰 *Your Balance*\n\n🪙 Coins: `{coins}`\n\n"
            f"Minimum withdrawal: {MIN_WITHDRAW} coins",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_earn"),
        )

    @bot.callback_query_handler(func=lambda c: c.data == "earn_join")
    @safe_handler
    def join_task(call):
        if not FORCE_JOIN_CHANNEL:
            bot.answer_callback_query(call.id, "⚠️ No channel configured")
            return

        if has_completed_task(call.from_user.id, "join_channel"):
            bot.answer_callback_query(call.id, "✅ Already completed!")
            return

        kb = InlineKeyboardMarkup()
        kb.add(
            InlineKeyboardButton("📢 Join Channel", url=f"[t.me](https://t.me/{FORCE_JOIN_CHANNEL.lstrip()'@')}"),
            InlineKeyboardButton("✅ Verify Join",  callback_data="earn_verify_join"),
        )
        kb.add(InlineKeyboardButton("🔙 Back", callback_data="menu_earn"))
        bot.edit_message_text(
            f"📢 *Join Channel Task*\n\n"
            f"1. Join {FORCE_JOIN_CHANNEL}\n"
            f"2. Press ✅ Verify Join\n\n"
            f"Reward: 🪙 {TASK_REWARD} coins",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=kb,
        )

    @bot.callback_query_handler(func=lambda c: c.data == "earn_verify_join")
    @safe_handler
    def verify_join(call):
        if not FORCE_JOIN_CHANNEL:
            return

        if has_completed_task(call.from_user.id, "join_channel"):
            bot.answer_callback_query(call.id, "✅ Already rewarded!")
            return

        try:
            member = bot.get_chat_member(FORCE_JOIN_CHANNEL, call.from_user.id)
            if member.status in ["member", "administrator", "creator"]:
                complete_task(call.from_user.id, "join_channel")
                add_coins(call.from_user.id, TASK_REWARD)
                bot.answer_callback_query(call.id, f"✅ +{TASK_REWARD} coins awarded!")
                bot.edit_message_text(
                    f"🎉 *Task Complete!*\nYou earned 🪙 {TASK_REWARD} coins!",
                    call.message.chat.id, call.message.message_id,
                    parse_mode="Markdown",
                    reply_markup=back_button("menu_earn"),
                )
            else:
                bot.answer_callback_query(call.id, "❌ You haven't joined yet!", show_alert=True)
        except Exception:
            bot.answer_callback_query(call.id, "⚠️ Verification failed. Make sure the bot is an admin.", show_alert=True)

    @bot.callback_query_handler(func=lambda c: c.data == "earn_referral")
    @safe_handler
    def show_referral(call):
        user_id = call.from_user.id
        bot_info = bot.get_me()
        ref_link = f"[t.me](https://t.me/{bot_info.username}?start={user_id})"
        bot.edit_message_text(
            f"👥 *Referral System*\n\n"
            f"Share your link and earn 🪙 {REFERRAL_BONUS} coins per referral!\n\n"
            f"🔗 Your link:\n`{ref_link}`",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_earn"),
        )

    @bot.callback_query_handler(func=lambda c: c.data == "earn_withdraw")
    @safe_handler
    def withdraw_start(call):
        user = get_user(call.from_user.id)
        if not user or user["coins"] < MIN_WITHDRAW:
            bot.answer_callback_query(
                call.id,
                f"❌ Need {MIN_WITHDRAW} coins. You have {user['coins'] if user else 0}.",
                show_alert=True,
            )
            return

        _waiting[call.from_user.id] = "withdraw"
        bot.edit_message_text(
            f"💸 *Withdraw Coins*\n\n"
            f"Balance: 🪙 {user['coins']} coins\n\n"
            f"Send withdrawal details in this format:\n"
            f"`METHOD | ADDRESS | AMOUNT`\n\n"
            f"_Example:_ `PayPal | email@example.com | 100`",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_earn"),
        )

    @bot.callback_query_handler(func=lambda c: c.data == "earn_history")
    @safe_handler
    def withdrawal_history(call):
        history = get_withdrawals(call.from_user.id)
        if not history:
            bot.edit_message_text(
                "📜 No withdrawal history.",
                call.message.chat.id, call.message.message_id,
                reply_markup=back_button("menu_earn"),
            )
            return
        text = "📜 *Withdrawal History:*\n\n"
        for w in history:
            status_emoji = {"pending": "⏳", "approved": "✅", "rejected": "❌"}.get(w["status"], "❓")
            text += f"{status_emoji} {w['amount']} coins via {w['method']} — {w['status']}\n"
        bot.edit_message_text(
            text, call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button("menu_earn"),
        )

    @bot.message_handler(
        func=lambda m: _waiting.get(m.from_user.id) == "withdraw" and m.text
    )
    @safe_handler
    def process_withdrawal(message):
        _waiting.pop(message.from_user.id, None)
        parts = [p.strip() for p in message.text.split("|")]
        if len(parts) < 3:
            bot.send_message(message.chat.id, "❌ Invalid format. Use: METHOD | ADDRESS | AMOUNT")
            return

        method, address, amount_str = parts[0], parts[1], parts[2]
        try:
            amount = int(amount_str)
        except ValueError:
            bot.send_message(message.chat.id, "❌ Invalid amount.")
            return

        if not deduct_coins(message.from_user.id, amount):
            bot.send_message(message.chat.id, "❌ Insufficient balance.")
            return

        create_withdrawal(message.from_user.id, amount, method, address)
        bot.send_message(
            message.chat.id,
            f"✅ *Withdrawal requested!*\n\n"
            f"💸 Amount: {amount} coins\n"
            f"📬 Method: {method}\n"
            f"📍 Address: {address}\n\n"
            f"Status: ⏳ Pending review",
            parse_mode="Markdown",
            reply_markup=back_button("menu_earn"),
        )
