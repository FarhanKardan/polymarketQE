import csv
import json
import os
from datetime import datetime, timezone

class DataWriter:
    def __init__(self, logger):
        self.logger = logger

    def get_filenames(self, market):
        """Generates filenames based on market schedule."""
        start_ts = market.start_time
        end_ts = market.end_time
        
        date_str = start_ts.strftime("%Y-%m-%d")
        start_time = start_ts.strftime("%H-%M")
        end_time = end_ts.strftime("%H-%M")
        
        base = f"btc_updown_{date_str}_{start_time}_to_{end_time}"
        return f"{base}_ticks.csv", f"{base}_orderbook.csv"

    def init_files(self, tick_file, ob_file, config_columns):
        """Initialize headers if files don't exist."""
        if not os.path.exists(tick_file):
            with open(tick_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(config_columns)
            self.logger.info(f"Initialized tick file: {tick_file}")
                
        if not os.path.exists(ob_file):
            with open(ob_file, 'w', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(["timestamp", "market_question", "token_id", "top_bids", "top_asks", "ob_hash"])
            self.logger.info(f"Initialized orderbook file: {ob_file}")

    def write_snapshot(self, tick_file, ob_file, market, token_id, snapshot):
        """Writes snapshot data to both CSV files."""
        ts = snapshot.get("timestamp")
        ob = snapshot.get("orderbook", {})
        tick = snapshot.get("tick", {})
        
        dt_str = datetime.fromtimestamp(ts, tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
        
        # 1. Write Tick Data
        with open(tick_file, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                dt_str,
                market.question,
                token_id,
                tick.get('best_bid'),
                tick.get('best_ask'),
                tick.get('mid_price'),
                tick.get('last_price')
            ])

        # 2. Write Orderbook Hash/Summary
        with open(ob_file, 'a', newline='') as f:
            writer = csv.writer(f)
            writer.writerow([
                dt_str,
                market.question,
                token_id,
                json.dumps(ob.get('bids', [])[:5]), # Top 5 bids
                json.dumps(ob.get('asks', [])[:5]), # Top 5 asks
                ob.get('hash')
            ])
