# MT5 Binance Bridge Server

🚀 **Real-time data bridge** giữa MetaTrader 5 và Binance-compatible API/WebSocket

Server này cho phép bạn stream dữ liệu real-time từ MetaTrader 5 thông qua REST API và WebSocket tương thích với Binance Futures API format.

---

## ✨ Features

### 📡 REST API Endpoints
- **Binance Futures API Compatible**
  - `/fapi/v1/ping` - Test connectivity
  - `/fapi/v1/time` - Server time
  - `/fapi/v1/exchangeInfo` - Exchange information
  - `/fapi/v1/klines` - OHLCV candlestick data
  - `/fapi/v1/ticker/price` - Latest price
  - `/fapi/v1/ticker/24hr` - 24h ticker statistics
  - `/fapi/v1/depth` - Order book depth
  - `/fapi/v1/aggTrades` - Aggregate trades
  - `/fapi/v1/fundingRate` - Funding rate history
  - `/fapi/v1/openInterest` - Open interest

### 🔌 WebSocket Streams
- **Real-time Price Streaming**
  - `<symbol>@ticker` - Individual ticker updates
  - `!ticker@arr` - All market tickers
  - `<symbol>@kline_<interval>` - Candlestick updates
  - `<symbol>@depth` - Order book depth updates

### 📊 TradingView Integration
- **UDF (Universal Data Feed) API**
  - `/tradingview/config` - Configuration
  - `/tradingview/symbols` - Symbol info
  - `/tradingview/search` - Symbol search
  - `/tradingview/history` - Historical data

### 🎛️ Dashboard
- **Real-time Monitoring Dashboard**
  - Server & MT5 status
  - System resources (CPU, Memory)
  - WebSocket statistics
  - Active subscriptions
  - Live price table with sorting
  - Activity logs
  - Real-time charts

---

## 📋 Requirements

- **Python 3.8+**
- **MetaTrader 5** (installed and logged in)
- **Windows OS** (MT5 requirement)

---

## 🚀 Quick Start

### 1. Installation

```bash
# Clone repository
git clone <your-repo-url>
cd mt5_datafeed

# Create virtual environment
python -m venv venv

# Activate virtual environment
venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configuration

Edit `config.py`:

```python
# MetaTrader5 Configuration
MT5_LOGIN = 52599190              # Your MT5 account number
MT5_PASSWORD = "your_password"    # Your MT5 password
MT5_SERVER = "ICMarketsSC-Demo"   # Your MT5 server
MT5_PATH = r"C:\Program Files\MetaTrader 5\terminal64.exe"

# Server Configuration
HOST = "0.0.0.0"
PORT = 5000
DEBUG = True

# CORS Configuration
CORS_ORIGINS = "*"
```

### 3. Start Server

**Option 1: Using Batch File (Recommended)**
```bash
# Double-click or run:
start_server.bat
```

This will:
- ✅ Check if MT5 is running (start if not)
- ✅ Activate virtual environment
- ✅ Start Flask server

**Option 2: Manual Start**
```bash
# Activate virtual environment
venv\Scripts\activate

# Start server
python server.py
```

### 4. Access Dashboard

Open browser and navigate to:
```
http://localhost:5000/dashboard
```

---

## 📖 Usage Examples

### REST API

**Get Latest Price**
```bash
curl http://localhost:5000/fapi/v1/ticker/price?symbol=EURUSD
```

**Get Klines/Candlesticks**
```bash
curl "http://localhost:5000/fapi/v1/klines?symbol=EURUSD&interval=1h&limit=100"
```

**Get 24h Ticker**
```bash
curl http://localhost:5000/fapi/v1/ticker/24hr?symbol=EURUSD
```

### WebSocket

**JavaScript Example**
```javascript
const socket = io('http://localhost:5000');

// Connect
socket.on('connect', () => {
    console.log('Connected');
    
    // Subscribe to EURUSD ticker
    socket.emit('subscribe', {
        method: 'SUBSCRIBE',
        params: ['EURUSD@ticker'],
        id: 1
    });
});

// Receive ticker updates
socket.on('ticker', (data) => {
    console.log('Price:', data.c);
    console.log('Change:', data.P + '%');
});

// Subscribe to all tickers
socket.emit('subscribe', {
    method: 'SUBSCRIBE',
    params: ['!ticker@arr'],
    id: 2
});

socket.on('allTickers', (data) => {
    console.log('Received', data.length, 'tickers');
});
```

**Python Example**
```python
import socketio

sio = socketio.Client()

@sio.on('connect')
def on_connect():
    print('Connected')
    sio.emit('subscribe', {
        'method': 'SUBSCRIBE',
        'params': ['EURUSD@ticker'],
        'id': 1
    })

@sio.on('ticker')
def on_ticker(data):
    print(f"Price: {data['c']}, Change: {data['P']}%")

sio.connect('http://localhost:5000')
sio.wait()
```

---

## 🎯 WebSocket Stream Formats

### Individual Ticker
```json
{
    "e": "24hrTicker",
    "s": "EURUSD",
    "c": "1.08450",
    "p": "0.00120",
    "P": "0.11",
    "b": "1.08448",
    "a": "1.08452",
    "v": "12345",
    "E": 1699876543000
}
```

### All Tickers
```json
[
    {
        "e": "24hrTicker",
        "s": "EURUSD",
        "c": "1.08450",
        ...
    },
    {
        "e": "24hrTicker",
        "s": "GBPUSD",
        "c": "1.25680",
        ...
    }
]
```

### Kline/Candlestick
```json
{
    "e": "kline",
    "s": "EURUSD",
    "k": {
        "t": 1699876543000,
        "T": 1699876603000,
        "s": "EURUSD",
        "i": "1m",
        "o": "1.08440",
        "h": "1.08460",
        "l": "1.08430",
        "c": "1.08450",
        "v": "1234",
        "x": true
    }
}
```

---

## 🛠️ Management Scripts

### Start Server
```bash
start_server.bat
```
- Starts MT5 if not running
- Activates virtual environment
- Starts Flask server

### Stop Server
```bash
stop_server.bat
```
- Stops Python server
- Stops MetaTrader 5

### Restart Server
```bash
restart_server.bat
```
- Stops everything
- Restarts server

---

## 📁 Project Structure

```
mt5_datafeed/
├── server.py              # Main Flask server
├── config.py              # Configuration
├── mt5_connector.py       # MT5 connection & data fetching
├── binance_adapter.py     # Binance API format adapter
├── ws_handler.py          # WebSocket streaming handler
├── ws_events.py           # WebSocket event handlers
├── requirements.txt       # Python dependencies
├── start_server.bat       # Start script
├── stop_server.bat        # Stop script
├── restart_server.bat     # Restart script
├── static/
│   └── dashboard.html     # Monitoring dashboard
└── venv/                  # Virtual environment
```

---

## 🔧 Configuration Options

### Timeframe Mapping
```python
TIMEFRAME_MAP = {
    "1m": 1,      # 1 minute
    "5m": 5,      # 5 minutes
    "15m": 15,    # 15 minutes
    "30m": 30,    # 30 minutes
    "1h": 60,     # 1 hour
    "4h": 240,    # 4 hours
    "1d": 1440,   # 1 day
    "1w": 10080,  # 1 week
    "1M": 43200,  # 1 month
}
```

### Limits
```python
DEFAULT_LIMIT = 500   # Default number of candles
MAX_LIMIT = 1500      # Maximum number of candles
```

---

## 🐛 Troubleshooting

### MT5 Connection Failed
1. Make sure MetaTrader 5 is installed and running
2. Login to your MT5 account
3. Enable 'Algo Trading' in MT5:
   - Tools → Options → Expert Advisors
   - ✓ Allow automated trading
   - ✓ Allow DLL imports

### WebSocket Not Connecting
1. Check if server is running: `http://localhost:5000/health`
2. Check browser console for errors
3. Try refreshing the page
4. Check firewall settings

### No Data Received
1. Verify MT5 is connected: Check dashboard
2. Check if symbols are visible in MT5
3. Verify symbol names (case-sensitive)
4. Check server logs for errors

---

## 📊 Dashboard Features

Access at: `http://localhost:5000/dashboard`

- **Server Info**: Host, port, connections, requests/min
- **System Resources**: CPU & Memory usage with charts
- **WebSocket Stats**: Active clients, messages, streaming status
- **MT5 Connection**: Status, account, server, symbols count
- **Active Subscriptions**: Breakdown by stream type
- **Request Rate Chart**: Real-time request rate visualization
- **CPU Usage Chart**: Real-time CPU monitoring
- **Live Prices**: Top 10 symbols with price changes
- **Activity Log**: Real-time server events
- **All Tickers Table**: Full market data with sorting

---

## 🔐 Security Notes

⚠️ **Important**: This server is designed for local development/testing.

For production use:
- Change `SECRET_KEY` in server.py
- Configure proper CORS origins
- Use HTTPS/WSS
- Implement authentication
- Remove sensitive data from config.py
- Use environment variables for credentials

---

## 📝 API Compatibility

This server implements a **subset** of Binance Futures API:
- ✅ Market data endpoints
- ✅ WebSocket streams
- ❌ Trading endpoints (not implemented)
- ❌ Account endpoints (not implemented)

---

## 🤝 Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

## 📄 License

MIT License - feel free to use this project for personal or commercial purposes.

---

## 🙏 Acknowledgments

- MetaTrader 5 Python API
- Flask & Flask-SocketIO
- Chart.js for dashboard visualizations
- Socket.IO for WebSocket communication

---

## 📞 Support

For issues or questions:
1. Check the troubleshooting section
2. Review server logs
3. Check browser console
4. Open an issue on GitHub

---

## 🎉 Happy Trading!

Built with ❤️ for the trading community
