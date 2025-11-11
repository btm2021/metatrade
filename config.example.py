"""
Cấu hình cho MT5 Bridge Server
Copy file này thành config.py và điền thông tin của bạn
"""

# MetaTrader5 Configuration
# Account Info - Update with your credentials
MT5_LOGIN = None  # Your MT5 account number (or None to use current login)
MT5_PASSWORD = ""  # Your MT5 password (leave empty if using current login)
MT5_SERVER = ""    # Your MT5 server (leave empty if using current login)
MT5_PATH = r"C:\Program Files\MetaTrader 5\terminal64.exe"

# Server Configuration
HOST = "0.0.0.0"
PORT = 5000
DEBUG = True

# CORS Configuration
CORS_ORIGINS = "*"

# Timeframe mapping MT5 -> Binance style
TIMEFRAME_MAP = {
    "1m": 1,      # MT5.TIMEFRAME_M1
    "3m": 3,      # MT5.TIMEFRAME_M3
    "5m": 5,      # MT5.TIMEFRAME_M5
    "15m": 15,    # MT5.TIMEFRAME_M15
    "30m": 30,    # MT5.TIMEFRAME_M30
    "1h": 60,     # MT5.TIMEFRAME_H1
    "2h": 120,    # MT5.TIMEFRAME_H2
    "4h": 240,    # MT5.TIMEFRAME_H4
    "6h": 360,    # MT5.TIMEFRAME_H6
    "8h": 480,    # MT5.TIMEFRAME_H8
    "12h": 720,   # MT5.TIMEFRAME_H12
    "1d": 1440,   # MT5.TIMEFRAME_D1
    "3d": 4320,   # MT5.TIMEFRAME_D1 * 3
    "1w": 10080,  # MT5.TIMEFRAME_W1
    "1M": 43200,  # MT5.TIMEFRAME_MN1
}

# Default limits
DEFAULT_LIMIT = 500
MAX_LIMIT = 1500
