"""
MetaTrader5 Connector - Kết nối và lấy dữ liệu từ MT5
"""
import MetaTrader5 as mt5
from datetime import datetime, timedelta
import pandas as pd
import logging
from typing import Optional, List, Dict
import config

logger = logging.getLogger(__name__)


class MT5Connector:
    def __init__(self):
        self.initialized = False
        self.connected = False
        
    def initialize(self) -> bool:
        """Khởi tạo kết nối MT5"""
        try:
            # Thử initialize MT5
            if config.MT5_PATH:
                if not mt5.initialize(path=config.MT5_PATH):
                    error = mt5.last_error()
                    logger.warning(f"MT5 initialize with path failed: {error}")
                    # Thử không dùng path
                    if not mt5.initialize():
                        logger.error(f"MT5 initialize failed: {mt5.last_error()}")
                        return False
            else:
                if not mt5.initialize():
                    error = mt5.last_error()
                    logger.error(f"MT5 initialize failed: {error}")
                    
                    # Nếu lỗi authorization, hướng dẫn user
                    if error[0] == -6:
                        logger.error("=" * 60)
                        logger.error("HƯỚNG DẪN SỬA LỖI:")
                        logger.error("1. Mở MetaTrader 5")
                        logger.error("2. Đăng nhập vào tài khoản của bạn")
                        logger.error("3. Vào Tools -> Options -> Expert Advisors")
                        logger.error("4. Bật 'Allow automated trading'")
                        logger.error("5. Bật 'Allow DLL imports'")
                        logger.error("6. Chạy lại server")
                        logger.error("=" * 60)
                    
                    return False
            
            self.initialized = True
            
            # Kiểm tra account info
            account_info = mt5.account_info()
            if account_info is None:
                logger.warning("Cannot get account info - MT5 may not be logged in")
                logger.warning("Server will start but may have limited functionality")
            else:
                logger.info(f"MT5 Account: {account_info.login} - {account_info.server}")
            
            # Login nếu có thông tin (optional)
            if config.MT5_LOGIN:
                if not mt5.login(config.MT5_LOGIN, config.MT5_PASSWORD, config.MT5_SERVER):
                    logger.error(f"MT5 login failed: {mt5.last_error()}")
                    return False
                logger.info(f"Logged in to account: {config.MT5_LOGIN}")
            
            self.connected = True
            logger.info("MT5 connected successfully")
            
            # Test lấy symbols
            test_symbols = mt5.symbols_total()
            logger.info(f"Available symbols: {test_symbols}")
            
            return True
            
        except Exception as e:
            logger.error(f"MT5 initialization error: {e}")
            return False
    
    def shutdown(self):
        """Đóng kết nối MT5"""
        if self.initialized:
            mt5.shutdown()
            self.initialized = False
            self.connected = False
            logger.info("MT5 connection closed")
    
    def get_symbols(self) -> List[str]:
        """Lấy danh sách symbols"""
        try:
            symbols = mt5.symbols_get()
            if symbols is None:
                return []
            return [s.name for s in symbols if s.visible]
        except Exception as e:
            logger.error(f"Error getting symbols: {e}")
            return []
    
    def get_symbol_info(self, symbol: str) -> Optional[Dict]:
        """Lấy thông tin symbol"""
        try:
            info = mt5.symbol_info(symbol)
            if info is None:
                return None
            
            return {
                "name": info.name,
                "description": info.description,
                "digits": info.digits,
                "point": info.point,
                "trade_contract_size": info.trade_contract_size,
                "volume_min": info.volume_min,
                "volume_max": info.volume_max,
                "volume_step": info.volume_step,
            }
        except Exception as e:
            logger.error(f"Error getting symbol info: {e}")
            return None

    def _get_mt5_timeframe(self, interval: str) -> Optional[int]:
        """Chuyển đổi interval string sang MT5 timeframe"""
        timeframe_map = {
            "1m": mt5.TIMEFRAME_M1,
            "3m": mt5.TIMEFRAME_M3,
            "5m": mt5.TIMEFRAME_M5,
            "15m": mt5.TIMEFRAME_M15,
            "30m": mt5.TIMEFRAME_M30,
            "1h": mt5.TIMEFRAME_H1,
            "2h": mt5.TIMEFRAME_H2,
            "4h": mt5.TIMEFRAME_H4,
            "6h": mt5.TIMEFRAME_H6,
            "8h": mt5.TIMEFRAME_H8,
            "12h": mt5.TIMEFRAME_H12,
            "1d": mt5.TIMEFRAME_D1,
            "1w": mt5.TIMEFRAME_W1,
            "1M": mt5.TIMEFRAME_MN1,
        }
        return timeframe_map.get(interval)
    
    def get_klines(self, symbol: str, interval: str, limit: int = 500, 
                   start_time: Optional[int] = None, end_time: Optional[int] = None) -> Optional[pd.DataFrame]:
        """
        Lấy dữ liệu OHLCV từ MT5
        
        Args:
            symbol: Tên symbol
            interval: Khung thời gian (1m, 5m, 1h, 1d, etc.)
            limit: Số lượng nến
            start_time: Timestamp bắt đầu (milliseconds)
            end_time: Timestamp kết thúc (milliseconds)
        
        Returns:
            DataFrame với columns: time, open, high, low, close, volume
        """
        try:
            timeframe = self._get_mt5_timeframe(interval)
            if timeframe is None:
                logger.error(f"Invalid interval: {interval}")
                return None
            
            # Xác định thời gian
            if end_time:
                date_to = datetime.fromtimestamp(end_time / 1000)
            else:
                date_to = datetime.now()
            
            if start_time:
                date_from = datetime.fromtimestamp(start_time / 1000)
                rates = mt5.copy_rates_range(symbol, timeframe, date_from, date_to)
            else:
                rates = mt5.copy_rates_from(symbol, timeframe, date_to, limit)
            
            if rates is None or len(rates) == 0:
                logger.warning(f"No data for {symbol} {interval}")
                return None
            
            # Chuyển đổi sang DataFrame
            df = pd.DataFrame(rates)
            df['time'] = df['time'] * 1000  # Convert to milliseconds
            df = df[['time', 'open', 'high', 'low', 'close', 'tick_volume']]
            df.rename(columns={'tick_volume': 'volume'}, inplace=True)
            
            return df
            
        except Exception as e:
            logger.error(f"Error getting klines: {e}")
            return None
    
    def get_latest_price(self, symbol: str) -> Optional[Dict]:
        """Lấy giá hiện tại của symbol"""
        try:
            tick = mt5.symbol_info_tick(symbol)
            if tick is None:
                return None
            
            return {
                "symbol": symbol,
                "price": str(tick.last),
                "bid": str(tick.bid),
                "ask": str(tick.ask),
                "time": tick.time * 1000,
            }
        except Exception as e:
            logger.error(f"Error getting latest price: {e}")
            return None
    
    def get_24h_ticker(self, symbol: str) -> Optional[Dict]:
        """Lấy thống kê 24h của symbol"""
        try:
            # Lấy dữ liệu 24h
            date_to = datetime.now()
            date_from = date_to - timedelta(hours=24)
            
            rates = mt5.copy_rates_range(symbol, mt5.TIMEFRAME_M1, date_from, date_to)
            if rates is None or len(rates) == 0:
                return None
            
            df = pd.DataFrame(rates)
            
            # Tính toán các chỉ số
            open_price = df['open'].iloc[0]
            close_price = df['close'].iloc[-1]
            high_price = df['high'].max()
            low_price = df['low'].min()
            volume = df['tick_volume'].sum()
            
            price_change = close_price - open_price
            price_change_percent = (price_change / open_price) * 100
            
            return {
                "symbol": symbol,
                "priceChange": str(price_change),
                "priceChangePercent": str(price_change_percent),
                "lastPrice": str(close_price),
                "openPrice": str(open_price),
                "highPrice": str(high_price),
                "lowPrice": str(low_price),
                "volume": str(volume),
                "count": len(df),
            }
        except Exception as e:
            logger.error(f"Error getting 24h ticker: {e}")
            return None


# Global instance
mt5_connector = MT5Connector()
