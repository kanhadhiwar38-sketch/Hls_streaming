"""
Streaming Backend  (aiohttp)
GET /stream/{id}  →  lookup file_id  →  getFile  →  302 redirect to CDN URL
No proxy. No data passes through this server.
"""

import os
import json
import logging
import aiohttp
from aiohttp import web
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
BOT_TOKEN = os.environ["BOT_TOKEN"]
DB_PATH   = os.environ.get("DB_PATH", "db.json")
PORT      = int(os.environ.get("PORT", 8000))

TG_API    = f"https://api.telegram.org/bot{BOT_TOKEN}"
TG_FILE   = f"https://api.telegram.org/file/bot{BOT_TOKEN}"

# ─── DB helper ────────────────────────────────────────────────────────────────
def load_db() -> dict:
    if os.path.exists(DB_PATH):
        with open(DB_PATH, "r") as f:
            return json.load(f)
    return {}

# ─── Routes ───────────────────────────────────────────────────────────────────
async def index(request: web.Request) -> web.Response:
    return web.Response(
        text=(
            "🎬 VideoStream Bot Backend\n\n"
            "Usage: GET /stream/{video_id}\n"
            "Example: /stream/1\n"
        ),
        content_type="text/plain",
    )


async def stream(request: web.Request) -> web.Response:
    vid = request.match_info.get("id", "").strip()

    if not vid:
        raise web.HTTPBadRequest(reason="Missing video ID")

    # ── Lookup file_id ────────────────────────────────────────────────────────
    db = load_db()
    file_id = db.get(vid)

    if not file_id:
        log.warning(f"[STREAM] Video ID={vid} not found in DB")
        raise web.HTTPNotFound(reason=f"Video ID '{vid}' not found")

    log.info(f"[STREAM] Resolving video ID={vid}, file_id={file_id[:20]}…")

    # ── Call Telegram getFile API ─────────────────────────────────────────────
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(
                f"{TG_API}/getFile",
                params={"file_id": file_id},
                timeout=aiohttp.ClientTimeout(total=10),
            ) as resp:
                data = await resp.json()

        if not data.get("ok"):
            log.error(f"[STREAM] Telegram getFile error: {data}")
            raise web.HTTPBadGateway(
                reason=f"Telegram API error: {data.get('description', 'unknown')}"
            )

        file_path = data["result"]["file_path"]
        video_url = f"{TG_FILE}/{file_path}"

        log.info(f"[STREAM] Redirecting ID={vid} → {video_url}")

        # ── 302 Redirect — server never touches video bytes ───────────────────
        raise web.HTTPFound(location=video_url)

    except web.HTTPException:
        raise  # re-raise HTTP responses as-is

    except Exception as e:
        log.error(f"[STREAM] Unexpected error: {e}", exc_info=True)
        raise web.HTTPInternalServerError(reason=str(e))


async def list_videos(request: web.Request) -> web.Response:
    """Optional: list all stored video IDs (no file_ids exposed)."""
    db = load_db()
    payload = {
        "total": len(db),
        "videos": [
            {"id": k, "stream_url": f"/stream/{k}"}
            for k in sorted(db.keys(), key=int)
        ],
    }
    return web.json_response(payload)


# ─── App factory ──────────────────────────────────────────────────────────────
def make_app() -> web.Application:
    app = web.Application()
    app.router.add_get("/",             index)
    app.router.add_get("/stream/{id}",  stream)
    app.router.add_get("/videos",       list_videos)
    return app


# ─── Entry point ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    log.info(f"[SERVER] Starting streaming backend on port {PORT}…")
    web.run_app(make_app(), host="0.0.0.0", port=PORT)
