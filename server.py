"""
MT5 to Binance Futures API Bridge Server
Cung cấp REST API + WebSocket tương thích với Binance Futures
"""
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_socketio import SocketIO
import logging
from mt5_connector import mt5_connector
from binance_adapter import BinanceAdapter
from ws_handler import WebSocketSubscriptions, PriceStreamer
from ws_events import WebSocketEvents
import config

# Setup logging
class ColoredFormatter(logging.Formatter):
    """Custom formatter with colors"""
    
    COLORS = {
        'DEBUG': '\033[36m',    # Cyan
        'INFO': '\033[32m',     # Green
        'WARNING': '\033[33m',  # Yellow
        'ERROR': '\033[31m',    # Red
        'CRITICAL': '\033[35m', # Magenta
    }
    RESET = '\033[0m'
    BOLD = '\033[1m'
    
    def format(self, record):
        levelname = record.levelname
        if levelname in self.COLORS:
            record.levelname = f"{self.COLORS[levelname]}{self.BOLD}{levelname:8}{self.RESET}"
        
        # Color the message based on content
        if hasattr(record, 'msg'):
            msg = str(record.msg)
            if '✓' in msg or 'success' in msg.lower():
                record.msg = f"\033[32m{msg}{self.RESET}"
            elif '✗' in msg or 'failed' in msg.lower() or 'error' in msg.lower():
                record.msg = f"\033[31m{msg}{self.RESET}"
            elif '📡' in msg or 'subscribe' in msg.lower():
                record.msg = f"\033[36m{msg}{self.RESET}"
            elif '🚫' in msg or 'unsubscribe' in msg.lower():
                record.msg = f"\033[33m{msg}{self.RESET}"
        
        return super().format(record)

# Configure logging
handler = logging.StreamHandler()
handler.setFormatter(ColoredFormatter('%(asctime)s │ %(levelname)s │ %(name)s │ %(message)s', datefmt='%H:%M:%S'))

logging.basicConfig(
    level=logging.INFO,
    handlers=[handler]
)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
app.config['SECRET_KEY'] = 'mt5-bridge-secret'
CORS(app, origins=config.CORS_ORIGINS)

# Initialize SocketIO
socketio = SocketIO(
    app, 
    cors_allowed_origins=config.CORS_ORIGINS, 
    async_mode='threading', 
    logger=False, 
    engineio_logger=False,
    ping_timeout=60,
    ping_interval=25,
    websocket_compression=False,
    http_compression=False
)

# Initialize WebSocket components
ws_subscriptions = WebSocketSubscriptions()
ws_streamer = PriceStreamer(socketio, ws_subscriptions)
ws_events = WebSocketEvents(socketio, ws_subscriptions, ws_streamer)

# Initialize MT5 connection
@app.before_request
def before_first_request():
    """Khởi tạo kết nối MT5 trước request đầu tiên"""
    if not mt5_connector.connected:
        if not mt5_connector.initialize():
            logger.error("Failed to initialize MT5 connection")


# ============================================================================
# BINANCE FUTURES API ENDPOINTS
# ============================================================================

@app.route('/fapi/v1/ping', methods=['GET'])
def ping():
    """Test connectivity"""
    return jsonify(BinanceAdapter.ping())


@app.route('/fapi/v1/time', methods=['GET'])
def server_time():
    """Get server time"""
    return jsonify(BinanceAdapter.get_server_time())


@app.route('/fapi/v1/exchangeInfo', methods=['GET'])
def exchange_info():
    """Get exchange information"""
    return jsonify(BinanceAdapter.get_exchange_info())


@app.route('/fapi/v1/klines', methods=['GET'])
def klines():
    """Get kline/candlestick data"""
    try:
        symbol = request.args.get('symbol')
        interval = request.args.get('interval', '1m')
        limit = int(request.args.get('limit', config.DEFAULT_LIMIT))
        start_time = request.args.get('startTime', type=int)
        end_time = request.args.get('endTime', type=int)
        
        if not symbol:
            return jsonify({"code": -1102, "msg": "Mandatory parameter 'symbol' was not sent"}), 400
        
        klines_data = BinanceAdapter.get_klines(symbol, interval, limit, start_time, end_time)
        return jsonify(klines_data)
        
    except Exception as e:
        logger.error(f"Error in klines endpoint: {e}")
        return jsonify({"code": -1000, "msg": str(e)}), 500


@app.route('/fapi/v1/ticker/price', methods=['GET'])
def ticker_price():
    """Get symbol price ticker"""
    try:
        symbol = request.args.get('symbol')
        result = BinanceAdapter.get_ticker_price(symbol)
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error in ticker_price endpoint: {e}")
        return jsonify({"code": -1000, "msg": str(e)}), 500


@app.route('/fapi/v1/ticker/24hr', methods=['GET'])
def ticker_24hr():
    """Get 24hr ticker price change statistics"""
    try:
        symbol = request.args.get('symbol')
        result = BinanceAdapter.get_ticker_24h(symbol)
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error in ticker_24hr endpoint: {e}")
        return jsonify({"code": -1000, "msg": str(e)}), 500


@app.route('/fapi/v1/depth', methods=['GET'])
def depth():
    """Get order book depth"""
    try:
        symbol = request.args.get('symbol')
        limit = int(request.args.get('limit', 100))
        
        if not symbol:
            return jsonify({"code": -1102, "msg": "Mandatory parameter 'symbol' was not sent"}), 400
        
        result = BinanceAdapter.get_depth(symbol, limit)
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error in depth endpoint: {e}")
        return jsonify({"code": -1000, "msg": str(e)}), 500


@app.route('/fapi/v1/aggTrades', methods=['GET'])
def agg_trades():
    """Get aggregate trades"""
    try:
        symbol = request.args.get('symbol')
        limit = int(request.args.get('limit', 500))
        start_time = request.args.get('startTime', type=int)
        end_time = request.args.get('endTime', type=int)
        
        if not symbol:
            return jsonify({"code": -1102, "msg": "Mandatory parameter 'symbol' was not sent"}), 400
        
        result = BinanceAdapter.get_agg_trades(symbol, limit, start_time, end_time)
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error in aggTrades endpoint: {e}")
        return jsonify({"code": -1000, "msg": str(e)}), 500


@app.route('/fapi/v1/fundingRate', methods=['GET'])
def funding_rate():
    """Get funding rate history"""
    try:
        symbol = request.args.get('symbol')
        limit = int(request.args.get('limit', 100))
        
        result = BinanceAdapter.get_funding_rate(symbol, limit)
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error in fundingRate endpoint: {e}")
        return jsonify({"code": -1000, "msg": str(e)}), 500


@app.route('/fapi/v1/openInterest', methods=['GET'])
def open_interest():
    """Get open interest"""
    try:
        symbol = request.args.get('symbol')
        
        if not symbol:
            return jsonify({"code": -1102, "msg": "Mandatory parameter 'symbol' was not sent"}), 400
        
        result = BinanceAdapter.get_open_interest(symbol)
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Error in openInterest endpoint: {e}")
        return jsonify({"code": -1000, "msg": str(e)}), 500


# ============================================================================
# TRADINGVIEW UDF ENDPOINTS
# ============================================================================

@app.route('/tradingview/config', methods=['GET'])
def tv_config():
    """TradingView UDF config"""
    return jsonify({
        "supported_resolutions": ["1", "3", "5", "15", "30", "60", "120", "240", "360", "480", "720", "D", "W", "M"],
        "supports_group_request": False,
        "supports_marks": False,
        "supports_search": True,
        "supports_timescale_marks": False,
    })


@app.route('/tradingview/symbols', methods=['GET'])
def tv_symbols():
    """TradingView symbol info"""
    symbol = request.args.get('symbol', '')
    
    if not symbol:
        return jsonify({"s": "error", "errmsg": "Symbol is required"}), 400
    
    info = mt5_connector.get_symbol_info(symbol)
    if not info:
        return jsonify({"s": "error", "errmsg": "Symbol not found"}), 404
    
    return jsonify({
        "name": symbol,
        "ticker": symbol,
        "description": info.get("description", symbol),
        "type": "forex",
        "session": "24x7",
        "exchange": "MT5",
        "listed_exchange": "MT5",
        "timezone": "UTC",
        "minmov": 1,
        "pricescale": 10 ** info.get("digits", 5),
        "minmove2": 0,
        "has_intraday": True,
        "has_daily": True,
        "has_weekly_and_monthly": True,
        "supported_resolutions": ["1", "3", "5", "15", "30", "60", "120", "240", "360", "480", "720", "D", "W", "M"],
        "data_status": "streaming",
    })


@app.route('/tradingview/search', methods=['GET'])
def tv_search():
    """TradingView symbol search"""
    query = request.args.get('query', '').upper()
    limit = int(request.args.get('limit', 30))
    
    symbols = mt5_connector.get_symbols()
    
    filtered = [s for s in symbols if query in s.upper()][:limit]
    
    result = []
    for symbol in filtered:
        info = mt5_connector.get_symbol_info(symbol)
        if info:
            result.append({
                "symbol": symbol,
                "full_name": symbol,
                "description": info.get("description", symbol),
                "exchange": "MT5",
                "type": "forex"
            })
    
    return jsonify(result)


@app.route('/tradingview/history', methods=['GET'])
def tv_history():
    """TradingView historical data"""
    try:
        symbol = request.args.get('symbol')
        resolution = request.args.get('resolution', '60')
        from_ts = int(request.args.get('from', 0))
        to_ts = int(request.args.get('to', 0))
        
        if not symbol:
            return jsonify({"s": "error", "errmsg": "Symbol is required"}), 400
        
        resolution_map = {
            "1": "1m", "3": "3m", "5": "5m", "15": "15m", "30": "30m",
            "60": "1h", "120": "2h", "240": "4h", "360": "6h", "480": "8h", "720": "12h",
            "D": "1d", "1D": "1d", "W": "1w", "1W": "1w", "M": "1M", "1M": "1M"
        }
        
        interval = resolution_map.get(resolution, "1h")
        
        df = mt5_connector.get_klines(
            symbol, 
            interval, 
            limit=5000,
            start_time=from_ts * 1000,
            end_time=to_ts * 1000
        )
        
        if df is None or df.empty:
            return jsonify({"s": "no_data"})
        
        response = {
            "s": "ok",
            "t": (df['time'] / 1000).astype(int).tolist(),
            "o": df['open'].tolist(),
            "h": df['high'].tolist(),
            "l": df['low'].tolist(),
            "c": df['close'].tolist(),
            "v": df['volume'].tolist(),
        }
        
        return jsonify(response)
        
    except Exception as e:
        logger.error(f"Error in tv_history endpoint: {e}")
        return jsonify({"s": "error", "errmsg": str(e)}), 500


# ============================================================================
# UTILITY ENDPOINTS
# ============================================================================

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({
        "status": "ok",
        "mt5_connected": mt5_connector.connected,
        "service": "MT5 Binance Bridge"
    })


@app.route('/symbols', methods=['GET'])
def list_symbols():
    """List all available symbols"""
    symbols = mt5_connector.get_symbols()
    return jsonify({
        "count": len(symbols),
        "symbols": symbols
    })


@app.route('/ws/info')
def ws_info():
    """WebSocket server info"""
    return jsonify({
        'status': 'running',
        'streaming': ws_streamer.running,
        'subscriptions': {
            'ticker': len(ws_subscriptions.ticker),
            'allTickers': len(ws_subscriptions.all_tickers),
            'kline': len(ws_subscriptions.kline),
            'depth': len(ws_subscriptions.depth),
        }
    })


@app.route('/dashboard')
def dashboard():
    """Dashboard page"""
    return app.send_static_file('dashboard.html')


# ============================================================================
# ERROR HANDLERS
# ============================================================================

@app.errorhandler(404)
def not_found(error):
    return jsonify({"code": -1003, "msg": "Endpoint not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    return jsonify({"code": -1000, "msg": "Internal server error"}), 500


# ============================================================================
# MAIN
# ============================================================================

if __name__ == '__main__':
    print("\n" + "═" * 70)
    print("  🚀 MT5 BINANCE BRIDGE SERVER")
    print("═" * 70)
    
    try:
        # Initialize MT5
        logger.info("⚙️  Initializing MT5 connection...")
        if mt5_connector.initialize():
            logger.info("✓ MT5 initialized successfully")
            
            print("\n" + "─" * 70)
            print("  📡 SERVER ENDPOINTS")
            print("─" * 70)
            print(f"  HTTP Server    : \033[36mhttp://{config.HOST}:{config.PORT}\033[0m")
            print(f"  WebSocket      : \033[36mws://{config.HOST}:{config.PORT}/socket.io/\033[0m")
            print(f"  Dashboard      : \033[36mhttp://localhost:{config.PORT}/dashboard\033[0m")
            print(f"  Health Check   : \033[36mhttp://localhost:{config.PORT}/health\033[0m")
            print(f"  WS Info        : \033[36mhttp://localhost:{config.PORT}/ws/info\033[0m")
            
            print("\n" + "─" * 70)
            print("  🔌 WEBSOCKET STREAMS")
            print("─" * 70)
            print("  \033[33m<symbol>@ticker\033[0m              - Individual ticker price")
            print("  \033[33m!ticker@arr\033[0m                  - All market tickers")
            print("  \033[33m<symbol>@kline_<interval>\033[0m    - Candlestick data")
            print("  \033[33m<symbol>@depth\033[0m               - Order book depth")
            
            print("\n" + "─" * 70)
            print("  📝 EXAMPLES")
            print("─" * 70)
            print("  \033[32mEURUSD@ticker\033[0m")
            print("  \033[32mGBPUSD@kline_1m\033[0m")
            print("  \033[32m!ticker@arr\033[0m")
            
            print("\n" + "─" * 70)
            print("  ⚡ Server is running... Press Ctrl+C to stop")
            print("═" * 70 + "\n")
            
            # Run SocketIO app
            socketio.run(
                app,
                host=config.HOST,
                port=config.PORT,
                debug=config.DEBUG,
                use_reloader=False,
                allow_unsafe_werkzeug=True
            )
        else:
            print("\n" + "═" * 70)
            print("  ❌ FAILED TO INITIALIZE MT5")
            print("═" * 70)
            print("\n  \033[33m⚠️  TROUBLESHOOTING:\033[0m\n")
            print("  1. Make sure MetaTrader 5 is installed and running")
            print("  2. Login to your MT5 account")
            print("  3. Enable 'Algo Trading' in MT5:")
            print("     \033[36mTools → Options → Expert Advisors\033[0m")
            print("     ✓ Allow automated trading")
            print("     ✓ Allow DLL imports")
            print("\n" + "═" * 70 + "\n")
    
    except KeyboardInterrupt:
        print("\n\n" + "═" * 70)
        print("  🛑 SHUTTING DOWN SERVER")
        print("═" * 70)
        logger.info("⏳ Stopping WebSocket streaming...")
        ws_streamer.stop()
        logger.info("⏳ Closing MT5 connection...")
        mt5_connector.shutdown()
        print("  ✓ Server stopped successfully")
        print("═" * 70 + "\n")
    
    except Exception as e:
        logger.error(f"❌ Server error: {e}")
    
    finally:
        ws_streamer.stop()
        mt5_connector.shutdown()
