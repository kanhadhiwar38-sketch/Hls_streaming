# 🎬 Telegram VideoStream Bot

Auto-save videos to a private Telegram channel and generate instant streaming links — zero proxy, pure redirect.

```
User → Bot → Private Channel → file_id → DB → Stream Link → User
```

---

## ⚡ Quick Start

### 1. Clone & Install

```bash
git clone <your-repo>
cd telegram-video-bot
pip install -r requirements.txt
```

### 2. Configure Environment

```bash
cp .env.example .env
```

Edit `.env` with your values:

| Variable | Description |
|----------|-------------|
| `API_ID` | From [my.telegram.org](https://my.telegram.org) → API Development Tools |
| `API_HASH` | From [my.telegram.org](https://my.telegram.org) |
| `BOT_TOKEN` | From [@BotFather](https://t.me/BotFather) |
| `CHANNEL_ID` | Your private channel ID (format: `-100XXXXXXXXXX`) |
| `BASE_URL` | Your Render web service URL |

### 3. Get Your Channel ID

1. Add your bot as **admin** to your private channel
2. Forward any message from the channel to [@userinfobot](https://t.me/userinfobot)
3. Copy the `Chat ID` — it looks like `-1001234567890`

### 4. Run Locally

**Terminal 1 — Web server:**
```bash
python server.py
```

**Terminal 2 — Bot:**
```bash
python bot.py
```

---

## 🚀 Deploy on Render

### Step 1 — Push to GitHub
```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/you/telegram-video-bot.git
git push -u origin main
```

### Step 2 — Create Web Service
1. Go to [render.com](https://render.com) → **New → Web Service**
2. Connect your GitHub repo
3. Settings:
   - **Build Command:** `pip install -r requirements.txt`
   - **Start Command:** `python server.py`
4. Add Environment Variables:
   - `BOT_TOKEN` → your bot token
5. Add a **Disk** (for persistent DB):
   - Name: `video-db`
   - Mount Path: `/data`
   - Size: 1 GB
6. Set `DB_PATH` = `/data/db.json`
7. **Deploy** — copy your URL (e.g. `https://videostream-abc123.onrender.com`)

### Step 3 — Create Background Worker
1. **New → Background Worker**
2. Same repo
3. **Start Command:** `python bot.py`
4. Add Environment Variables:
   - `API_ID`, `API_HASH`, `BOT_TOKEN`
   - `CHANNEL_ID` → your private channel ID
   - `BASE_URL` → your Web Service URL from Step 2
5. Add same **Disk** (mount at `/data`)
6. Deploy

> **Note:** Both services share the same disk (`/data/db.json`) so the bot writes and the server reads from the same file.

---

## 📁 Project Structure

```
telegram-video-bot/
├── bot.py           # Pyrogram bot — receives videos, saves to channel
├── server.py        # aiohttp web server — redirect-based streaming
├── requirements.txt
├── render.yaml      # One-click Render deployment config
├── Procfile         # Local process manager
├── .env.example     # Environment template
└── README.md
```

---

## 🔄 How It Works

```
1. User sends video to bot
        ↓
2. Bot calls: sent = await message.copy(chat_id=CHANNEL_ID)
        ↓
3. Bot extracts: file_id = sent.video.file_id
        ↓
4. Bot saves to db.json: { "1": "AgADxxxx" }
        ↓
5. Bot replies: "✅ Video saved! 🔗 https://your-app.onrender.com/stream/1"
        ↓
6. User opens link → server hits Telegram getFile API
        ↓
7. Server gets file_path → builds CDN URL
        ↓
8. Server responds: 302 redirect → https://api.telegram.org/file/bot<TOKEN>/...
        ↓
9. User's browser/player streams directly from Telegram CDN ✅
```

---

## 🌐 API Endpoints

| Endpoint | Description |
|----------|-------------|
| `GET /` | Health check / info |
| `GET /stream/{id}` | Redirect to video CDN URL |
| `GET /videos` | List all stored video IDs |

---

## 📦 db.json Format

```json
{
  "1": "AgADxxxxxxxxxxxxxxxxxxxx",
  "2": "AgADyyyyyyyyyyyyyyyyyy"
}
```

Only `file_id` is stored — no filenames, no sizes, no user data.

---

## ❌ Strict Rules (by design)

- ✅ Uses **302 redirect** — server never handles video bytes
- ✅ Stores **only file_id** in DB
- ✅ Video served directly from **Telegram CDN**
- ❌ No proxy streaming
- ❌ No file downloads to server

---

## 🔧 Troubleshooting

**Bot can't copy to channel:**
→ Make sure bot is **admin** with "Post Messages" permission in the channel

**`CHANNEL_ID` format:**
→ Must be `-100XXXXXXXXXX` (negative, 13 digits). Use @userinfobot to find it.

**Redirect gives 404:**
→ Telegram file links expire after ~1 hour. The link regenerates fresh on each `/stream/{id}` visit.

**DB not shared between bot and server on Render:**
→ Both services must mount the **same disk** at `/data`

---

## 📄 License

MIT — free to use and modify.
