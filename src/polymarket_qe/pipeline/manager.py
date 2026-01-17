import time
from datetime import datetime, timezone
from typing import Optional

from ..core.scanner import BTC15MinMarketScanner
from ..core.feeder import PolymarketFeeder
from ..utils.logging import setup_logger
from ..utils.config import Config
from .writer import DataWriter

class PipelineManager:
    def __init__(self, config: Config, mode: str = "rolling"):
        self.config = config
        self.mode = mode
        self.logger = setup_logger("PipelineManager")
        self.scanner = BTC15MinMarketScanner()
        self.feeder = PolymarketFeeder(config.api_url, config=config)
        self.writer = DataWriter(self.logger)
        self.running = True

    def run(self):
        self.logger.info(f"Starting pipeline in mode: {self.mode}")
        
        while self.running:
            try:
                # 1. Discover market
                market = self._discover_market()
                if not market:
                    self.logger.warning("No suitable market found. Retrying in 30s...")
                    time.sleep(30)
                    continue

                # 2. Get target token (assume 'UP' for this project)
                up_token = next((t for t in market.tokens if t.name == "UP"), None)
                if not up_token:
                    self.logger.error(f"Up token not found for market {market.market_id}. Skipping.")
                    time.sleep(10)
                    continue

                # 3. Handle scheduling
                self._wait_for_market_start(market)

                # 4. Stream data
                self._stream_market_data(market, up_token.token_id)

                # 5. Check if we should continue
                if self.mode != "rolling":
                    self.logger.info(f"Completed one-time capture for mode: {self.mode}")
                    self.running = False
                    break

            except Exception as e:
                self.logger.error(f"Pipeline manager error: {e}")
                time.sleep(10)

    def _discover_market(self):
        if self.mode == "last-closed":
            return self.scanner.find_last_market(closed=True)
        elif self.mode == "current":
            return self.scanner.find_last_market(closed=False)
        return self.scanner.find_active_market()

    def _wait_for_market_start(self, market):
        now_ts = time.time()
        start_ts = market.start_time.timestamp()
        if now_ts < start_ts:
            wait_secs = start_ts - now_ts
            self.logger.info(f"Waiting {wait_secs:.2f}s for market to start: {market.title}")
            if wait_secs > 1:
                time.sleep(wait_secs)

    def _stream_market_data(self, market, token_id):
        tick_file, ob_file = self.writer.get_filenames(market)
        self.writer.init_files(tick_file, ob_file, self.config.csv_columns)
        
        self.logger.info(f"Started streaming data for {market.title} to {tick_file}")
        
        for snapshot in self.feeder.subscribe_market_data(token_id, self.config.poll_interval_seconds):
            self.writer.write_snapshot(tick_file, ob_file, market, token_id, snapshot)
            
            # Check for expiry
            if datetime.now(timezone.utc) >= market.end_time:
                self.logger.info(f"Market expired: {market.title}. Rolling over...")
                break
            
            if not self.running:
                break
