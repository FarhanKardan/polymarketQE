import csv
import json
import os
import time
from datetime import datetime, timezone
from typing import Dict, Any
from .feeder import PolymarketFeeder
from .utils import setup_logger

class MarketETL:
    def __init__(self, config_path="config.json"):
        self.logger = setup_logger("MarketETL")
        self.config = self._load_config(config_path)
        self.feeder = PolymarketFeeder(
            api_url=self.config.get("api_url"),
            market=self.config.get("market_token_id"), # Using Token ID from config
            poll_interval=self.config.get("poll_interval_seconds", 2.0)
        )
        self.market_name = self.config.get("market_slug", "Unknown Market")
        self.output_file = self.config.get("output_file", "market_data.csv")
        self.columns = self.config.get("csv_columns", ["timestamp", "mid_price", "last_price", "last_trade_side", "best_bid", "best_ask"])

    def _load_config(self, path):
        try:
            with open(path, 'r') as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"Failed to load config: {e}")
            raise

    def init_storage(self):
        """Initializes the CSV file with headers if it doesn't exist."""
        if not os.path.exists(self.output_file):
            with open(self.output_file, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=self.columns)
                writer.writeheader()
            self.logger.info(f"Created new output file: {self.output_file}")
        else:
             self.logger.info(f"Appending to existing file: {self.output_file}")

    def handle_snapshot(self, snapshot: Dict[str, Any]):
        """Processes a combined snapshot and saves it to CSV."""
        tick = snapshot.get("tick", {})
        ts = snapshot.get("timestamp", time.time())
        dt_str = datetime.fromtimestamp(ts, tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S')

        row = [
            dt_str,
            self.market_name,
            tick.get('mid_price'),
            tick.get('last_price'),
            tick.get('best_bid'),
            tick.get('best_ask'),
            tick.get('last_trade_side')
        ]
        
        try:
            with open(self.output_file, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(row)
            self.logger.info(f"Row saved. Price: {tick.get('last_price')} | Bid: {tick.get('best_bid')} | Ask: {tick.get('best_ask')}")
        except Exception as e:
            self.logger.error(f"Error saving to CSV: {e}")

    def run(self):
        """Starts the ETL process."""
        self.init_storage() # Ensure storage is initialized
        self.feeder.token_id = self.config.get("market_token_id")
        self.feeder.running = True
        
        self.logger.info(f"Starting ETL for market: {self.market_name}")
        
        try:
            for snapshot in self.feeder.stream():
                self.handle_snapshot(snapshot)
                if not self.feeder.running:
                    break
        except KeyboardInterrupt:
            self.logger.info("ETL stopped by user.")
        except Exception as e:
            self.logger.error(f"ETL failed: {e}")
        finally:
            self.feeder.running = False
