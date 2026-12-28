# steam_finder_bot.py
# Python 3.10+
# Bağımlılık: pip install pyTelegramBotAPI

import os
import random
import time
import telebot
from telebot import types

BOT_TOKEN = "8602623099:AAHahnHZoWczFLLEimImB1PixXpO76X4-3U"
CSV_FILE = "accounts_full.csv"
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

SESSION = {}
AUTHORIZED = set()

URL_MARKERS = ("http://", "https://", "funpay.com", "playerok.com",
               "t.me/", "70games.net", "pokopow.com", "steamkk.com",
               "www.", ".store", ".net")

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


def normalize_csv(text):
    """
    Başlık varsa ondan sütun isimlerini al:
      game_id, game, account_no, username, password, extra
    Başlık yoksa eski ID,Oyun,Sira,Login,Şifre düzenine düş.
    """
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return []

    header = [h.strip().lower() for h in lines[0].split(",")]
    has_header = ("username" in header or "password" in header or "game" in header)

    if has_header:
        idx = {
            "game": header.index("game") if "game" in header else None,
            "user": header.index("username") if "username" in header else None,
            "pass": header.index("password") if "password" in header else None,
            "extra": header.index("extra") if "extra" in header else None,
        }
        data_lines = lines[1:]
    else:
        idx = None
        data_lines = lines

    out = []
    for line in data_lines:
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 3:
            continue

        if idx and idx["user"] is not None and idx["pass"] is not None and idx["game"] is not None:
            # Başlık düzeninden oku
            if len(parts) <= max(idx["user"], idx["pass"], idx["game"]):
                continue
            game = parts[idx["game"]].strip().strip('"')
            login = parts[idx["user"]]
            password = parts[idx["pass"]]
        else:
            # Eski format: ID,Oyun,Sira,Login,Şifre
            if len(parts) < 5:
                continue
            login = parts[-2]
            password = parts[-1]
            game = ",".join(parts[1:-2]).strip().strip('"')

        if not login or not password or not game:
            continue
        if is_url_like(password):
            continue
        if "username" in login.lower() and "password" in password.lower():
            continue

        out.append({
            "login": login,
            "password": password,
            "games": [game],
        })

    return out


_ACCOUNTS_CACHE = None


def load_accounts():
    global _ACCOUNTS_CACHE
    if _ACCOUNTS_CACHE is not None:
        return _ACCOUNTS_CACHE

    candidates = [
        CSV_FILE,
        os.path.join("/app", CSV_FILE),
        os.path.join(os.path.dirname(os.path.abspath(__file__)), CSV_FILE),
    ]

    found = None
    for path in candidates:
        if os.path.exists(path):
            found = path
            break

    if not found:
        print("DEBUG: dosya bulunamadi. cwd:", os.getcwd())
        _ACCOUNTS_CACHE = []
        return []

    try:
        with open(found, "r", encoding="utf-8", errors="ignore") as f:
            text = f.read()
        parsed = normalize_csv(text)
        print("DEBUG: dosya:", found, "| hesap sayisi:", len(parsed))
        _ACCOUNTS_CACHE = parsed
    except Exception as e:
        print("DEBUG: okuma hatasi:", repr(e))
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


def gate_prompt(chat_id):
    bot.send_message(
        chat_id,
        "🔒 <b>ERİŞİM KİLİTLİ</b>\n\nBu botu kullanmak için şifre gerekli.\nŞifreyi yaz:",
        parse_mode="HTML",
    )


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
        f"🔍 <b>{query.upper()}</b> aranıyor...\n\n[■■■□□□□□□□] %35",
        f"🔍 <b>{query.upper()}</b> aranıyor...\n\n[■■■■■■■□□□] %75",
        f"🔍 <b>{query.upper()}</b> aranıyor...\n\n[■■■■■■■■■□] %95",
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


def single_account_text(acc):
    games = ", ".join(acc.get("games", [])) or "—"
    if len(games) > 250:
        games = games[:250] + "…"
    return (
        f"<b>🔑 {acc['login']}</b>\n"
        f"🔒 <code>{acc['password']}</code>\n"
        f"🎮 {games}"
    )


def single_account_keyboard(query=None):
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("📋 Login", callback_data="copy_login"),
        types.InlineKeyboardButton("🔐 Parola", callback_data="copy_pass"),
    )
    if query:
        kb.add(types.InlineKeyboardButton("🔄 Başka Çek", callback_data=f"pick:{query}"))
        kb.add(types.InlineKeyboardButton("🏠 Ana Menü", callback_data="menu_back"))
    else:
        kb.add(types.InlineKeyboardButton("🔄 Tekrar Çek", callback_data="menu_random"))
        kb.add(types.InlineKeyboardButton("🏠 Ana Menü", callback_data="menu_back"))
    return kb


def show_random_for_query(chat_id, query, msg_id=None, call=None):
    accounts = load_accounts()
    if not accounts:
        msg = "Veritabanı boş. accounts_full.csv yok."
        if call:
            safe_edit(call, msg, main_menu())
        else:
            bot.send_message(chat_id, msg)
        return

    results = find(accounts, query)
    if not results:
        msg = f"❌ '{query}' için hesap yok."
        if call:
            safe_edit(call, msg, main_menu())
        else:
            bot.send_message(chat_id, msg, reply_markup=main_menu())
        return

    acc = random.choice(results)
    SESSION[chat_id] = {"acc": acc}
    text = (
        f"🔎 <b>{query.upper()}</b> — 1 hesap gösteriliyor\n\n"
        + single_account_text(acc)
    )
    kb = single_account_keyboard(query=query)
    if call:
        safe_edit(call, text, kb)
    elif msg_id:
        edit_by_id(chat_id, msg_id, text, kb)
    else:
        bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=kb)


def start_search(chat_id, query):
    accounts = load_accounts()
    if not accounts:
        bot.send_message(chat_id, "Veritabanı boş. accounts_full.csv yok.")
        return

    results = find(accounts, query)
    if not results:
        bot.send_message(chat_id, f"❌ '{query}' için sonuç yok.", reply_markup=main_menu())
        return

    frames = loading_frames(query)
    m = bot.send_message(chat_id, frames[0], parse_mode="HTML")
    time.sleep(0.75)
    edit_by_id(chat_id, m.message_id, frames[1])
    time.sleep(0.75)
    edit_by_id(chat_id, m.message_id, frames[2])
    time.sleep(0.75)

    acc = random.choice(results)
    SESSION[chat_id] = {"acc": acc}
    text = (
        f"🔎 <b>{query.upper()}</b> — 1 hesap gösteriliyor\n\n"
        + single_account_text(acc)
    )
    edit_by_id(chat_id, m.message_id, text, single_account_keyboard(query=query))


def run_slot(chat_id, msg_id):
    a, b, c = random.choice(SLOT_RANDOM_PAIRS)
    edit_by_id(chat_id, msg_id, slot_frame(a, b, c))
    time.sleep(0.35)

    a, b, c = random.choice(SLOT_RANDOM_PAIRS)
    edit_by_id(chat_id, msg_id, slot_frame(a, b, c))
    time.sleep(0.35)

    edit_by_id(chat_id, msg_id, slot_frame("💎", "💎", random.choice(["🎁", "🎰"])))
    time.sleep(0.15)

    edit_by_id(chat_id, msg_id, slot_win_frame())
    time.sleep(0.15)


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

    if len(text) < 2:
        bot.reply_to(message, "En az 2 karakter yaz.")
        return
    start_search(chat_id, text)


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
            "Örnek: <code>forza</code>, <code>gta v</code>, <code>ARK</code>",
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
        SESSION[chat_id] = {"acc": acc}
        text = (
            "🎲 <b>RASTGELE HESAP</b>\n\n"
            + single_account_text(acc)
        )
        edit_by_id(chat_id, msg_id, text, single_account_keyboard())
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
            "• <b>Oyun Ara</b> — oyun adı yaz, 1 hesap verir\n"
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
        show_random_for_query(chat_id, query, call=call)
        return

    if data.startswith("pick:"):
        query = data.split(":", 1)[1]
        bot.answer_callback_query(call.id)
        show_random_for_query(chat_id, query, call=call)
        return

    if data == "copy_login" or data == "copy_pass":
        sess = SESSION.get(chat_id)
        if not sess or "acc" not in sess:
            bot.answer_callback_query(call.id, "Hesap bulunamadı.", show_alert=True)
            return
        acc = sess["acc"]
        if data == "copy_login":
            bot.answer_callback_query(call.id, f"📋 Login: {acc['login']}", show_alert=True)
        else:
            bot.answer_callback_query(call.id, f"🔐 Parola: {acc['password']}", show_alert=True)
        return


if __name__ == "__main__":
    print("Bot başlıyor...")
    bot.infinity_polling(timeout=30)
