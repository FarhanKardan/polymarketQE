import logging
import time
import asyncio
import threading
from typing import Optional, Dict, Any

import httpx
from py_clob_client.client import ClobClient
from py_clob_client.clob_types import ApiCreds
from dotenv import load_dotenv
import os

# Load environment variables
load_dotenv()

from py_clob_client.exceptions import PolyApiException
from py_clob_client.http_helpers import helpers as http_helpers
from .utils import setup_logger

# --- Patching py-clob-client for stability ---
# Disable HTTP/2 which causes connection resets in some environments
http_helpers._http_client = httpx.Client(http2=False)

# Override User-Agent to avoid potential blocking
_original_overload = http_helpers.overloadHeaders
def _patched_overload(method, headers):
    headers = _original_overload(method, headers)
    headers["User-Agent"] = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    return headers
http_helpers.overloadHeaders = _patched_overload
# ---------------------------------------------

class PolymarketFeeder:
    def __init__(self, api_url: str, market: str, poll_interval: float = 1.0):
        """
        Initializes the Polymarket feeder.

        Args:
            api_url (str): The base URL for the Polymarket CLOB API.
            market (str): The market name or token ID to fetch data for.
            poll_interval (float): implementation of polling interval in seconds.
        """
        self.api_url = api_url
        self.market_input = market
        self.poll_interval = poll_interval
        self.logger = setup_logger("PolymarketFeeder")
        
        self.client: Optional[ClobClient] = None
        self.token_id: Optional[str] = None
        self.running = False

        self._initialize_client()
        self.token_id = self._resolve_market_id()

    def _initialize_client(self):
        """Initializes the CLOB client with optional authentication."""
        try:
            self.logger.info(f"Connecting to Polymarket CLOB at {self.api_url}...")
            
            # Check for credentials
            key = os.getenv("CLOB_API_KEY")
            secret = os.getenv("CLOB_API_SECRET")
            passphrase = os.getenv("CLOB_API_PASSPHRASE")
            funder = os.getenv("CLOB_FUNDER")
            
            if key and secret and passphrase:
                self.logger.info("Found credentials. Initializing Authenticated Client (with API Creds).")
                creds = ApiCreds(api_key=key, api_secret=secret, api_passphrase=passphrase)
                # Note: We are passing 'key=None' because CLOB_API_KEY is an API ID (UUID), not a Private Key.
                # If a private key is needed for signing, it must be provided separately (e.g. CLOB_PRIVATE_KEY).
                self.client = ClobClient(
                    host=self.api_url, 
                    key=None, 
                    creds=creds, 
                    funder=funder,
                    chain_id=137
                )
            else:
                self.logger.info("No credentials found. Initializing Read-Only Client.")
                self.client = ClobClient(host=self.api_url)
                
            self.logger.info("Client initialized successfully.")
        except Exception as e:
            self.logger.error(f"Failed to initialize client: {e}")
            raise e

    def _resolve_market_id(self) -> str:
        """
        Resolves the market name to a token ID.
        If the input looks like a token ID (long hash), returns it directly.
        Otherwise, search markets.
        """
        if (self.market_input.startswith("0x") and len(self.market_input) > 10) or self.market_input.isdigit():
             self.logger.info(f"Assuming input '{self.market_input}' is a Token ID.")
             return self.market_input
        
        self.logger.info(f"Resolving market name: '{self.market_input}'...")
        
        # Naive implementation: Fetch all/sampled markets and search string.
        # Note: In production, we should handle pagination or use a search endpoint if available.
        # 'get_sampling_simplified_markets' or 'get_markets' can be used.
        try:
             # Basic search strategy:
             # 1. Try to fetch simplified markets which might be lighter.
             next_cursor = ""
             found = False
             
             # We limit search to a few pages to avoid indefinitely long startup
             max_pages = 5 
             for _ in range(max_pages):
                 resp = self.client.get_markets(next_cursor=next_cursor)
                 if not resp or 'data' not in resp:
                     break
                 
                 for m in resp['data']:
                     # Check question, condition_id, or description
                     question = m.get('question', '')
                     if self.market_input.lower() in question.lower():
                         # Found a match
                         # We prefer the 'clob_token_ids' or 'condition_id'
                         # Usually token_id is needed for orderbook.
                         # Based on docs, it is oftentimes the 'condition_id' or one of 'tokens'.
                         # Let's inspect the structure dynamically or use the first token.
                         tokens = m.get('tokens', [])
                         if tokens:
                             token_id = tokens[0].get('token_id')
                             self.logger.info(f"Found market: {question} -> Token ID: {token_id}")
                             return token_id
                 
                 next_cursor = resp.get('next_cursor')
                 if not next_cursor or next_cursor == "0":
                     break
            
             self.logger.warning(f"Market '{self.market_input}' not found in first {max_pages} pages.")
             raise ValueError(f"Could not resolve market name: {self.market_input}")

        except Exception as e:
            self.logger.error(f"Error resolving market: {e}")
            raise

    def get_order_book(self) -> Dict[str, Any]:
        """Fetches the order book for the current token."""
        try:
            return self.client.get_order_book(self.token_id)
        except Exception as e:
            self.logger.error(f"Error fetching order book: {e}")
            return {}

    def get_ticker(self) -> Dict[str, Any]:
        """Fetches the ticker/price info."""
        try:
            # mid_price = self.client.get_midpoint(self.token_id) # API might behave differently
            # Using get_price or sampling method might be better.
            # Let's use get_midpoint as requested or get_last_trade_price.
            mid = self.client.get_midpoint(self.token_id)
            last = self.client.get_last_trade_price(self.token_id)
            return {"mid": mid, "last": last}
        except Exception as e:
            self.logger.error(f"Error fetching ticker: {e}")
            return {}

    def stream(self):
        """
        Generator that yields real-time market data.
        """
        self.logger.info(f"Starting data stream for {self.token_id}")
        while self.running:
            try:
                ob = self.get_order_book()
                ticker = self.get_ticker()
                current_time = time.time()
                
                current_time = time.time()
            
            # Extract Bids/Asks
                if isinstance(ob, dict):
                    bids = ob.get('bids', [])
                    asks = ob.get('asks', [])
                else:
                    bids = getattr(ob, 'bids', [])
                    asks = getattr(ob, 'asks', [])

                best_bid = bids[0] if bids else None
                best_ask = asks[0] if asks else None
                
                # Normalize prices for best bid/ask
                # Notes: OrderSummary might have 'price' as string or be an object
                def get_price(o):
                    if not o: return None
                    if hasattr(o, 'price'): return o.price
                    if isinstance(o, dict): return o.get('price')
                    return o

                bid_price = get_price(best_bid)
                ask_price = get_price(best_ask)
                
                mid = ticker.get('mid')
                last = ticker.get('last')
                
                # --- Combined Snapshot ---
                # Yield a single consolidated snapshot per poll
                # We convert any complex objects to simple dicts for the consumer
                
                # Extract scalar values for tick data
                mid_val = mid.get('mid') if isinstance(mid, dict) else mid
                last_val = last.get('price') if isinstance(last, dict) else last
                last_side = last.get('side') if isinstance(last, dict) else None

                snapshot = {
                    "timestamp": current_time,
                    "orderbook": {
                        "bids": [{"price": b.price, "size": b.size} if not isinstance(b, (dict, list)) else b for b in bids],
                        "asks": [{"price": a.price, "size": a.size} if not isinstance(a, (dict, list)) else a for a in asks],
                        "hash": getattr(ob, "hash", "") if not isinstance(ob, dict) else ob.get("hash", "")
                    },
                    "tick": {
                        "mid_price": mid_val,
                        "last_price": last_val,
                        "last_trade_side": last_side, 
                        "best_bid": bid_price,
                        "best_ask": ask_price,
                        "spread": (float(ask_price) - float(bid_price)) if (bid_price is not None and ask_price is not None) else None
                    }
                }
                yield snapshot
                
                time.sleep(self.poll_interval)
            except Exception as e:
                self.logger.error(f"Stream error: {e}")
                time.sleep(self.poll_interval)

    def _poll_loop(self):
        """Legacy polling loop using the stream."""
        for data in self.stream():
            self.logger.info(
                f"Best Bid: {data['best_bid']} | Best Ask: {data['best_ask']}"
            )
            if not self.running:
                break

    def run(self):
        """Entry point to start the feeder."""
        self.token_id = self._resolve_market_id()
        if not self.token_id:
            self.logger.error("No token ID resolved. Exiting.")
            return

        # Check for WebSocket support (Optional / Placeholder)
        # self.logger.info("Checking for WebSocket support... (Fallback to REST)")
        
        self.running = True
        try:
            self._poll_loop()
        except KeyboardInterrupt:
             self.logger.info("Stopping...")
        finally:
             self.running = False

if __name__ == "__main__":
    # Example Usage
    feeder = PolymarketFeeder(api_url="https://clob.polymarket.com", market="Will Trump win")
    feeder.run()
