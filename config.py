import os
from dotenv import load_dotenv

load_dotenv()

# ─── Core ────────────────────────────────────────────────
BOT_TOKEN        = os.getenv("BOT_TOKEN", "")
ADMIN_ID         = int(os.getenv("ADMIN_ID", "0"))

# ─── AI / LLM ────────────────────────────────────────────
OPENROUTER_API_KEY   = os.getenv("OPENROUTER_API_KEY", "")
STABILITY_API_KEY    = os.getenv("STABILITY_API_KEY", "")

# ─── Media / Data ────────────────────────────────────────
OMDB_API_KEY         = os.getenv("OMDB_API_KEY", "")          # movie search
REMOVE_BG_API_KEY    = os.getenv("REMOVE_BG_API_KEY", "")     # bg remover

# ─── URL Shortener ───────────────────────────────────────
SHORTENER_API_KEY    = os.getenv("SHORTENER_API_KEY", "")     # tinyurl / cuttly

# ─── Channels ────────────────────────────────────────────
FORCE_JOIN_CHANNEL   = os.getenv("FORCE_JOIN_CHANNEL", "")    # e.g. @mychannel
FILE_CLOUD_CHANNEL   = os.getenv("FILE_CLOUD_CHANNEL", "")    # private storage channel

# ─── Database ────────────────────────────────────────────
DATABASE_PATH        = os.getenv("DATABASE_PATH", "bot_data.db")

# ─── Models ──────────────────────────────────────────────
AI_CHAT_MODEL        = "openai/gpt-3.5-turbo"
AI_IMAGE_MODEL       = "stability-ai/sdxl"

# ─── Limits ──────────────────────────────────────────────
MAX_FILE_SIZE_MB     = 50
REFERRAL_BONUS       = 10       # coins per referral
TASK_REWARD          = 20       # coins for joining channel
MIN_WITHDRAW         = 100      # minimum coins to withdraw
