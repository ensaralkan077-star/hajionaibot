# steam_finder_bot.py
# Python 3.10+, Pydroid 3 uyumlu
# Bağımlılık: pip install pyTelegramBotAPI

import json
import os
import random
import telebot
from telebot import types

BOT_TOKEN = "8602623099:AAHahnHZoWczFLLEimImB1PixXpO76X4-3U"
RAW_FILE = "accounts.json"

bot = telebot.TeleBot(BOT_TOKEN)

POPULAR = [
    ("GTA V", "gta v"),
    ("GTA IV", "gta 4"),
    ("Forza Horizon 5", "forza horizon 5"),
    ("Forza Horizon 4", "forza horizon 4"),
    ("Cyberpunk 2077", "cyberpunk"),
    ("RDR2", "red dead"),
    ("Witcher 3", "witcher"),
    ("RE 4", "resident evil 4"),
    ("RE Village", "resident evil village"),
    ("Spider-Man", "spider"),
    ("FIFA/FC", "fifa"),
    ("Elden Ring", "elden ring"),
    ("Mafia", "mafia"),
    ("Black Myth Wukong", "wukong"),
    ("God of War", "god of war"),
    ("The Last of Us", "last of us"),
    ("Hogwarts Legacy", "hogwarts"),
    ("Assetto Corsa", "assetto corsa"),
    ("ETS2", "euro truck"),
    ("BeamNG", "beamng"),
    ("Rust", "rust"),
    ("Dying Light", "dying light"),
    ("Metro Exodus", "metro exodus"),
    ("Sekiro", "sekiro"),
    ("Ghost of Tsushima", "ghost of tsushima"),
    ("Horizon", "horizon"),
    ("Dark Souls", "dark souls"),
    ("Mortal Kombat", "mortal kombat"),
    ("Fallout", "fallout"),
    ("Skyrim", "skyrim"),
]

POPULAR_PAGE_SIZE = 5
PAGE_SIZE = 5

URL_MARKERS = ("http://", "https://", "funpay.com", "playerok.com",
               "t.me/", "70games.net", "pokopow.com", "steamkk.com",
               "www.", ".store", ".net")


def is_url_like(s):
    low = s.lower()
    return any(m in low for m in URL_MARKERS)


def normalize(raw):
    out = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        login = (item.get("l") or item.get("login") or "").strip()
        password = (item.get("p") or item.get("password") or "").strip()
        games_raw = item.get("g") or item.get("games") or ""
        if not login or not password or is_url_like(password):
            continue
        if isinstance(games_raw, str):
            games = [g.strip() for g in games_raw.split(",") if g.strip()]
        elif isinstance(games_raw, list):
            games = [str(g).strip() for g in games_raw if str(g).strip()]
        else:
            games = []
        games = [g for g in games
                 if "фото" not in g.lower()
                 and "и другие" not in g.lower()
                 and "много" not in g.lower()]
        out.append({"login": login, "password": password, "games": games})
    return out


_ACCOUNTS_CACHE = None


def load_accounts():
    global _ACCOUNTS_CACHE
    if _ACCOUNTS_CACHE is not None:
        return _ACCOUNTS_CACHE
    if not os.path.exists(RAW_FILE):
        _ACCOUNTS_CACHE = []
        return []
    try:
        with open(RAW_FILE, "r", encoding="utf-8") as f:
            raw = json.load(f)
        _ACCOUNTS_CACHE = normalize(raw)
    except Exception:
        _ACCOUNTS_CACHE = []
    return _ACCOUNTS_CACHE


def find(accounts, query):
    q = query.lower().strip()
    if not q:
        return []
    results = []
    for acc in accounts:
        if q in acc["login"].lower():
            results.append(acc)
            continue
        if any(q in g.lower() for g in acc.get("games", [])):
            results.append(acc)
    return results


def card_text(acc, idx=None):
    prefix = f"#{idx}  " if idx else ""
    games = ", ".join(acc.get("games", [])) or "—"
    if len(games) > 200:
        games = games[:200] + "…"
    return (
        f"{prefix}🔑 <b>{acc['login']}</b>\n"
        f"🔒 <code>{acc['password']}</code>\n"
        f"🎮 {games}"
    )


def card_keyboard(acc):
    kb = types.InlineKeyboardMarkup()
    kb.add(
        types.InlineKeyboardButton("📋 Login", callback_data=f"cp_l:{acc['login']}"),
        types.InlineKeyboardButton("🔐 Parola", callback_data=f"cp_p:{acc['password']}"),
    )
    return kb


def safe_edit(call, text, keyboard=None):
    try:
        bot.edit_message_text(
            text,
            call.message.chat.id,
            call.message.message_id,
            parse_mode="HTML",
            reply_markup=keyboard,
        )
    except telebot.apihelper.ApiTelegramException:
        pass


def main_menu():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🔍 Oyun Ara", callback_data="menu_search"),
        types.InlineKeyboardButton("🎲 Rastgele", callback_data="menu_random"),
    )
    kb.add(
        types.InlineKeyboardButton("⭐ Popüler", callback_data="menu_popular"),
        types.InlineKeyboardButton("❓ Yardım", callback_data="menu_help"),
    )
    return kb


def popular_menu(page=0):
    total_pages = (len(POPULAR) + POPULAR_PAGE_SIZE - 1) // POPULAR_PAGE_SIZE
    page = max(0, min(page, total_pages - 1))
    start = page * POPULAR_PAGE_SIZE
    chunk = POPULAR[start:start + POPULAR_PAGE_SIZE]

    kb = types.InlineKeyboardMarkup(row_width=1)
    for label, q in chunk:
        kb.add(types.InlineKeyboardButton(label, callback_data=f"pop:{q}"))

    nav = []
    if page > 0:
        nav.append(types.InlineKeyboardButton("⬅️", callback_data=f"pop_page:{page-1}"))
    nav.append(types.InlineKeyboardButton(f"{page+1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav.append(types.InlineKeyboardButton("➡️", callback_data=f"pop_page:{page+1}"))
    kb.row(*nav)
    kb.add(types.InlineKeyboardButton("⬅️ Menüye Dön", callback_data="menu_back"))
    return kb


@bot.message_handler(commands=["start"])
def cmd_start(message):
    bot.send_message(
        message.chat.id,
        "🎮 <b>Steam Hesap Bulucu</b>\n\nNe yapmak istersin?",
        parse_mode="HTML",
        reply_markup=main_menu(),
    )


@bot.message_handler(func=lambda m: m.text and not m.text.startswith("/"))
def on_text(message):
    query = message.text.strip()
    if len(query) < 2:
        bot.reply_to(message, "En az 2 karakter yaz.")
        return
    _send_results(message.chat.id, query, 0)


def _send_results(chat_id, query, page):
    accounts = load_accounts()
    if not accounts:
        bot.send_message(chat_id, "Veritabanı boş. accounts.json yok.")
        return
    results = find(accounts, query)
    if not results:
        bot.send_message(chat_id, f"❌ '{query}' için sonuç yok.")
        return

    total_pages = (len(results) + PAGE_SIZE - 1) // PAGE_SIZE
    page = max(0, min(page, total_pages - 1))
    start = page * PAGE_SIZE
    chunk = results[start:start + PAGE_SIZE]

    bot.send_message(
        chat_id,
        f"🔎 <b>{query}</b> — {len(results)} sonuç ({page+1}/{total_pages})",
        parse_mode="HTML",
    )
    for i, acc in enumerate(chunk, start=start + 1):
        bot.send_message(
            chat_id,
            card_text(acc, i),
            parse_mode="HTML",
            reply_markup=card_keyboard(acc),
        )

    kb = types.InlineKeyboardMarkup(row_width=3)
    nav = []
    if page > 0:
        nav.append(types.InlineKeyboardButton("⬅️", callback_data=f"pg:{query}:{page-1}"))
    nav.append(types.InlineKeyboardButton(f"{page+1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav.append(types.InlineKeyboardButton("➡️", callback_data=f"pg:{query}:{page+1}"))
    kb.row(*nav)
    kb.add(types.InlineKeyboardButton("🏠 Ana Menü", callback_data="menu_back"))
    bot.send_message(chat_id, "Sayfa:", reply_markup=kb)


@bot.callback_query_handler(func=lambda call: True)
def on_callback(call):
    data = call.data

    if data == "noop":
        bot.answer_callback_query(call.id)
        return

    if data == "menu_back":
        safe_edit(call, "🎮 <b>Steam Hesap Bulucu</b>\n\nNe yapmak istersin?", main_menu())
        bot.answer_callback_query(call.id)
        return

    if data == "menu_search":
        safe_edit(call, "🔍 Oyun adını yaz (örn: <code>forza</code>, <code>gta v</code>)", None)
        bot.answer_callback_query(call.id)
        return

    if data == "menu_random":
        accounts = load_accounts()
        if not accounts:
            bot.answer_callback_query(call.id, "Veritabanı boş.", show_alert=True)
            return
        acc = random.choice(accounts)
        bot.send_message(
            call.message.chat.id,
            card_text(acc),
            parse_mode="HTML",
            reply_markup=card_keyboard(acc),
        )
        bot.answer_callback_query(call.id)
        return

    if data == "menu_popular":
        safe_edit(call, "⭐ <b>Popüler Oyunlar</b>\n\nSayfa 1:", popular_menu(0))
        bot.answer_callback_query(call.id)
        return

    if data.startswith("pop_page:"):
        page = int(data.split(":", 1)[1])
        safe_edit(
            call,
            f"⭐ <b>Popüler Oyunlar</b>\n\nSayfa {page+1}:",
            popular_menu(page),
        )
        bot.answer_callback_query(call.id)
        return

    if data == "menu_help":
        safe_edit(
            call,
            "❓ <b>Yardım</b>\n\n"
            "• <b>Oyun Ara</b> — oyun adı yaz, hesap bulur\n"
            "• <b>Rastgele</b> — rastgele hesap atar\n"
            "• <b>Popüler</b> — hazır oyun butonları\n\n"
            "Herhangi bir metin yazarsan da arar.",
            main_menu(),
        )
        bot.answer_callback_query(call.id)
        return

    if data.startswith("pop:"):
        query = data.split(":", 1)[1]
        _send_results(call.message.chat.id, query, 0)
        bot.answer_callback_query(call.id)
        return

    if data.startswith("pg:"):
        _, query, page = data.split(":")
        _send_results(call.message.chat.id, query, int(page))
        bot.answer_callback_query(call.id)
        return

    if data.startswith("cp_l:"):
        login = data.split(":", 1)[1]
        bot.answer_callback_query(call.id, f"Login: {login}", show_alert=True)
        return

    if data.startswith("cp_p:"):
        password = data.split(":", 1)[1]
        bot.answer_callback_query(call.id, f"Parola: {password}", show_alert=True)
        return


if __name__ == "__main__":
    print("Bot başlıyor...")
    bot.infinity_polling(timeout=30)(call.id)
        return

    if data.startswith("pg:"):
        _, query, page = data.split(":")
        _send_results(call.message.chat.id, query, int(page))
        bot.answer_callback_query(call.id)
        return

    if data.startswith("cp_l:"):
        login = data.split(":", 1)[1]
        bot.answer_callback_query(call.id, f"Login: {login}", show_alert=True)
        return

    if data.startswith("cp_p:"):
        password = data.split(":", 1)[1]
        bot.answer_callback_query(call.id, f"Parola: {password}", show_alert=True)
        return


if __name__ == "__main__":
    print("Bot başlıyor...")
    bot.infinity_polling(timeout=30)
