"""
Telegram Logo Bot
Turns user text into simple logos using predefined SVG templates.
Only requirement: a Telegram bot token from @BotFather.

Setup:
    pip install python-telegram-bot cairosvg
    export TELEGRAM_BOT_TOKEN="123456:ABC..."     (Windows: set TELEGRAM_BOT_TOKEN=...)
    python bot.py
"""
import io
import os
import logging
from html import escape

import cairosvg
from telegram import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    InputMediaPhoto,
    Update,
)
from telegram.ext import (
    Application,
    CallbackQueryHandler,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

logging.basicConfig(level=logging.INFO)

# ---------- Palettes ----------
PALETTES = [
    {"a": "#2b59c3", "b": "#16213f", "bg": "#ffffff", "emoji": "🟦"},
    {"a": "#e0572f", "b": "#2a1a14", "bg": "#fff4ec", "emoji": "🟧"},
    {"a": "#1f8f6b", "b": "#0f2e25", "bg": "#eefaf5", "emoji": "🟩"},
    {"a": "#8a46d1", "b": "#ffffff", "bg": "#1e1530", "emoji": "🟪"},
    {"a": "#f2b705", "b": "#f2f2f2", "bg": "#161616", "emoji": "🟨"},
]

FONT = 'font-family="Helvetica,Arial,DejaVu Sans,sans-serif"'


# ---------- Helpers ----------
def words(t):
    return t.split()


def initials(t):
    w = words(t)
    s = (w[0][0] + w[1][0]) if len(w) > 1 else (w[0] if w else "?")[:2]
    return escape(s.upper())


def fit(t, max_w, base):
    return max(14, min(base, max_w / (max(len(t), 1) * 0.62)))


# ---------- Templates (each returns SVG shapes for a 400x240 canvas) ----------
def monogram(t, c):
    return (
        f'<circle cx="200" cy="90" r="58" fill="{c["a"]}"/>'
        f'<text x="200" y="108" text-anchor="middle" {FONT} font-weight="700" font-size="50" fill="{c["bg"]}">{initials(t)}</text>'
        f'<text x="200" y="200" text-anchor="middle" {FONT} font-weight="600" letter-spacing="2" '
        f'font-size="{fit(t, 340, 32):.1f}" fill="{c["b"]}">{escape(t)}</text>'
    )


def badge(t, c):
    return (
        f'<rect x="40" y="70" width="320" height="100" rx="20" fill="{c["a"]}"/>'
        f'<text x="200" y="132" text-anchor="middle" {FONT} font-weight="700" '
        f'font-size="{fit(t, 280, 38):.1f}" fill="{c["bg"]}">{escape(t)}</text>'
    )


def underline(t, c):
    return (
        f'<text x="200" y="125" text-anchor="middle" {FONT} font-weight="700" '
        f'font-size="{fit(t, 320, 44):.1f}" fill="{c["b"]}">{escape(t)}</text>'
        f'<rect x="60" y="148" width="250" height="8" rx="4" fill="{c["a"]}"/>'
        f'<circle cx="340" cy="152" r="9" fill="{c["a"]}"/>'
    )


def stacked(t, c):
    w = words(t)[:3] or ["?"]
    n = len(w)
    size = min(46, 150 / n)
    y0 = 120 - (n - 1) * size * 0.55
    out = (
        f'<rect x="50" y="{y0 - size:.1f}" width="10" height="{n * size * 1.1 + 6:.1f}" '
        f'rx="5" fill="{c["a"]}"/>'
    )
    for i, word in enumerate(w):
        fsz = min(size, fit(word, 270, size))
        out += (
            f'<text x="80" y="{y0 + i * size * 1.1:.1f}" {FONT} font-weight="800" letter-spacing="1" '
            f'font-size="{fsz:.1f}" fill="{c["a"] if i == 0 else c["b"]}">{escape(word.upper())}</text>'
        )
    return out


def hexagon(t, c):
    return (
        f'<polygon points="200,28 254,59 254,121 200,152 146,121 146,59" fill="{c["a"]}"/>'
        f'<text x="200" y="107" text-anchor="middle" {FONT} font-weight="700" font-size="44" fill="{c["bg"]}">{initials(t)}</text>'
        f'<text x="200" y="200" text-anchor="middle" {FONT} font-weight="600" '
        f'font-size="{fit(t, 340, 28):.1f}" fill="{c["b"]}">{escape(t)}</text>'
    )


def pill(t, c):
    return (
        f'<rect x="30" y="75" width="340" height="90" rx="45" fill="none" stroke="{c["a"]}" stroke-width="6"/>'
        f'<circle cx="75" cy="120" r="12" fill="{c["a"]}"/>'
        f'<text x="215" y="132" text-anchor="middle" {FONT} font-weight="600" '
        f'font-size="{fit(t, 230, 32):.1f}" fill="{c["b"]}">{escape(t)}</text>'
    )


TEMPLATES = {
    "Monogram": monogram,
    "Badge": badge,
    "Underline": underline,
    "Stacked": stacked,
    "Hexagon": hexagon,
    "Pill": pill,
}


# ---------- Rendering ----------
def render_png(text: str, tpl: str, pal: int) -> io.BytesIO:
    c = PALETTES[pal]
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 240" width="400" height="240">'
        f'<rect width="400" height="240" fill="{c["bg"]}"/>{TEMPLATES[tpl](text, c)}</svg>'
    )
    png = cairosvg.svg2png(bytestring=svg.encode("utf-8"), output_width=1000)
    buf = io.BytesIO(png)
    buf.name = "logo.png"
    return buf


def keyboard(tpl: str, pal: int) -> InlineKeyboardMarkup:
    names = list(TEMPLATES)
    rows = []
    for i in range(0, len(names), 3):
        rows.append(
            [
                InlineKeyboardButton(("✅ " if n == tpl else "") + n, callback_data=f"t:{n}")
                for n in names[i : i + 3]
            ]
        )
    rows.append(
        [
            InlineKeyboardButton(("✅" if i == pal else p["emoji"]), callback_data=f"p:{i}")
            for i, p in enumerate(PALETTES)
        ]
    )
    return InlineKeyboardMarkup(rows)


# ---------- Handlers ----------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Send me any text (up to 30 characters) and I'll turn it into a logo.\n"
        "Then use the buttons to switch templates and colors."
    )


async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text.strip()
    if not text:
        return
    if len(text) > 30:
        await update.message.reply_text("Please keep it under 30 characters.")
        return
    ud = context.user_data
    ud["text"] = text
    ud.setdefault("tpl", "Monogram")
    ud.setdefault("pal", 0)
    await update.message.reply_photo(
        photo=render_png(text, ud["tpl"], ud["pal"]),
        caption=f"Logo for “{text}”",
        reply_markup=keyboard(ud["tpl"], ud["pal"]),
    )


async def on_button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    ud = context.user_data
    if "text" not in ud:
        await q.answer("Send me some text first.", show_alert=True)
        return
    kind, value = q.data.split(":", 1)
    if kind == "t" and value in TEMPLATES:
        ud["tpl"] = value
    elif kind == "p" and value.isdigit() and int(value) < len(PALETTES):
        ud["pal"] = int(value)
    await q.answer()
    await q.edit_message_media(
        media=InputMediaPhoto(
            render_png(ud["text"], ud["tpl"], ud["pal"]),
            caption=f"Logo for “{ud['text']}”",
        ),
        reply_markup=keyboard(ud["tpl"], ud["pal"]),
    )


def main():
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    if not token:
        raise SystemExit("Set the TELEGRAM_BOT_TOKEN environment variable first.")
    app = Application.builder().token(token).build()
    app.add_handler(CommandHandler(["start", "help"], start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    app.add_handler(CallbackQueryHandler(on_button))
    app.run_polling()


if __name__ == "__main__":
    main()
