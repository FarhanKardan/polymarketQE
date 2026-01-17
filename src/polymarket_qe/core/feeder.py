import time
from typing import Optional, Dict, Any

from py_clob_client.client import ClobClient
from py_clob_client.clob_types import ApiCreds
from ..utils.logging import setup_logger

class PolymarketFeeder:
    def __init__(self, api_url: str, config=None):
        self.api_url = api_url
        self.logger = setup_logger("PolymarketFeeder")
        self.client: Optional[ClobClient] = None
        self._initialize_client(config)
        self.running = False

    def _initialize_client(self, config):
        try:
            if config and all([config.clob_api_key, config.clob_api_secret, config.clob_api_passphrase]):
                self.logger.info("Initializing Authenticated CLOB Client.")
                creds = ApiCreds(
                    api_key=config.clob_api_key, 
                    api_secret=config.clob_api_secret, 
                    api_passphrase=config.clob_api_passphrase
                )
                self.client = ClobClient(host=self.api_url, key=None, creds=creds, funder=config.clob_funder, chain_id=137)
            else:
                self.logger.info("Initializing Read-Only CLOB Client.")
                self.client = ClobClient(host=self.api_url)
        except Exception as e:
            self.logger.error(f"Failed to initialize CLOB client: {e}")
            raise

    def get_order_book(self, token_id: str) -> Dict[str, Any]:
        try:
            return self.client.get_order_book(token_id)
        except Exception as e:
            self.logger.error(f"Error fetching order book for {token_id}: {e}")
            return {}

    def get_ticker(self, token_id: str) -> Dict[str, Any]:
        try:
            mid = self.client.get_midpoint(token_id)
            last = self.client.get_last_trade_price(token_id)
            return {"mid": mid, "last": last}
        except Exception as e:
            self.logger.error(f"Error fetching ticker for {token_id}: {e}")
            return {}

    def get_snapshot(self, token_id: str) -> Dict[str, Any]:
        """Captures a consolidated snapshot for a token."""
        ob = self.get_order_book(token_id)
        ticker = self.get_ticker(token_id)
        ts = time.time()

        # Normalize price extraction
        def _gp(o):
            if not o: return None
            if hasattr(o, 'price'): return o.price
            if isinstance(o, dict): return o.get('price')
            return o

        bids = ob.get('bids', []) if isinstance(ob, dict) else getattr(ob, 'bids', [])
        asks = ob.get('asks', []) if isinstance(ob, dict) else getattr(ob, 'asks', [])
        
        bid_p = _gp(bids[0]) if bids else None
        ask_p = _gp(asks[0]) if asks else None
        
        mid = ticker.get('mid')
        last = ticker.get('last')
        mid_val = mid.get('mid') if isinstance(mid, dict) else mid
        last_val = last.get('price') if isinstance(last, dict) else last

        return {
            "timestamp": ts,
            "orderbook": {
                "bids": [{"price": b.price, "size": b.size} if hasattr(b, 'price') else b for b in bids],
                "asks": [{"price": a.price, "size": a.size} if hasattr(a, 'price') else a for a in asks],
                "hash": ob.get("hash", "") if isinstance(ob, dict) else getattr(ob, "hash", "")
            },
            "tick": {
                "mid_price": mid_val,
                "last_price": last_val,
                "best_bid": bid_p,
                "best_ask": ask_p,
                "spread": (float(ask_p) - float(bid_p)) if (bid_p and ask_p) else None
            }
        }

    def subscribe_market_data(self, token_id: str, interval: float = 2.0):
        """Generator yielding consolidated snapshots."""
        self.running = True
        while self.running:
            try:
                yield self.get_snapshot(token_id)
                time.sleep(interval)
            except Exception as e:
                self.logger.error(f"Subscription error: {e}")
                time.sleep(interval)
