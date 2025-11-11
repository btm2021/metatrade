"""
WebSocket Events - Xử lý các events từ client
"""
import logging
from flask import request
from flask_socketio import join_room, leave_room
import time

# Setup logger with same format as server
logger = logging.getLogger(__name__)


class WebSocketEvents:
    """Xử lý WebSocket events"""
    
    def __init__(self, socketio, subscriptions, streamer):
        self.socketio = socketio
        self.subscriptions = subscriptions
        self.streamer = streamer
        self._register_handlers()
    
    def _register_handlers(self):
        """Đăng ký các event handlers"""
        self.socketio.on_event('connect', self.handle_connect)
        self.socketio.on_event('disconnect', self.handle_disconnect)
        self.socketio.on_event('subscribe', self.handle_subscribe)
        self.socketio.on_event('unsubscribe', self.handle_unsubscribe)
    
    def handle_connect(self):
        """Client connected"""
        try:
            sid = request.sid if hasattr(request, 'sid') else 'unknown'
            logger.info(f"🔌 Client connected: {sid[:8]}...")
            
            self.socketio.emit('connected', {
                'status': 'connected',
                'sid': sid,
                'serverTime': int(time.time() * 1000)
            }, to=sid)
            
            if not self.streamer.running:
                self.streamer.start()
                
        except Exception as e:
            logger.error(f"❌ Connect error: {e}", exc_info=True)
    
    def handle_disconnect(self):
        """Client disconnected"""
        try:
            sid = request.sid if hasattr(request, 'sid') else None
            if sid:
                logger.info(f"🔌 Client disconnected: {sid[:8]}...")
                self.subscriptions.clear_client(sid)
            else:
                logger.warning("⚠️  Disconnect without valid sid")
        except Exception as e:
            logger.error(f"❌ Disconnect error: {e}", exc_info=True)
    
    def handle_subscribe(self, data):
        """Subscribe to streams"""
        try:
            sid = request.sid if hasattr(request, 'sid') else None
            if not sid:
                logger.error("❌ Subscribe without valid sid")
                return
            
            method = data.get('method', '').upper()
            params = data.get('params', [])
            msg_id = data.get('id', 1)
            
            logger.info(f"📡 Subscribe [{sid[:8]}...] → {', '.join(params)}")
            
            if method != 'SUBSCRIBE':
                logger.warning(f"⚠️  Invalid method: {method}")
                self.socketio.emit('error', {'error': 'Invalid method', 'id': msg_id}, to=sid)
                return
            
            if not params:
                self.socketio.emit('error', {'error': 'No params provided', 'id': msg_id}, to=sid)
                return
            
            subscribed_streams = []
            
            for stream in params:
                if self._subscribe_stream(stream):
                    subscribed_streams.append(stream)
            
            self.socketio.emit('subscribed', {
                'result': None,
                'id': msg_id,
                'streams': subscribed_streams
            }, to=sid)
            
            logger.info(f"✓ Subscribed {len(subscribed_streams)} stream(s)")
            
        except Exception as e:
            logger.error(f"❌ Subscribe error: {e}", exc_info=True)
            sid = request.sid if hasattr(request, 'sid') else None
            if sid:
                self.socketio.emit('error', {'error': str(e), 'id': data.get('id', 1)}, to=sid)
    
    def handle_unsubscribe(self, data):
        """Unsubscribe from streams"""
        try:
            sid = request.sid if hasattr(request, 'sid') else None
            if not sid:
                logger.error("❌ Unsubscribe without valid sid")
                return
            
            method = data.get('method', '').upper()
            params = data.get('params', [])
            msg_id = data.get('id', 1)
            
            logger.info(f"🚫 Unsubscribe [{sid[:8]}...] → {', '.join(params)}")
            
            if method != 'UNSUBSCRIBE':
                self.socketio.emit('error', {'error': 'Invalid method', 'id': msg_id}, to=sid)
                return
            
            unsubscribed_streams = []
            
            for stream in params:
                if self._unsubscribe_stream(stream):
                    unsubscribed_streams.append(stream)
            
            self.socketio.emit('unsubscribed', {
                'result': None,
                'id': msg_id,
                'streams': unsubscribed_streams
            }, to=sid)
            
            logger.info(f"✓ Unsubscribed {len(unsubscribed_streams)} stream(s)")
            
        except Exception as e:
            logger.error(f"❌ Unsubscribe error: {e}", exc_info=True)
            sid = request.sid if hasattr(request, 'sid') else None
            if sid:
                self.socketio.emit('error', {'error': str(e), 'id': data.get('id', 1)}, to=sid)
    
    def _subscribe_stream(self, stream: str) -> bool:
        """Subscribe to a specific stream"""
        try:
            sid = request.sid if hasattr(request, 'sid') else None
            if not sid:
                logger.error("Subscribe without valid sid")
                return False
            
            if stream.startswith('!'):
                room_name = f'allTickers_{sid}'
                self.subscriptions.all_tickers.add(room_name)
                join_room(room_name)
                return True
            
            parts = stream.lower().split('@')
            if len(parts) != 2:
                logger.warning(f"⚠️  Invalid format: {stream}")
                return False
            
            symbol = parts[0].upper()
            stream_type = parts[1]
            
            if stream_type == 'ticker':
                room_name = f'ticker_{symbol}_{sid}'
                if symbol not in self.subscriptions.ticker:
                    self.subscriptions.ticker[symbol] = set()
                self.subscriptions.ticker[symbol].add(room_name)
                join_room(room_name)
                return True
                
            elif stream_type.startswith('kline_'):
                interval = stream_type.replace('kline_', '')
                stream_key = f"{symbol}_{interval}"
                room_name = f'kline_{stream_key}_{sid}'
                
                if stream_key not in self.subscriptions.kline:
                    self.subscriptions.kline[stream_key] = set()
                self.subscriptions.kline[stream_key].add(room_name)
                join_room(room_name)
                return True
                
            elif stream_type == 'depth' or stream_type.startswith('depth'):
                room_name = f'depth_{symbol}_{sid}'
                if symbol not in self.subscriptions.depth:
                    self.subscriptions.depth[symbol] = set()
                self.subscriptions.depth[symbol].add(room_name)
                join_room(room_name)
                return True
            
            else:
                logger.warning(f"⚠️  Unknown type: {stream_type}")
                return False
                
        except Exception as e:
            logger.error(f"Error subscribing to {stream}: {e}")
            return False
    
    def _unsubscribe_stream(self, stream: str) -> bool:
        """Unsubscribe from a specific stream"""
        try:
            sid = request.sid if hasattr(request, 'sid') else None
            if not sid:
                return False
            
            if stream.startswith('!'):
                room_name = f'allTickers_{sid}'
                self.subscriptions.all_tickers.discard(room_name)
                leave_room(room_name)
                return True
            
            parts = stream.lower().split('@')
            if len(parts) != 2:
                return False
            
            symbol = parts[0].upper()
            stream_type = parts[1]
            
            if stream_type == 'ticker':
                room_name = f'ticker_{symbol}_{sid}'
                if symbol in self.subscriptions.ticker:
                    self.subscriptions.ticker[symbol].discard(room_name)
                    if not self.subscriptions.ticker[symbol]:
                        del self.subscriptions.ticker[symbol]
                leave_room(room_name)
                return True
                
            elif stream_type.startswith('kline_'):
                interval = stream_type.replace('kline_', '')
                stream_key = f"{symbol}_{interval}"
                room_name = f'kline_{stream_key}_{sid}'
                
                if stream_key in self.subscriptions.kline:
                    self.subscriptions.kline[stream_key].discard(room_name)
                    if not self.subscriptions.kline[stream_key]:
                        del self.subscriptions.kline[stream_key]
                leave_room(room_name)
                return True
                
            elif stream_type == 'depth' or stream_type.startswith('depth'):
                room_name = f'depth_{symbol}_{sid}'
                if symbol in self.subscriptions.depth:
                    self.subscriptions.depth[symbol].discard(room_name)
                    if not self.subscriptions.depth[symbol]:
                        del self.subscriptions.depth[symbol]
                leave_room(room_name)
                return True
            
            return False
            
        except Exception as e:
            logger.error(f"Error unsubscribing from {stream}: {e}")
            return False
