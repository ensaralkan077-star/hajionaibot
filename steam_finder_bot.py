# steam_finder_bot.py
# Python 3.10+
# Bağımlılık: pip install pyTelegramBotAPI

import json
import os
import random
import time
import telebot
from telebot import types

BOT_TOKEN = "8602623099:AAHahnHZoWczFLLEimImB1PixXpO76X4-3U"
RAW_FILE = "accounts.json"
GATE_PASSWORD = "CrackTurkey"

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

SESSION = {}
AUTHORIZED = set()  # chat_id'ler

URL_MARKERS = ("http://", "https://", "funpay.com", "playerok.com",
               "t.me/", "70games.net", "pokopow.com", "steamkk.com",
               "www.", ".store", ".net")

# Slot karışım kareleri (sonuç her zaman üç elmas)
SLOT_RANDOM_PAIRS = [
    ("🎁", "🎰", "💎"),
    ("🎰", "💎", "🎁"),
    ("💎", "🎁", "🎰"),
    ("🎁", "💎", "🎰"),
    ("🎰", "🎁", "💎"),
    ("💎", "🎰", "🎁"),
]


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


def card_block(acc, idx):
    games = ", ".join(acc.get("games", [])) or "—"
    if len(games) > 160:
        games = games[:160] + "…"
    return (
        f"<b>#{idx}  🔑 {acc['login']}</b>\n"
        f"🔒 <code>{acc['password']}</code>\n"
        f"🎮 {games}"
    )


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


def edit_by_id(chat_id, message_id, text, keyboard=None):
    try:
        bot.edit_message_text(
            text,
            chat_id,
            message_id,
            parse_mode="HTML",
            reply_markup=keyboard,
        )
    except telebot.apihelper.ApiTelegramException:
        pass


def gate_prompt(chat_id, message_id=None):
    text = (
        "🔒 <b>ERİŞİM KİLİTLİ</b>\n\n"
        "Bu botu kullanmak için şifre gerekli.\n"
        "Şifreyi yaz:"
    )
    if message_id:
        edit_by_id(chat_id, message_id, text)
    else:
        bot.send_message(chat_id, text, parse_mode="HTML")


def main_menu():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🔍 Oyun Ara", callback_data="menu_search"),
        types.InlineKeyboardButton("🎲 Rastgele", callback_data="menu_random"),
    )
    kb.add(
        types.InlineKeyboardButton("⭐ Popüler Oyunlar", callback_data="menu_popular"),
        types.InlineKeyboardButton("❓ Yardım", callback_data="menu_help"),
    )
    return kb


def popular_menu(page=0):
    total_pages = (len(POPULAR) + POPULAR_PAGE_SIZE - 1) // POPULAR_PAGE_SIZE
    page = max(0, min(page, total_pages - 1))
    start = page * POPULAR_PAGE_SIZE
    chunk = POPULAR[start:start + POPULAR_PAGE_SIZE]

    kb = types.InlineKeyboardMarkup(row_width=2)
    for label, q in chunk:
        kb.add(types.InlineKeyboardButton(f"🎮 {label}", callback_data=f"pop:{q}"))

    nav = []
    if page > 0:
        nav.append(types.InlineKeyboardButton("⬅️", callback_data=f"pop_page:{page-1}"))
    nav.append(types.InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav.append(types.InlineKeyboardButton("➡️", callback_data=f"pop_page:{page+1}"))
    kb.row(*nav)
    kb.add(types.InlineKeyboardButton("⬅️ Ana Menü", callback_data="menu_back"))
    return kb


def loading_frames(query):
    return [
        f"🔍 <b>{query.upper()}</b> aranıyor...\n\n[■□□□□□□□□□] %10",
        f"🔍 <b>{query.upper()}</b> aranıyor...\n\n[■■■□□□□□□□] %35",
        f"🔍 <b>{query.upper()}</b> aranıyor...\n\n[■■■■■■□□□□] %65",
        f"🔍 <b>{query.upper()}</b> aranıyor...\n\n[■■■■■■■■■□] %90",
    ]


def slot_frame(a, b, c):
    return (
        "🎰 <b>ÇARK DÖNÜYOR...</b>\n\n"
        f"┌─────┬─────┬─────┐\n"
        f"│  {a}  │  {b}  │  {c}  │\n"
        f"└─────┴─────┴─────┘\n\n"
        "Şansına güven..."
    )


def slot_win_frame():
    return (
        "🎰 <b>ÇARK DURDU</b>\n\n"
        "┌─────┬─────┬─────┐\n"
        "│  💎  │  💎  │  💎  │\n"
        "└─────┴─────┴─────┘\n\n"
        "🎯 <b>EŞLEŞTİ!</b>"
    )


def build_results_view(chat_id, page):
    data = SESSION.get(chat_id)
    if not data:
        return None, None
    results = data["results"]
    query = data["query"]
    total_pages = (len(results) + PAGE_SIZE - 1) // PAGE_SIZE
    page = max(0, min(page, total_pages - 1))
    data["page"] = page

    start = page * PAGE_SIZE
    chunk = results[start:start + PAGE_SIZE]

    blocks = [card_block(acc, start + i + 1) for i, acc in enumerate(chunk)]
    text = (
        f"🔎 <b>{query.upper()}</b> — {len(results)} sonuç "
        f"(Sayfa {page+1}/{total_pages})\n\n"
        + "\n\n".join(blocks)
    )

    kb = types.InlineKeyboardMarkup(row_width=2)
    for i, acc in enumerate(chunk):
        gi = start + i + 1
        kb.add(
            types.InlineKeyboardButton(f"📋 #{gi} Login", callback_data=f"show_l:{gi}"),
            types.InlineKeyboardButton(f"🔐 #{gi} Parola", callback_data=f"show_p:{gi}"),
        )

    nav = []
    if page > 0:
        nav.append(types.InlineKeyboardButton("⬅️ Önceki", callback_data=f"pg:{page-1}"))
    nav.append(types.InlineKeyboardButton(f"📄 {page+1}/{total_pages}", callback_data="noop"))
    if page < total_pages - 1:
        nav.append(types.InlineKeyboardButton("Sonraki ➡️", callback_data=f"pg:{page+1}"))
    kb.row(*nav)
    kb.add(types.InlineKeyboardButton("🏠 Ana Menü", callback_data="menu_back"))

    return text, kb


def start_search(chat_id, query, page=0, edit_call=None):
    accounts = load_accounts()
    if not accounts:
        msg = "Veritabanı boş. accounts.json yok."
        if edit_call:
            safe_edit(edit_call, msg, main_menu())
        else:
            bot.send_message(chat_id, msg)
        return

    results = find(accounts, query)
    if not results:
        msg = f"❌ '{query}' için sonuç yok."
        if edit_call:
            safe_edit(edit_call, msg, main_menu())
        else:
            bot.send_message(chat_id, msg, reply_markup=main_menu())
        return

    SESSION[chat_id] = {"query": query, "page": page, "results": results}

    frames = loading_frames(query)
    if edit_call:
        msg_id = edit_call.message.message_id
        for f in frames:
            edit_by_id(chat_id, msg_id, f)
            time.sleep(0.8)
        text, kb = build_results_view(chat_id, page)
        edit_by_id(chat_id, msg_id, text, kb)
    else:
        m = bot.send_message(chat_id, frames[0], parse_mode="HTML")
        for f in frames[1:]:
            edit_by_id(chat_id, m.message_id, f)
            time.sleep(0.8)
        text, kb = build_results_view(chat_id, page)
        edit_by_id(chat_id, m.message_id, text, kb)


def run_slot(chat_id, msg_id):
    """Her zaman 💎💎💎 ile biter."""
    # 1) karışık dönüş
    steps = 7
    for i in range(steps):
        a, b, c = random.choice(SLOT_RANDOM_PAIRS)
        edit_by_id(chat_id, msg_id, slot_frame(a, b, c))
        time.sleep(0.32)

    # 2) elmaslar birer birer oturur
    edit_by_id(chat_id, msg_id, slot_frame("💎", random.choice(["🎁", "🎰"]), random.choice(["🎁", "🎰"])))
    time.sleep(0.35)
    edit_by_id(chat_id, msg_id, slot_frame("💎", "💎", random.choice(["🎁", "🎰"])))
    time.sleep(0.35)
    edit_by_id(chat_id, msg_id, slot_win_frame())
    time.sleep(0.5)


@bot.message_handler(commands=["start"])
def cmd_start(message):
    chat_id = message.chat.id
    if chat_id not in AUTHORIZED:
        gate_prompt(chat_id)
        return
    bot.send_message(
        chat_id,
        "🎮 <b>STEAM HESAP BULUCU</b>\n\nNe yapmak istersin?",
        parse_mode="HTML",
        reply_markup=main_menu(),
    )


@bot.message_handler(func=lambda m: m.text and not m.text.startswith("/"))
def on_text(message):
    chat_id = message.chat.id
    text = message.text.strip()

    # 1) Şifre kapısı
    if chat_id not in AUTHORIZED:
        if text == GATE_PASSWORD:
            AUTHORIZED.add(chat_id)
            bot.send_message(
                chat_id,
                "✅ <b>Erişim onaylandı.</b>\n\n🎮 <b>STEAM HESAP BULUCU</b>\n\nNe yapmak istersin?",
                parse_mode="HTML",
                reply_markup=main_menu(),
            )
        else:
            bot.reply_to(message, "❌ Yanlış şifre. Tekrar dene.")
        return

    # 2) Arama
    if len(text) < 2:
        bot.reply_to(message, "En az 2 karakter yaz.")
        return
    start_search(chat_id, text, 0)


@bot.callback_query_handler(func=lambda call: True)
def on_callback(call):
    data = call.data
    chat_id = call.message.chat.id
    msg_id = call.message.message_id

    if chat_id not in AUTHORIZED:
        bot.answer_callback_query(call.id, "Önce şifreyi gir.", show_alert=True)
        return

    if data == "noop":
        bot.answer_callback_query(call.id)
        return

    if data == "menu_back":
        safe_edit(call, "🎮 <b>STEAM HESAP BULUCU</b>\n\nNe yapmak istersin?", main_menu())
        bot.answer_callback_query(call.id)
        return

    if data == "menu_search":
        safe_edit(
            call,
            "🔍 <b>OYUN ARA</b>\n\nOyun adını yaz.\n"
            "Örnek: <code>forza</code>, <code>gta v</code>, <code>cyberpunk</code>",
            main_menu(),
        )
        bot.answer_callback_query(call.id)
        return

    if data == "menu_random":
        accounts = load_accounts()
        if not accounts:
            bot.answer_callback_query(call.id, "Veritabanı boş.", show_alert=True)
            return
        bot.answer_callback_query(call.id)
        run_slot(chat_id, msg_id)

        acc = random.choice(accounts)
        games = ", ".join(acc.get("games", [])) or "—"
        if len(games) > 200:
            games = games[:200] + "…"
        text = (
            f"🎲 <b>RASTGELE HESAP</b>\n\n"
            f"<b>🔑 {acc['login']}</b>\n"
            f"🔒 <code>{acc['password']}</code>\n"
            f"🎮 {games}"
        )
        kb = types.InlineKeyboardMarkup(row_width=2)
        kb.add(
            types.InlineKeyboardButton("📋 Login", callback_data=f"alert_l:{acc['login']}"),
            types.InlineKeyboardButton("🔐 Parola", callback_data=f"alert_p:{acc['password']}"),
        )
        kb.add(types.InlineKeyboardButton("🔄 Tekrar Çek", callback_data="menu_random"))
        kb.add(types.InlineKeyboardButton("🏠 Ana Menü", callback_data="menu_back"))
        edit_by_id(chat_id, msg_id, text, kb)
        return

    if data == "menu_popular":
        safe_edit(call, "⭐ <b>POPÜLER OYUNLAR</b>\n\nSayfa 1:", popular_menu(0))
        bot.answer_callback_query(call.id)
        return

    if data.startswith("pop_page:"):
        page = int(data.split(":", 1)[1])
        safe_edit(
            call,
            f"⭐ <b>POPÜLER OYUNLAR</b>\n\nSayfa {page+1}:",
            popular_menu(page),
        )
        bot.answer_callback_query(call.id)
        return

    if data == "menu_help":
        safe_edit(
            call,
            "❓ <b>YARDIM</b>\n\n"
            "• <b>Oyun Ara</b> — oyun adı yaz, hesap bulur\n"
            "• <b>Rastgele</b> — çarkı çevir, hesap atar\n"
            "• <b>Popüler Oyunlar</b> — hazır oyun butonları\n\n"
            "Herhangi bir metin yazarsan da arar.",
            main_menu(),
        )
        bot.answer_callback_query(call.id)
        return

    if data.startswith("pop:"):
        query = data.split(":", 1)[1]
        bot.answer_callback_query(call.id)
        start_search(chat_id, query, 0, edit_call=call)
        return

    if data.startswith("pg:"):
        page = int(data.split(":", 1)[1])
        text, kb = build_results_view(chat_id, page)
        if text:
            safe_edit(call, text, kb)
        bot.answer_callback_query(call.id)
        return

    if data.startswith("show_l:") or data.startswith("show_p:"):
        parts = data.split(":")
        kind = parts[0]
        gi = int(parts[1])
        sess = SESSION.get(chat_id)
        if not sess or gi - 1 >= len(sess["results"]):
            bot.answer_callback_query(call.id, "Hesap bulunamadı.", show_alert=True)
            return
        acc = sess["results"][gi - 1]
        if kind == "show_l":
            bot.answer_callback_query(call.id, f"📋 Login: {acc['login']}", show_alert=True)
        else:
            bot.answer_callback_query(call.id, f"🔐 Parola: {acc['password']}", show_alert=True)
        return

    if data.startswith("alert_l:"):
        bot.answer_callback_query(call.id, f"📋 Login: {data.split(':', 1)[1]}", show_alert=True)
        return

    if data.startswith("alert_p:"):
        bot.answer_callback_query(call.id, f"🔐 Parola: {data.split(':', 1)[1]}", show_alert=True)
        return


if __name__ == "__main__":
    print("Bot başlıyor...")
    bot.infinity_polling(timeout=30)
