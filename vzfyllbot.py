import html
import json
import os
import random
import time
from pathlib import Path
from telegram import (
    BotCommand,
    BotCommandScopeChat,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Update,
)
from telegram.ext import (
    ApplicationBuilder,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

# ==========================================
# EDITABLE SETTINGS
# ==========================================
DEFAULT_BOT_TOKEN = "9001075230:AAGnu_i8FFOC3eIfr0p5xVvWzEl5v3mdzCE"
BOT_TOKEN = os.getenv("BOT_TOKEN", DEFAULT_BOT_TOKEN)
BOT_USERNAME = "Vzfyllbot"
MY_USERNAME = "Vzfyll"
CHANNEL_USERNAME = "Horizon_PY"
OWNER_CHAT_ID = 5579044515

BASE_DIR = Path(__file__).resolve().parent
OWNER_ID_FILE = BASE_DIR / "owner_chat_id.txt"
USER_STATE_FILE = BASE_DIR / "user_state.json"

RESET_AFTER_SECONDS = 0
ALERT_COOLDOWN_SECONDS = 15
DEFAULT_OWNER_BENCHMARK = 2

# Telebirr PC Fund & Services
TELEBIRR_NAME = "Ammar"
TELEBIRR_NUMBER = "0985752053"
FUND_RAISED_ETB = 600
FUND_GOAL_ETB = 12000
BUILDER_BASIC_ETB = 500

# Self-contained About fields
ABOUT_NAME = "Amar Eliyas"
ABOUT_AGE = "20 🥸"
ABOUT_HIGHT = "5'4 🧌"
ABOUT_JOB = "🤐"
ABOUT_RELIGION = "Muslim ☪️"
ABOUT_SOCIAL = "introvert"
ABOUT_SHOW = "The Mentalist - 9.5*10 ☆"
ABOUT_GOAT = "Cristiano Ronaldo 🐐"
ABOUT_CLUB = "Man United 🟥"

DEFAULT_ABOUT_LINES = [
    f"☆ Name: {ABOUT_NAME}",
    f"☆ Religion: {ABOUT_RELIGION}",
    f"☆ Age: {ABOUT_AGE}",
    f"☆ Height: {ABOUT_HIGHT}",
    f"◆ Social status: {ABOUT_SOCIAL}",
    f"☆ Job: {ABOUT_JOB}",
    f"☆ Club: {ABOUT_CLUB}",
    f"☆ GOAT: {ABOUT_GOAT}",
    f"☆ Fav Show: {ABOUT_SHOW}",
]

# Direct V3/V7 style opener (no Stars bill, no name intro)
FIRST_MESSAGE_TEXT = (
    "Hello {user}, what are you doing here? Are you sneaking into people's profiles?\n\n"
    "Don't you have work to do — ስራ ፈት! How can {me} help you?\n\n"
    "Sallu 'ala al-Nabi (صلّوا على النبي)"
)

REPEAT_MESSAGES = [
    "Hey {user}, so how can {me} help you?",
    "Still here, {user}? {me} isn't paying rent for your curiosity.",
    "Okay {user}, you officially unlocked the stubborn-visitor badge. Go do something.",
    "Last warning, {user}: pick something from the menu or log off.",
]
# ==========================================

RPS_CHOICES = {
    "rock": ("🪨 Rock", "scissors"),
    "paper": ("📄 Paper", "rock"),
    "scissors": ("✂️ Scissors", "paper"),
}

LOGIC_QUESTIONS = [
    {
        "q": "In Python, what does <code>bool([])</code> return?",
        "options": ["True", "False", "None"],
        "answer": "False",
    },
    {
        "q": "In chess, how does a knight move in one turn?",
        "options": ["L-shape", "Diagonal", "Any 2"],
        "answer": "L-shape",
    },
    {
        "q": "What is <code>3 * 4 + 2</code>?",
        "options": ["18", "14", "12"],
        "answer": "14",
    },
    {
        "q": "In Python, which keyword catches exceptions?",
        "options": ["catch", "rescue", "except"],
        "answer": "except",
    },
]

EXCUSE_ROASTS = [
    "Worst alibi in history. Even your browser history looks embarrassed.",
    "Suspiciously specific, zero evidence.",
    "Bold claim. Still looks like procrastination from here.",
    "Almost believable—until the part where you're still here.",
]


def clean_username(username: str) -> str:
    return username.strip().lstrip("@")


def make_user_entry(now: float, visits: int = 1) -> dict:
    return {
        "last_seen": now,
        "visits": visits,
        "repeat_count": 0,
        "last_alert": 0.0,
        "streak": 0,
        "best_streak": 0,
        "challenge_pending": False,
        "mode": None,
        "quiz_index": None,
        "last_excuse": "",
        "last_score": 0,
    }


def get_owner_chat_id(update: Update) -> int | None:
    user = update.effective_user
    if OWNER_CHAT_ID:
        return OWNER_CHAT_ID
    if OWNER_ID_FILE.exists():
        try:
            return int(OWNER_ID_FILE.read_text(encoding="utf-8").strip())
        except Exception:
            pass
    if (
        user
        and user.username
        and clean_username(user.username).lower() == clean_username(MY_USERNAME).lower()
        and update.effective_chat
    ):
        OWNER_ID_FILE.write_text(str(update.effective_chat.id), encoding="utf-8")
        return update.effective_chat.id
    return None


def is_owner(update: Update) -> bool:
    owner_id = get_owner_chat_id(update)
    return bool(owner_id and update.effective_user and update.effective_user.id == owner_id)


def load_full_data() -> dict:
    fallback = {
        "owner_benchmark": DEFAULT_OWNER_BENCHMARK,
        "about_lines": list(DEFAULT_ABOUT_LINES),
        "users": {},
    }
    if not USER_STATE_FILE.exists():
        return fallback
    try:
        raw = json.loads(USER_STATE_FILE.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return fallback

        users_raw = raw.get("users", raw) if "users" in raw else raw
        users: dict[str, dict] = {}
        for k, v in users_raw.items():
            if k in ("owner_benchmark", "about_lines"):
                continue
            if isinstance(v, (int, float)):
                users[str(k)] = make_user_entry(float(v), visits=1)
            elif isinstance(v, dict):
                base = make_user_entry(
                    float(v.get("last_seen", 0.0)),
                    visits=int(v.get("visits", 1)),
                )
                base.update(
                    {
                        "repeat_count": int(v.get("repeat_count", 0)),
                        "last_alert": float(v.get("last_alert", 0.0)),
                        "streak": int(v.get("streak", 0)),
                        "best_streak": int(v.get("best_streak", 0)),
                        "challenge_pending": bool(v.get("challenge_pending", False)),
                        "mode": v.get("mode"),
                        "quiz_index": v.get("quiz_index"),
                        "last_excuse": str(v.get("last_excuse", "")),
                        "last_score": int(v.get("last_score", 0)),
                    }
                )
                users[str(k)] = base

        benchmark = int(raw.get("owner_benchmark", DEFAULT_OWNER_BENCHMARK))
        about_lines = raw.get("about_lines")
        if not isinstance(about_lines, list):
            about_lines = list(DEFAULT_ABOUT_LINES)
        else:
            about_lines = [str(line) for line in about_lines]

        return {
            "owner_benchmark": benchmark,
            "about_lines": about_lines,
            "users": users,
        }
    except Exception:
        return fallback


def save_full_data(data: dict) -> None:
    USER_STATE_FILE.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )


def format_user_obj(user) -> str:
    if user and user.username:
        safe = html.escape(clean_username(user.username))
        return f'<a href="https://t.me/{safe}">@{safe}</a>'
    if user:
        return html.escape(user.full_name or user.first_name or "friend")
    return "friend"


def build_message(user, template: str, extra_note: str = "") -> str:
    visitor = format_user_obj(user)
    me_clean = clean_username(MY_USERNAME)
    me_text = (
        f'<a href="https://t.me/{html.escape(me_clean)}">@{html.escape(me_clean)}</a>'
        if me_clean
        else "me"
    )
    text = template.format(user=visitor, me=me_text)
    if extra_note:
        text = f"{text}\n\n<i>{html.escape(extra_note)}</i>"
    return text


def make_progress_bar(raised: int, goal: int, width: int = 12) -> tuple[str, int]:
    pct = max(0, min(100, int((raised / goal) * 100))) if goal else 0
    filled = int((pct / 100) * width)
    return "█" * filled + "░" * (width - filled), pct


def build_about_text(about_lines: list[str]) -> str:
    rows = []
    for line in about_lines:
        clean = line.strip()
        if not clean:
            continue
        if ":" in clean:
            label, value = clean.split(":", 1)
            rows.append(f"│ <b>{html.escape(label.strip())}:</b> {html.escape(value.strip())}")
        else:
            rows.append(f"│ {html.escape(clean)}")
    if not rows:
        rows = ["│ Nothing listed yet."]
    return "\n".join(
        [
            "╭──────── <b>About vzfyll</b> ────────╮",
            *rows,
            "╰────────────────────────────╯",
        ]
    )


def build_fund_text() -> str:
    bar, pct = make_progress_bar(FUND_RAISED_ETB, FUND_GOAL_ETB)
    return (
        "╭──── <b>TELEBIRR PC FUND</b> ────╮\n"
        f"│ <code>[{bar}]</code> <b>{pct}%</b>\n"
        f"│ <b>Raised:</b> {FUND_RAISED_ETB:,} / {FUND_GOAL_ETB:,} ETB\n"
        f"│ <b>Name:</b> {html.escape(TELEBIRR_NAME)}\n"
        f"│ <b>Number:</b> <code>{html.escape(TELEBIRR_NUMBER)}</code>\n"
        "╰─────────────────────────╯"
    )


def build_builder_text() -> str:
    me_clean = clean_username(MY_USERNAME)
    return (
        "╭──── <b>BUILD YOUR OWN BOT</b> ────╮\n"
        f"│ <b>Basic Bot Tier:</b> {BUILDER_BASIC_ETB:,} ETB\n"
        "│ Custom menus, alerts, and\n"
        "│ interactive logic built to order.\n"
        f"│ DM @{html.escape(me_clean)} to start.\n"
        "╰───────────────────────────╯"
    )


def build_main_keyboard() -> InlineKeyboardMarkup:
    ch_clean = clean_username(CHANNEL_USERNAME)
    rows = [
        [
            InlineKeyboardButton("About 👤", callback_data="menu:about"),
            InlineKeyboardButton("Anon Message 🕵️", callback_data="menu:anon"),
        ],
        [
            InlineKeyboardButton("PC Fund 💳", callback_data="menu:fund"),
            InlineKeyboardButton("Build a Bot 🤖", callback_data="menu:builder"),
        ],
        [
            InlineKeyboardButton("Arcade 🕹️", callback_data="arcade:menu"),
            InlineKeyboardButton("Challenge ⚔️", callback_data="duel:request"),
        ],
    ]
    if ch_clean:
        rows.append([InlineKeyboardButton(f"{ch_clean} 📡", url=f"https://t.me/{ch_clean}")])
    return InlineKeyboardMarkup(rows)


def build_back_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ Main Menu", callback_data="menu:home")]])


def build_arcade_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🎯 Ghost Duel", callback_data="game:rps_menu"),
                InlineKeyboardButton("⚖️ Excuse Judge", callback_data="game:excuse"),
            ],
            [
                InlineKeyboardButton("🧠 Logic Sprint", callback_data="game:quiz"),
                InlineKeyboardButton("🎲 High-Low", callback_data="game:hl_menu"),
            ],
            [
                InlineKeyboardButton("🎰 Roast Roulette", callback_data="game:roulette"),
                InlineKeyboardButton("⬅️ Main Menu", callback_data="menu:home"),
            ],
        ]
    )


def build_rps_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("🪨 Rock", callback_data="rps:rock"),
                InlineKeyboardButton("📄 Paper", callback_data="rps:paper"),
                InlineKeyboardButton("✂️ Scissors", callback_data="rps:scissors"),
            ],
            [InlineKeyboardButton("⬅️ Arcade", callback_data="arcade:menu")],
        ]
    )


def build_hl_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("Low (1–4)", callback_data="hl:low"),
                InlineKeyboardButton("Mid (5–7)", callback_data="hl:mid"),
                InlineKeyboardButton("High (8–10)", callback_data="hl:high"),
            ],
            [InlineKeyboardButton("⬅️ Arcade", callback_data="arcade:menu")],
        ]
    )


def build_quiz_keyboard(q_idx: int) -> InlineKeyboardMarkup:
    q = LOGIC_QUESTIONS[q_idx]
    buttons = [
        InlineKeyboardButton(opt, callback_data=f"quiz:{q_idx}:{i}")
        for i, opt in enumerate(q["options"])
    ]
    return InlineKeyboardMarkup(
        [
            buttons,
            [InlineKeyboardButton("⬅️ Arcade", callback_data="arcade:menu")],
        ]
    )


def detect_media_note(update: Update) -> str:
    msg = update.message
    if not msg:
        return ""
    if msg.sticker:
        return "Stickers don't explain why you're still here."
    if msg.photo:
        return "Nice photo. Still doesn't answer the question."
    if msg.voice or msg.audio:
        return "Voice note ignored — use the menu."
    return ""


def update_streak(entry: dict, won: bool) -> None:
    if won:
        entry["streak"] = int(entry.get("streak", 0)) + 1
        if entry["streak"] > int(entry.get("best_streak", 0)):
            entry["best_streak"] = entry["streak"]
    else:
        entry["streak"] = 0


async def notify_owner(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE,
    label: str,
    entry: dict,
    now: float,
    bypass_cooldown: bool = False,
    extra_lines: str = "",
) -> None:
    owner_id = get_owner_chat_id(update)
    user = update.effective_user
    if not owner_id or not user or user.id == owner_id:
        return

    last_alert = float(entry.get("last_alert", 0.0))
    if not bypass_cooldown and (now - last_alert) < ALERT_COOLDOWN_SECONDS:
        return

    entry["last_alert"] = now
    visitor = format_user_obj(user)
    full_name = html.escape(user.full_name or user.first_name or "Unknown")
    visits = int(entry.get("visits", 1))

    alert = (
        f"🔔 <b>Bot Alert ({html.escape(label)})</b>\n"
        f"User: {visitor} ({full_name})\n"
        f"ID: <code>{user.id}</code> | Visits: <b>{visits}</b>"
    )
    if extra_lines:
        alert = f"{alert}\n{extra_lines}"

    try:
        await context.bot.send_message(
            chat_id=owner_id,
            text=alert,
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
    except Exception:
        pass


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user or not update.effective_chat:
        return

    get_owner_chat_id(update)
    now = time.time()
    user_key = str(update.effective_user.id)
    data = load_full_data()
    users = data["users"]
    entry = users.get(user_key)
    last_seen = entry.get("last_seen") if entry else None

    if entry is None:
        is_first = True
        entry = make_user_entry(now, visits=1)
    elif RESET_AFTER_SECONDS > 0 and last_seen and (now - last_seen) >= RESET_AFTER_SECONDS:
        is_first = True
        entry["last_seen"] = now
        entry["visits"] = int(entry.get("visits", 0)) + 1
        entry["mode"] = None
    else:
        is_first = False
        entry["last_seen"] = now
        entry["visits"] = int(entry.get("visits", 0)) + 1
        entry["repeat_count"] = int(entry.get("repeat_count", 0)) + 1
        entry["mode"] = None

    users[user_key] = entry
    await notify_owner(update, context, "First /start" if is_first else "Repeat /start", entry, now)
    save_full_data(data)

    template = (
        FIRST_MESSAGE_TEXT
        if is_first
        else REPEAT_MESSAGES[(int(entry["repeat_count"]) - 1) % len(REPEAT_MESSAGES)]
    )
    text = build_message(update.effective_user, template)
    await update.message.reply_text(
        text,
        parse_mode="HTML",
        reply_markup=build_main_keyboard(),
        disable_web_page_preview=True,
    )


async def cancel_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return
    data = load_full_data()
    entry = data["users"].get(str(update.effective_user.id))
    if entry and entry.get("mode"):
        entry["mode"] = None
        save_full_data(data)
        await update.message.reply_text("Cancelled.", reply_markup=build_main_keyboard())
    else:
        await update.message.reply_text("Nothing active to cancel.")


# ==========================================
# LIVE ABOUT EDITOR COMMANDS (OWNER ONLY)
# ==========================================
async def aboutlist_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_owner(update):
        return
    data = load_full_data()
    lines = data["about_lines"]
    if not lines:
        await update.message.reply_text("About list is empty. Use /addabout <text>.")
        return
    numbered = "\n".join(f"<b>{i}.</b> {html.escape(line)}" for i, line in enumerate(lines, start=1))
    await update.message.reply_text(
        f"📋 <b>About Lines</b>\n\n{numbered}",
        parse_mode="HTML",
    )


async def addabout_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_owner(update):
        return
    new_line = " ".join(context.args).strip()
    if not new_line:
        await update.message.reply_text("Usage: /addabout ☆ Key: Value")
        return
    data = load_full_data()
    data["about_lines"].append(new_line)
    save_full_data(data)
    await update.message.reply_text(f"Added #{len(data['about_lines'])}: {new_line}")


async def editabout_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_owner(update):
        return
    if len(context.args) < 2 or not context.args[0].isdigit():
        await update.message.reply_text("Usage: /editabout <line_number> <new_text>")
        return
    idx = int(context.args[0]) - 1
    new_text = " ".join(context.args[1:]).strip()
    data = load_full_data()
    lines = data["about_lines"]
    if idx < 0 or idx >= len(lines):
        await update.message.reply_text(f"Line must be between 1 and {len(lines)}.")
        return
    old = lines[idx]
    lines[idx] = new_text
    save_full_data(data)
    await update.message.reply_text(f"Updated #{idx + 1}:\nFrom: {old}\nTo: {new_text}")


async def delabout_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_owner(update):
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Usage: /delabout <line_number>")
        return
    idx = int(context.args[0]) - 1
    data = load_full_data()
    lines = data["about_lines"]
    if idx < 0 or idx >= len(lines):
        await update.message.reply_text(f"Line must be between 1 and {len(lines)}.")
        return
    removed = lines.pop(idx)
    save_full_data(data)
    await update.message.reply_text(f"Deleted #{idx + 1}: {removed}")


async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    query = update.callback_query
    user = update.effective_user
    if not query or not user:
        return

    await query.answer()
    action = query.data or ""
    now = time.time()
    user_key = str(user.id)

    data = load_full_data()
    users = data["users"]
    benchmark = int(data.get("owner_benchmark", DEFAULT_OWNER_BENCHMARK))
    entry = users.setdefault(user_key, make_user_entry(now, visits=1))
    entry["last_seen"] = now

    me_clean = clean_username(MY_USERNAME)
    me_link = f'<a href="https://t.me/{html.escape(me_clean)}">@{html.escape(me_clean)}</a>'

    if action == "menu:home":
        entry["mode"] = None
        save_full_data(data)
        await query.edit_message_text(
            text=build_message(user, FIRST_MESSAGE_TEXT),
            parse_mode="HTML",
            reply_markup=build_main_keyboard(),
            disable_web_page_preview=True,
        )
        return

    if action == "menu:about":
        save_full_data(data)
        await query.edit_message_text(
            text=build_about_text(data["about_lines"]),
            parse_mode="HTML",
            reply_markup=build_back_keyboard(),
        )
        return

    if action == "menu:fund":
        save_full_data(data)
        await query.edit_message_text(
            text=build_fund_text(),
            parse_mode="HTML",
            reply_markup=build_back_keyboard(),
        )
        return

    if action == "menu:builder":
        save_full_data(data)
        await query.edit_message_text(
            text=build_builder_text(),
            parse_mode="HTML",
            reply_markup=build_back_keyboard(),
        )
        return

    if action == "menu:anon":
        entry["mode"] = "awaiting_anon"
        save_full_data(data)
        await query.edit_message_text(
            text=(
                "🕵️ <b>Anonymous Message</b>\n\n"
                "Send your next message and it will be forwarded anonymously. "
                "Use /cancel to back out."
            ),
            parse_mode="HTML",
            reply_markup=build_back_keyboard(),
        )
        return

    if action == "arcade:menu":
        entry["mode"] = None
        save_full_data(data)
        await query.edit_message_text(
            text=(
                f"🕹️ <b>@{clean_username(BOT_USERNAME)} Arcade</b>\n"
                f"Streak: <b>{entry['streak']}</b> | Best: <b>{entry['best_streak']}</b> | "
                f"Beat {me_link} at <b>{benchmark + 1}</b> in a row.\n\n"
                "Pick a mode:"
            ),
            parse_mode="HTML",
            reply_markup=build_arcade_keyboard(),
            disable_web_page_preview=True,
        )
        return

    if action == "game:rps_menu":
        save_full_data(data)
        await query.edit_message_text(
            text=(
                f"🎯 <b>Ghost Duel vs {me_link}</b>\n\n"
                f"Target streak: <b>{benchmark + 1}</b> | Current: <b>{entry['streak']}</b> | Best: <b>{entry['best_streak']}</b>"
            ),
            parse_mode="HTML",
            reply_markup=build_rps_keyboard(),
            disable_web_page_preview=True,
        )
        return

    if action.startswith("rps:"):
        player_pick = action.split(":", 1)[1]
        if player_pick not in RPS_CHOICES:
            return
        bot_pick = random.choice(list(RPS_CHOICES.keys()))
        player_label, beats = RPS_CHOICES[player_pick]
        bot_label, _ = RPS_CHOICES[bot_pick]

        if player_pick == bot_pick:
            outcome = "🤝 <b>Draw!</b> Streak stays alive."
        elif beats == bot_pick:
            update_streak(entry, True)
            if entry["streak"] > benchmark:
                outcome = f"🏆 <b>You beat {me_link}'s record!</b>"
            else:
                outcome = "🔥 <b>Point!</b> Keep going."
        else:
            update_streak(entry, False)
            outcome = f"💀 <b>{me_link} smoked you.</b> Streak reset to 0."

        save_full_data(data)
        await query.edit_message_text(
            text=(
                f"🎯 <b>Ghost Duel vs {me_link}</b>\n\n"
                f"You: {player_label} vs {me_link}: {bot_label}\n"
                f"{outcome}\n\n"
                f"Streak: <b>{entry['streak']}</b> | Best: <b>{entry['best_streak']}</b> (Goal: <b>{benchmark + 1}</b>)"
            ),
            parse_mode="HTML",
            reply_markup=build_rps_keyboard(),
            disable_web_page_preview=True,
        )
        return

    if action == "game:excuse":
        entry["mode"] = "awaiting_excuse"
        save_full_data(data)
        await query.edit_message_text(
            text=(
                f"⚖️ <b>Excuse Judge</b>\n\n"
                f"Send one message explaining why you're checking {me_link}'s profile."
            ),
            parse_mode="HTML",
            reply_markup=InlineKeyboardMarkup(
                [[InlineKeyboardButton("⬅️ Arcade", callback_data="arcade:menu")]]
            ),
            disable_web_page_preview=True,
        )
        return

    if action == "game:quiz":
        q_idx = random.randrange(len(LOGIC_QUESTIONS))
        entry["quiz_index"] = q_idx
        save_full_data(data)
        q = LOGIC_QUESTIONS[q_idx]
        await query.edit_message_text(
            text=f"🧠 <b>Logic Sprint</b>\n\n{q['q']}",
            parse_mode="HTML",
            reply_markup=build_quiz_keyboard(q_idx),
        )
        return

    if action.startswith("quiz:"):
        _, q_str, opt_str = action.split(":")
        q = LOGIC_QUESTIONS[int(q_str) % len(LOGIC_QUESTIONS)]
        correct = q["options"][int(opt_str)] == q["answer"]
        update_streak(entry, correct)
        save_full_data(data)
        verdict = (
            f"✅ <b>Correct!</b> Streak: <b>{entry['streak']}</b>"
            if correct
            else f"❌ <b>Wrong.</b> Answer was <b>{html.escape(q['answer'])}</b>. Streak reset to 0."
        )
        await query.edit_message_text(
            text=f"🧠 <b>Logic Sprint</b>\n\n{verdict}",
            parse_mode="HTML",
            reply_markup=build_arcade_keyboard(),
        )
        return

    if action == "game:hl_menu":
        save_full_data(data)
        await query.edit_message_text(
            text="🎲 <b>High-Low Bailout</b>\n\nA secret number from <b>1 to 10</b> is rolled. Pick your bracket:",
            parse_mode="HTML",
            reply_markup=build_hl_keyboard(),
        )
        return

    if action.startswith("hl:"):
        bracket = action.split(":", 1)[1]
        roll = random.randint(1, 10)
        hit = (
            (bracket == "low" and 1 <= roll <= 4)
            or (bracket == "mid" and 5 <= roll <= 7)
            or (bracket == "high" and 8 <= roll <= 10)
        )
        update_streak(entry, hit)
        save_full_data(data)
        outcome = (
            f"🎯 Rolled <b>{roll}</b> — survived! Streak: <b>{entry['streak']}</b>"
            if hit
            else f"💀 Rolled <b>{roll}</b> — missed. Streak reset to 0."
        )
        await query.edit_message_text(
            text=f"🎲 <b>High-Low Bailout</b>\n\n{outcome}",
            parse_mode="HTML",
            reply_markup=build_arcade_keyboard(),
        )
        return

    if action == "game:roulette":
        roll = random.randint(1, 6)
        if roll == 6:
            update_streak(entry, True)
            msg = f"🍀 <b>Rolled 6!</b> Clean pass. Streak: <b>{entry['streak']}</b>"
        else:
            update_streak(entry, False)
            msg = f"🔥 <b>Rolled {roll}.</b> {random.choice(EXCUSE_ROASTS)}"
        save_full_data(data)
        await query.edit_message_text(
            text=f"🎰 <b>Roast Roulette</b>\n\n{msg}",
            parse_mode="HTML",
            reply_markup=build_arcade_keyboard(),
        )
        return

    if action == "duel:request":
        if entry.get("challenge_pending"):
            await query.edit_message_text(
                text=f"⏳ You already sent a challenge to {me_link}. Wait for a reply.",
                parse_mode="HTML",
                reply_markup=build_main_keyboard(),
                disable_web_page_preview=True,
            )
            return

        entry["challenge_pending"] = True
        await notify_owner(
            update,
            context,
            "Duel Challenge ⚔️",
            entry,
            now,
            bypass_cooldown=True,
            extra_lines=(
                f"Best ghost streak: <b>{entry.get('best_streak', 0)}</b>\n"
                f"Reply with: <code>/accept {user.id}</code> or <code>/decline {user.id}</code>"
            ),
        )
        save_full_data(data)
        await query.edit_message_text(
            text=f"⚔️ <b>Challenge Sent to {me_link}!</b>\n\nIf accepted, you'll get a message here.",
            parse_mode="HTML",
            reply_markup=build_main_keyboard(),
            disable_web_page_preview=True,
        )


async def on_any_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user or not update.effective_chat:
        return

    get_owner_chat_id(update)
    now = time.time()
    user_key = str(update.effective_user.id)
    data = load_full_data()
    users = data["users"]
    entry = users.get(user_key, make_user_entry(now, visits=0))
    entry["last_seen"] = now
    entry["visits"] = int(entry.get("visits", 0)) + 1

    mode = entry.get("mode")

    if mode == "awaiting_anon":
        entry["mode"] = None
        users[user_key] = entry
        save_full_data(data)
        owner_id = get_owner_chat_id(update)
        if owner_id:
            if update.message.text:
                await context.bot.send_message(
                    chat_id=owner_id,
                    text=f"🕵️ <b>Anonymous Message</b>\n\n{html.escape(update.message.text)}",
                    parse_mode="HTML",
                )
            else:
                await context.bot.send_message(
                    chat_id=owner_id,
                    text="🕵️ <b>Anonymous Media</b>",
                    parse_mode="HTML",
                )
                await update.message.copy(chat_id=owner_id)
        await update.message.reply_text("Sent anonymously.", reply_markup=build_main_keyboard())
        return

    if mode == "awaiting_excuse" and update.message.text:
        excuse = update.message.text.strip()[:240]
        score = random.randint(1, 47)
        roast = random.choice(EXCUSE_ROASTS)
        entry["mode"] = None
        entry["last_excuse"] = excuse
        entry["last_score"] = score
        users[user_key] = entry

        await notify_owner(
            update,
            context,
            "Excuse Submitted ⚖️",
            entry,
            now,
            bypass_cooldown=True,
            extra_lines=f"Score: <b>{score}%</b> | Excuse: <i>{html.escape(excuse)}</i>",
        )
        save_full_data(data)
        await update.message.reply_text(
            f"⚖️ <b>Believability Score: {score}%</b>\n\n{roast}",
            parse_mode="HTML",
            reply_markup=build_arcade_keyboard(),
        )
        return

    entry["repeat_count"] = int(entry.get("repeat_count", 0)) + 1
    users[user_key] = entry
    await notify_owner(update, context, "Message", entry, now)
    save_full_data(data)

    idx = (int(entry["repeat_count"]) - 1) % len(REPEAT_MESSAGES)
    note = detect_media_note(update)
    await update.message.reply_text(
        build_message(update.effective_user, REPEAT_MESSAGES[idx], extra_note=note),
        parse_mode="HTML",
        reply_markup=build_main_keyboard(),
        disable_web_page_preview=True,
    )


async def stats_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_owner(update):
        return

    data = load_full_data()
    users = data["users"]
    benchmark = int(data.get("owner_benchmark", DEFAULT_OWNER_BENCHMARK))
    total_visits = sum(int(v.get("visits", 0)) for v in users.values())
    top_users = sorted(
        users.items(), key=lambda item: int(item[1].get("visits", 0)), reverse=True
    )[:5]

    lines = [
        f"📊 <b>@{clean_username(BOT_USERNAME)} Stats</b>",
        f"Unique visitors: <b>{len(users)}</b>",
        f"Total interactions: <b>{total_visits}</b>",
        f"Ghost duel benchmark: <b>{benchmark}</b> (beat at {benchmark + 1})",
    ]
    if top_users:
        lines.append("\n<b>Top visitors:</b>")
        for uid, info in top_users:
            lines.append(
                f"• <code>{uid}</code> — {int(info.get('visits', 0))} visits (best streak: {int(info.get('best_streak', 0))})"
            )
    await update.message.reply_text("\n".join(lines), parse_mode="HTML")


async def setscore_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_owner(update):
        return
    if not context.args or not context.args[0].isdigit():
        await update.message.reply_text("Usage: /setscore <number>")
        return
    data = load_full_data()
    data["owner_benchmark"] = int(context.args[0])
    save_full_data(data)
    await update.message.reply_text(f"Owner benchmark updated to {data['owner_benchmark']}.")


async def accept_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_owner(update):
        return
    if not context.args:
        await update.message.reply_text("Usage: /accept <user_id>")
        return

    target = context.args[0].strip()
    data = load_full_data()
    entry = data["users"].get(target)
    if entry:
        entry["challenge_pending"] = False
        save_full_data(data)

    me_clean = clean_username(MY_USERNAME)
    try:
        await context.bot.send_message(
            chat_id=int(target),
            text=(
                f"⚔️ <b>Challenge Accepted!</b>\n\n"
                f'<a href="https://t.me/{html.escape(me_clean)}">@{html.escape(me_clean)}</a> '
                f"accepted your duel — DM @{html.escape(me_clean)} directly to play."
            ),
            parse_mode="HTML",
            disable_web_page_preview=True,
        )
        await update.message.reply_text(f"Sent accept notice to {target}.")
    except Exception as exc:
        await update.message.reply_text(f"Could not message {target}: {exc}")


async def decline_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_owner(update):
        return
    if not context.args:
        await update.message.reply_text("Usage: /decline <user_id>")
        return

    target = context.args[0].strip()
    data = load_full_data()
    entry = data["users"].get(target)
    if entry:
        entry["challenge_pending"] = False
        save_full_data(data)

    me_clean = clean_username(MY_USERNAME)
    try:
        await context.bot.send_message(
            chat_id=int(target),
            text=f"🚫 <b>Challenge Declined</b>\n\n@{html.escape(me_clean)} is busy right now.",
            parse_mode="HTML",
        )
        await update.message.reply_text(f"Sent decline notice to {target}.")
    except Exception as exc:
        await update.message.reply_text(f"Could not message {target}: {exc}")


async def reset_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not is_owner(update):
        return
    if not context.args:
        await update.message.reply_text("Usage: /reset <user_id>")
        return

    target = context.args[0].strip()
    data = load_full_data()
    if target in data["users"]:
        del data["users"][target]
        save_full_data(data)
        await update.message.reply_text(f"Reset state for {target}.")
    else:
        await update.message.reply_text(f"No saved state for {target}.")


async def post_init(application) -> None:
    public_cmds = [
        BotCommand("start", "Open main menu"),
        BotCommand("cancel", "Cancel current action"),
    ]
    owner_cmds = public_cmds + [
        BotCommand("aboutlist", "View About lines"),
        BotCommand("addabout", "Add an About line"),
        BotCommand("editabout", "Edit an About line"),
        BotCommand("delabout", "Delete an About line"),
        BotCommand("stats", "Bot visitor stats"),
        BotCommand("setscore", "Set Ghost Duel benchmark"),
    ]
    await application.bot.set_my_commands(public_cmds)
    if OWNER_CHAT_ID:
        await application.bot.set_my_commands(
            owner_cmds,
            scope=BotCommandScopeChat(chat_id=OWNER_CHAT_ID),
        )


def main() -> None:
    if not BOT_TOKEN or BOT_TOKEN == "YOUR_NEW_BOT_TOKEN":
        raise RuntimeError("Set BOT_TOKEN in your environment before running.")

    app = ApplicationBuilder().token(BOT_TOKEN).post_init(post_init).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("cancel", cancel_cmd))
    app.add_handler(CommandHandler("aboutlist", aboutlist_cmd))
    app.add_handler(CommandHandler("addabout", addabout_cmd))
    app.add_handler(CommandHandler("editabout", editabout_cmd))
    app.add_handler(CommandHandler("delabout", delabout_cmd))
    app.add_handler(CommandHandler("stats", stats_cmd))
    app.add_handler(CommandHandler("setscore", setscore_cmd))
    app.add_handler(CommandHandler("accept", accept_cmd))
    app.add_handler(CommandHandler("decline", decline_cmd))
    app.add_handler(CommandHandler("reset", reset_cmd))
    app.add_handler(CallbackQueryHandler(on_callback))
    app.add_handler(MessageHandler(filters.ALL & ~filters.COMMAND, on_any_message))
    print(f"@{clean_username(BOT_USERNAME)} is live... (v12)")
    app.run_polling(drop_pending_updates=True)


if __name__ == "__main__":
    main()
