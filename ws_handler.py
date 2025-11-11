"""
WebSocket Handler - Xử lý streaming real-time từ MT5
"""
import logging
import threading
import time
import MetaTrader5 as mt5
from typing import Dict, Set
from mt5_connector import mt5_connector

# Setup logger
logger = logging.getLogger(__name__)


class WebSocketSubscriptions:
    """Quản lý subscriptions"""
    
    def __init__(self):
        self.ticker: Dict[str, Set[str]] = {}
        self.all_tickers: Set[str] = set()
        self.kline: Dict[str, Set[str]] = {}
        self.depth: Dict[str, Set[str]] = {}
        self.price_cache: Dict[str, Dict] = {}
    
    def clear_client(self, sid: str):
        """Xóa tất cả subscriptions của client"""
        # Clear ticker
        for symbol in list(self.ticker.keys()):
            room_name = f'ticker_{symbol}_{sid}'
            self.ticker[symbol].discard(room_name)
            if not self.ticker[symbol]:
                del self.ticker[symbol]
        
        # Clear all tickers
        self.all_tickers.discard(f'allTickers_{sid}')
        
        # Clear kline
        for stream_key in list(self.kline.keys()):
            room_name = f'kline_{stream_key}_{sid}'
            self.kline[stream_key].discard(room_name)
            if not self.kline[stream_key]:
                del self.kline[stream_key]
        
        # Clear depth
        for symbol in list(self.depth.keys()):
            room_name = f'depth_{symbol}_{sid}'
            self.depth[symbol].discard(room_name)
            if not self.depth[symbol]:
                del self.depth[symbol]


class PriceStreamer:
    """Streaming giá real-time từ MT5"""
    
    def __init__(self, socketio, subscriptions: WebSocketSubscriptions):
        self.socketio = socketio
        self.subscriptions = subscriptions
        self.running = False
        self.thread = None
        self.update_interval = 0.1
    
    def start(self):
        """Bắt đầu streaming"""
        if not self.running:
            self.running = True
            self.thread = threading.Thread(target=self._stream_loop, daemon=True)
            self.thread.start()
            logger.info("⚡ Price streaming started")
    
    def stop(self):
        """Dừng streaming"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)
        logger.info("⏹️  Price streaming stopped")
    
    def _stream_loop(self):
        """Main streaming loop"""
        while self.running:
            try:
                if self.subscriptions.ticker:
                    self._stream_tickers()
                
                if self.subscriptions.all_tickers:
                    self._stream_all_tickers()
                
                if self.subscriptions.kline:
                    self._stream_klines()
                
                if self.subscriptions.depth:
                    self._stream_depth()
                
                time.sleep(self.update_interval)
                
            except Exception as e:
                logger.error(f"❌ Streaming error: {e}")
                time.sleep(1)
    
    def _stream_tickers(self):
        """Stream individual ticker prices"""
        for symbol, rooms in list(self.subscriptions.ticker.items()):
            if not rooms:
                continue
            
            try:
                tick = mt5.symbol_info_tick(symbol)
                if not tick:
                    continue
                
                current_price = tick.last if tick.last > 0 else (tick.bid + tick.ask) / 2
                
                cache_key = f"ticker_{symbol}"
                cached = self.subscriptions.price_cache.get(cache_key, {})
                
                if (cached.get('price') != current_price or 
                    cached.get('bid') != tick.bid or 
                    cached.get('ask') != tick.ask):
                    
                    last_price = cached.get('price', current_price)
                    price_change = current_price - last_price if last_price else 0
                    price_change_percent = (price_change / last_price * 100) if last_price else 0
                    
                    data = {
                        'e': '24hrTicker',
                        's': symbol,
                        'c': str(current_price),
                        'p': str(price_change),
                        'P': f"{price_change_percent:.2f}",
                        'b': str(tick.bid),
                        'a': str(tick.ask),
                        'v': str(tick.volume),
                        'E': int(tick.time * 1000),
                    }
                    
                    for room in rooms:
                        self.socketio.emit('ticker', data, room=room)
                    
                    self.subscriptions.price_cache[cache_key] = {
                        'price': current_price,
                        'bid': tick.bid,
                        'ask': tick.ask,
                        'time': tick.time
                    }
                    
            except Exception as e:
                logger.debug(f"Ticker error {symbol}: {e}")
    
    def _stream_all_tickers(self):
        """Stream all market tickers"""
        if not self.subscriptions.all_tickers:
            return
        
        try:
            symbols = mt5.symbols_get()
            if not symbols:
                return
            
            tickers = []
            visible_symbols = [s for s in symbols if s.visible]
            
            for symbol_info in visible_symbols:
                symbol = symbol_info.name
                tick = mt5.symbol_info_tick(symbol)
                
                if not tick:
                    continue
                
                current_price = tick.last if tick.last > 0 else (tick.bid + tick.ask) / 2
                
                cache_key = f"allticker_{symbol}"
                cached = self.subscriptions.price_cache.get(cache_key, {})
                
                last_price = cached.get('price', current_price)
                price_change = current_price - last_price if last_price else 0
                price_change_percent = (price_change / last_price * 100) if last_price else 0
                
                tickers.append({
                    'e': '24hrTicker',
                    's': symbol,
                    'c': str(current_price),
                    'p': str(price_change),
                    'P': f"{price_change_percent:.2f}",
                    'b': str(tick.bid),
                    'a': str(tick.ask),
                    'v': str(tick.volume),
                    'E': int(tick.time * 1000),
                })
                
                self.subscriptions.price_cache[cache_key] = {
                    'price': current_price,
                    'bid': tick.bid,
                    'ask': tick.ask,
                    'time': tick.time
                }
            
            if tickers:
                for room in self.subscriptions.all_tickers:
                    self.socketio.emit('allTickers', tickers, room=room)
                    
        except Exception as e:
            logger.debug(f"All tickers error: {e}")
    
    def _stream_klines(self):
        """Stream kline updates"""
        for stream_key, rooms in list(self.subscriptions.kline.items()):
            if not rooms:
                continue
            
            try:
                symbol, interval = stream_key.split('_', 1)
                
                df = mt5_connector.get_klines(symbol, interval, limit=1)
                if df is None or df.empty:
                    continue
                
                row = df.iloc[-1]
                
                cache_key = f"kline_{stream_key}"
                cached = self.subscriptions.price_cache.get(cache_key, {})
                
                if (cached.get('close') != row['close'] or 
                    cached.get('high') != row['high'] or
                    cached.get('low') != row['low']):
                    
                    data = {
                        'e': 'kline',
                        's': symbol,
                        'k': {
                            't': int(row['time']),
                            'T': int(row['time']) + 60000,
                            's': symbol,
                            'i': interval,
                            'o': str(row['open']),
                            'h': str(row['high']),
                            'l': str(row['low']),
                            'c': str(row['close']),
                            'v': str(row['volume']),
                            'x': True,
                        }
                    }
                    
                    for room in rooms:
                        self.socketio.emit('kline', data, room=room)
                    
                    self.subscriptions.price_cache[cache_key] = {
                        'open': row['open'],
                        'high': row['high'],
                        'low': row['low'],
                        'close': row['close'],
                        'time': row['time']
                    }
                    
            except Exception as e:
                logger.debug(f"Kline error {stream_key}: {e}")
    
    def _stream_depth(self):
        """Stream order book depth"""
        for symbol, rooms in list(self.subscriptions.depth.items()):
            if not rooms:
                continue
            
            try:
                tick = mt5.symbol_info_tick(symbol)
                if not tick:
                    continue
                
                cache_key = f"depth_{symbol}"
                cached = self.subscriptions.price_cache.get(cache_key, {})
                
                if cached.get('bid') != tick.bid or cached.get('ask') != tick.ask:
                    symbol_info = mt5.symbol_info(symbol)
                    point = symbol_info.point if symbol_info else 0.00001
                    
                    bids = [[str(tick.bid - i * point), "1.0"] for i in range(20)]
                    asks = [[str(tick.ask + i * point), "1.0"] for i in range(20)]
                    
                    data = {
                        'e': 'depthUpdate',
                        's': symbol,
                        'E': int(tick.time * 1000),
                        'b': bids,
                        'a': asks,
                    }
                    
                    for room in rooms:
                        self.socketio.emit('depth', data, room=room)
                    
                    self.subscriptions.price_cache[cache_key] = {
                        'bid': tick.bid,
                        'ask': tick.ask,
                        'time': tick.time
                    }
                    
            except Exception as e:
                logger.debug(f"Depth error {symbol}: {e}")
