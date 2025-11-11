"""
Binance Futures API Adapter - Chuyển đổi dữ liệu MT5 sang format Binance
"""
from typing import List, Dict, Optional
import logging
from mt5_connector import mt5_connector
import config

logger = logging.getLogger(__name__)


class BinanceAdapter:
    """Adapter chuyển đổi dữ liệu MT5 sang format Binance Futures API"""
    
    @staticmethod
    def format_kline(df_row) -> List:
        """
        Chuyển đổi 1 row DataFrame sang format Binance kline
        Format: [
            open_time, open, high, low, close, volume,
            close_time, quote_volume, trades, taker_buy_base, taker_buy_quote, ignore
        ]
        """
        return [
            int(df_row['time']),
            str(df_row['open']),
            str(df_row['high']),
            str(df_row['low']),
            str(df_row['close']),
            str(df_row['volume']),
            int(df_row['time']) + 60000,  # close_time (estimate)
            str(df_row['volume'] * df_row['close']),  # quote_volume
            0,  # number of trades
            "0",  # taker_buy_base_volume
            "0",  # taker_buy_quote_volume
            "0"   # ignore
        ]
    
    @staticmethod
    def get_klines(symbol: str, interval: str = "1m", limit: int = 500,
                   start_time: Optional[int] = None, end_time: Optional[int] = None) -> List[List]:
        """
        Lấy klines theo format Binance
        
        GET /fapi/v1/klines
        """
        try:
            limit = min(limit, config.MAX_LIMIT)
            
            df = mt5_connector.get_klines(symbol, interval, limit, start_time, end_time)
            if df is None or df.empty:
                return []
            
            klines = []
            for _, row in df.iterrows():
                klines.append(BinanceAdapter.format_kline(row))
            
            return klines
            
        except Exception as e:
            logger.error(f"Error in get_klines: {e}")
            return []
    
    @staticmethod
    def get_exchange_info() -> Dict:
        """
        Lấy thông tin exchange
        
        GET /fapi/v1/exchangeInfo
        """
        try:
            symbols = mt5_connector.get_symbols()
            
            symbols_info = []
            for symbol in symbols[:100]:  # Giới hạn để tránh quá tải
                info = mt5_connector.get_symbol_info(symbol)
                if info:
                    symbols_info.append({
                        "symbol": symbol,
                        "pair": symbol,
                        "contractType": "PERPETUAL",
                        "status": "TRADING",
                        "baseAsset": symbol.replace("USD", "").replace("USDT", ""),
                        "quoteAsset": "USDT",
                        "pricePrecision": info["digits"],
                        "quantityPrecision": 3,
                        "filters": []
                    })
            
            return {
                "timezone": "UTC",
                "serverTime": mt5_connector.get_latest_price(symbols[0])["time"] if symbols else 0,
                "symbols": symbols_info
            }
            
        except Exception as e:
            logger.error(f"Error in get_exchange_info: {e}")
            return {"symbols": []}
    
    @staticmethod
    def get_ticker_price(symbol: Optional[str] = None) -> Dict | List[Dict]:
        """
        Lấy giá ticker
        
        GET /fapi/v1/ticker/price
        """
        try:
            if symbol:
                price_data = mt5_connector.get_latest_price(symbol)
                if price_data:
                    return {
                        "symbol": symbol,
                        "price": price_data["price"],
                        "time": price_data["time"]
                    }
                return {}
            else:
                # Lấy tất cả symbols
                symbols = mt5_connector.get_symbols()
                result = []
                for sym in symbols:
                    price_data = mt5_connector.get_latest_price(sym)
                    if price_data:
                        result.append({
                            "symbol": sym,
                            "price": price_data["price"],
                            "time": price_data["time"]
                        })
                return result
                
        except Exception as e:
            logger.error(f"Error in get_ticker_price: {e}")
            return {} if symbol else []

    @staticmethod
    def get_ticker_24h(symbol: Optional[str] = None) -> Dict | List[Dict]:
        """
        Lấy thống kê 24h
        
        GET /fapi/v1/ticker/24hr
        """
        try:
            if symbol:
                ticker_data = mt5_connector.get_24h_ticker(symbol)
                if ticker_data:
                    return ticker_data
                return {}
            else:
                # Lấy tất cả symbols
                symbols = mt5_connector.get_symbols()
                result = []
                for sym in symbols:
                    ticker_data = mt5_connector.get_24h_ticker(sym)
                    if ticker_data:
                        result.append(ticker_data)
                return result
                
        except Exception as e:
            logger.error(f"Error in get_ticker_24h: {e}")
            return {} if symbol else []
    
    @staticmethod
    def get_depth(symbol: str, limit: int = 100) -> Dict:
        """
        Lấy order book depth (mock data vì MT5 không cung cấp)
        
        GET /fapi/v1/depth
        """
        try:
            price_data = mt5_connector.get_latest_price(symbol)
            if not price_data:
                return {"bids": [], "asks": []}
            
            # Mock order book dựa trên bid/ask
            bid = float(price_data["bid"])
            ask = float(price_data["ask"])
            
            bids = []
            asks = []
            
            # Tạo mock data
            for i in range(min(limit, 20)):
                bids.append([str(bid - i * 0.01), "1.0"])
                asks.append([str(ask + i * 0.01), "1.0"])
            
            return {
                "lastUpdateId": price_data["time"],
                "bids": bids,
                "asks": asks
            }
            
        except Exception as e:
            logger.error(f"Error in get_depth: {e}")
            return {"bids": [], "asks": []}
    
    @staticmethod
    def get_agg_trades(symbol: str, limit: int = 500,
                       start_time: Optional[int] = None, end_time: Optional[int] = None) -> List[Dict]:
        """
        Lấy aggregate trades (mock data)
        
        GET /fapi/v1/aggTrades
        """
        # MT5 không cung cấp trade history chi tiết, trả về empty
        return []
    
    @staticmethod
    def get_funding_rate(symbol: Optional[str] = None, limit: int = 100) -> List[Dict]:
        """
        Lấy funding rate history (mock data - MT5 không có futures)
        
        GET /fapi/v1/fundingRate
        """
        return []
    
    @staticmethod
    def get_open_interest(symbol: str) -> Dict:
        """
        Lấy open interest (mock data - MT5 không có)
        
        GET /fapi/v1/openInterest
        """
        return {
            "symbol": symbol,
            "openInterest": "0",
            "time": 0
        }
    
    @staticmethod
    def ping() -> Dict:
        """
        Ping server
        
        GET /fapi/v1/ping
        """
        return {}
    
    @staticmethod
    def get_server_time() -> Dict:
        """
        Lấy server time
        
        GET /fapi/v1/time
        """
        symbols = mt5_connector.get_symbols()
        if symbols:
            price_data = mt5_connector.get_latest_price(symbols[0])
            if price_data:
                return {"serverTime": price_data["time"]}
        
        from datetime import datetime
        return {"serverTime": int(datetime.now().timestamp() * 1000)}
