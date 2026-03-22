import functools
import logging

logger = logging.getLogger(__name__)


def safe_handler(func):
    """Catch and log exceptions in any handler without crashing the bot."""
    @functools.wraps(func)
    def wrapper(message_or_call, *args, **kwargs):
        try:
            return func(message_or_call, *args, **kwargs)
        except Exception as e:
            logger.error(f"Error in {func.__name__}: {e}", exc_info=True)
            try:
                # Works for both Message and CallbackQuery
                if hasattr(message_or_call, "message"):
                    chat_id = message_or_call.message.chat.id
                else:
                    chat_id = message_or_call.chat.id
                from bot import bot
                bot.send_message(chat_id, f"⚠️ Something went wrong: `{e}`", parse_mode="Markdown")
            except Exception:
                pass
    return wrapper
