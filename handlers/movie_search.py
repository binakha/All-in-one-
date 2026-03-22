import telebot
from utils.keyboards import back_button
from utils.helpers import search_movie
from utils.decorators import safe_handler
from config import OMDB_API_KEY

_waiting = set()


def register(bot: telebot.TeleBot):

    @bot.callback_query_handler(func=lambda c: c.data == "menu_movie")
    @safe_handler
    def movie_menu(call):
        _waiting.add(call.from_user.id)
        bot.edit_message_text(
            "🎬 *Movie / Series Search*\n\nSend me the movie or series name:",
            call.message.chat.id, call.message.message_id,
            parse_mode="Markdown",
            reply_markup=back_button(),
        )

    @bot.message_handler(
        func=lambda m: m.from_user.id in _waiting and m.text
    )
    @safe_handler
    def search_movie_handler(message):
        _waiting.discard(message.from_user.id)
        title = message.text.strip()
        status = bot.send_message(message.chat.id, f"🔍 Searching for *{title}*...", parse_mode="Markdown")

        if not OMDB_API_KEY:
            bot.edit_message_text(
                "⚠️ OMDB_API_KEY not configured. Get a free key at omdbapi.com",
                message.chat.id, status.message_id,
            )
            return

        data = search_movie(title, OMDB_API_KEY)
        bot.delete_message(message.chat.id, status.message_id)

        if not data:
            bot.send_message(message.chat.id, f"❌ Movie '{title}' not found.", reply_markup=back_button())
            return

        text = (
            f"🎬 *{data.get('Title')}* ({data.get('Year')})\n\n"
            f"📊 Rating: ⭐ {data.get('imdbRating')}/10\n"
            f"🎭 Genre: {data.get('Genre')}\n"
            f"🌍 Country: {data.get('Country')}\n"
            f"⏱️ Runtime: {data.get('Runtime')}\n"
            f"🎬 Director: {data.get('Director')}\n"
            f"👥 Actors: {data.get('Actors')}\n\n"
            f"📝 *Plot:*\n{data.get('Plot')}\n\n"
            f"🔗 [IMDb](https://www.imdb.com/title/{data.get('imdbID')})"
        )

        poster = data.get("Poster")
        if poster and poster != "N/A":
            bot.send_photo(message.chat.id, poster, caption=text,
                           parse_mode="Markdown", reply_markup=back_button())
        else:
            bot.send_message(message.chat.id, text, parse_mode="Markdown",
                             reply_markup=back_button(), disable_web_page_preview=False)
