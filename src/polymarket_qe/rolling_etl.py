import time
import csv
import os
import json
from datetime import datetime, timezone
from dateutil import parser
from typing import Optional

from .feeder import PolymarketFeeder
from .utils import setup_logger

class RollingETL:
    def __init__(self, config_file: str = "config.json", mode: str = "rolling"):
        with open(config_file, 'r') as f:
            self.config = json.load(f)
            
        self.logger = setup_logger("RollingETL")
        from .scanner import BTC15MinMarketScanner
        self.scanner = BTC15MinMarketScanner()
        self.current_event = None
        self.feeder: Optional[PolymarketFeeder] = None
        self.running = True
        self.mode = mode # 'rolling', 'last-closed', 'current'

    def _get_filenames(self, market):
        """Generates filenames based on market schedule."""
        # market is a scanner.Market object
        start_ts = market.start_time
        end_ts = market.end_time
        
        # Format for filename: btc_updown_YYYY-MM-DD_HH-MM_to_HH-MM
        date_str = start_ts.strftime("%Y-%m-%d")
        start_time = start_ts.strftime("%H-%M")
        end_time = end_ts.strftime("%H-%M")
        
        base = f"btc_updown_{date_str}_{start_time}_to_{end_time}"
        return f"{base}_ticks.csv", f"{base}_orderbook.csv"

    def run(self):
        self.logger.info("Starting Rolling ETL Manager...")
        
        while self.running:
            try:
                # 1. Discover active/last market
                self.logger.info(f"Scanning for market in mode: {self.mode}...")
                if self.mode == "last-closed":
                    market = self.scanner.find_last_market(closed=True)
                elif self.mode == "current":
                    market = self.scanner.find_last_market(closed=False)
                else: # Default: rolling
                    market = self.scanner.find_active_market()
                
                if not market:
                    self.logger.warning(f"No market found in mode {self.mode}. Retrying in 30s...")
                    time.sleep(30)
                    continue
                
                # Check if we already processed this one or if it's new
                title = market.title
                self.logger.info(f"Found Market: {title} ({market.question})")
                
                # 2. Extract UP token
                up_token = next((t for t in market.tokens if t.name == "UP"), None)
                
                if not up_token:
                    self.logger.error("Could not find UP token in market. Skipping...")
                    time.sleep(10)
                    continue
                    
                token_id = up_token.token_id
                self.logger.info(f"Target Token ID: {token_id}")

                # 3. Setup Files
                tick_file, ob_file = self._get_filenames(market)
                self._init_files(tick_file, ob_file, market.question, token_id)
                
                # 4. Start Feeder
                self.feeder = PolymarketFeeder(self.config['api_url'], token_id, self.config.get('poll_interval_seconds', 2.0))
                self.feeder.running = True
                stream = self.feeder.stream()
                
                # 5. Wait for start if needed
                now_ts = time.time()
                start_timestamp = market.start_time.timestamp()
                
                if now_ts < start_timestamp:
                    wait_secs = start_timestamp - now_ts
                    self.logger.info(f"Market starts in {wait_secs:.2f}s. Waiting...")
                    if wait_secs > 2: # Don't sleep for tiny jitters
                        time.sleep(wait_secs)

                # 6. Stream Loop
                end_timestamp = market.end_time.timestamp()
                
                self.logger.info(f"Streaming data to {tick_file} and {ob_file} until {market.end_time}...")
                
                with open(tick_file, 'a', newline='') as f_tick, open(ob_file, 'a', newline='') as f_ob:
                    tick_writer = csv.writer(f_tick)
                    ob_writer = csv.writer(f_ob)
                    
                    for snapshot in stream:
                        ts = snapshot.get("timestamp", time.time())
                        ob = snapshot.get("orderbook", {})
                        tick = snapshot.get("tick", {})
                        
                        # 1. Write Tick Data
                        dt_str = datetime.fromtimestamp(ts, tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
                        tick_writer.writerow([
                            dt_str,
                            market.question,
                            token_id,
                            tick.get('best_bid'),
                            tick.get('best_ask'),
                            tick.get('mid_price'),
                            tick.get('last_price')
                        ])
                        f_tick.flush()

                        # 2. Write Orderbook Hash/Summary if desired or full JSON
                        ob_writer.writerow([
                            dt_str,
                            market.question,
                            json.dumps(ob.get('bids', [])[:5]), # Top 5 bids
                            json.dumps(ob.get('asks', [])[:5]), # Top 5 asks
                            ob.get('hash')
                        ])
                        f_ob.flush()

                        # 3. Check for rollover
                        now = datetime.now(timezone.utc)
                        if now >= market.end_time:
                            print(f"Market expired at {market.end_time}. Rolling over...")
                            self.feeder.running = False
                            break
                
                self.feeder.running = False
                self.logger.info("Rollover sequence initiated...")
                
                if self.mode != "rolling":
                    self.logger.info(f"One-time capture completed for mode: {self.mode}. Exiting.")
                    self.running = False
                    break
                    
                time.sleep(1) # Brief pause before next scan
                
            except Exception as e:
                self.logger.error(f"Manager Loop Error: {e}")
                time.sleep(5)
                
    def _init_files(self, tick_file, ob_file, slug, token_id):
        # Initialize headers if files don't exist
        if not os.path.exists(tick_file):
            with open(tick_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "market_question", "token_id", "best_bid", "best_ask", "mid_price", "last_price"])
                
        if not os.path.exists(ob_file):
            with open(ob_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "market_question", "token_id", "top_bids", "top_asks", "ob_hash"])
