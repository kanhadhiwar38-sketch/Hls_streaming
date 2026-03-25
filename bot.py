"""
Telegram Video Bot
Receives videos → copies to private channel → saves file_id → returns stream link
"""

import os
import json
import logging
from pyrogram import Client, filters
from pyrogram.types import Message
from dotenv import load_dotenv

load_dotenv()

# ─── Logging ──────────────────────────────────────────────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
log = logging.getLogger(__name__)

# ─── Config ───────────────────────────────────────────────────────────────────
API_ID     = int(os.environ["API_ID"])
API_HASH   = os.environ["API_HASH"]
BOT_TOKEN  = os.environ["BOT_TOKEN"]
CHANNEL_ID = int(os.environ["CHANNEL_ID"])   # e.g. -1001234567890
BASE_URL   = os.environ.get("BASE_URL", "http://localhost:8000")
DB_PATH    = os.environ.get("DB_PATH", "db.json")

# ─── Database helpers ─────────────────────────────────────────────────────────
def load_db() -> dict:
    if os.path.exists(DB_PATH):
        with open(DB_PATH, "r") as f:
            return json.load(f)
    return {}

def save_db(db: dict) -> None:
    with open(DB_PATH, "w") as f:
        json.dump(db, f, indent=2)

def next_id(db: dict) -> str:
    if not db:
        return "1"
    return str(max(int(k) for k in db.keys()) + 1)

def store_file_id(file_id: str) -> str:
    """Persist file_id and return the assigned numeric video ID."""
    db = load_db()
    vid = next_id(db)
    db[vid] = file_id
    save_db(db)
    log.info(f"[DB] Stored file_id for video ID={vid}")
    return vid

# ─── Pyrogram client ──────────────────────────────────────────────────────────
app = Client(
    "videobot",
    api_id=API_ID,
    api_hash=API_HASH,
    bot_token=BOT_TOKEN,
)

# ─── /start ───────────────────────────────────────────────────────────────────
@app.on_message(filters.command("start") & filters.private)
async def cmd_start(client: Client, message: Message):
    await message.reply_text(
        "👋 **Welcome to VideoStream Bot!**\n\n"
        "📤 Send me any **video** or **MP4 document** and I'll:\n"
        "• Save it securely to our private channel\n"
        "• Generate a unique streaming link for you\n\n"
        "Just drop your video below 🎬",
        parse_mode="markdown",
    )

# ─── Video / Document handler ─────────────────────────────────────────────────
@app.on_message(filters.private & (filters.video | filters.document))
async def handle_video(client: Client, message: Message):

    # Reject non-video documents
    if message.document:
        mime = message.document.mime_type or ""
        if "video" not in mime and not mime.endswith("mp4"):
            await message.reply_text("⚠️ Please send a video or an MP4 file.")
            return

    log.info(f"[BOT] Video received from user {message.from_user.id}")

    processing_msg = await message.reply_text("⏳ Processing your video…")

    try:
        # ── Copy to private channel ──────────────────────────────────────────
        sent = await message.copy(chat_id=CHANNEL_ID)
        log.info(f"[BOT] Message copied to channel. Msg ID={sent.id}")

        # ── Extract file_id ──────────────────────────────────────────────────
        if sent.video:
            file_id = sent.video.file_id
        elif sent.document:
            file_id = sent.document.file_id
        else:
            await processing_msg.edit_text("❌ Could not extract file from channel message.")
            return

        log.info(f"[BOT] Extracted file_id: {file_id[:20]}…")

        # ── Save to DB ───────────────────────────────────────────────────────
        vid = store_file_id(file_id)

        # ── Build stream link ────────────────────────────────────────────────
        stream_url = f"{BASE_URL}/stream/{vid}"
        log.info(f"[BOT] Stream link generated: {stream_url}")

        # ── Reply to user ────────────────────────────────────────────────────
        await processing_msg.edit_text(
            f"✅ **Video saved!**\n\n"
            f"🔗 {stream_url}\n\n"
            f"📌 Video ID: `{vid}`",
            parse_mode="markdown",
        )

    except Exception as e:
        log.error(f"[BOT] Error handling video: {e}", exc_info=True)
        await processing_msg.edit_text(
            "❌ Something went wrong. Please try again.\n"
            f"Error: `{e}`",
            parse_mode="markdown",
        )

# ─── Run ──────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    log.info("[BOT] Starting VideoStream Bot…")
    app.run()
