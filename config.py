import os
from dotenv import load_dotenv

load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")
TIMEFRAME = "15m"
WATCHLIST = ["BTC/USDT", "ETH/USDT", "EDEN/USDT", "POWER/USDT"]
RISK_PCT = 0.005
MAX_LEVERAGE = 3.0
MIN_SCORE = 75