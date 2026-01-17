"""
Force a CSV dump of current market data for the latest discovered BTC 15m market.
"""

import sys
import os
import time
import csv
from datetime import datetime, timezone

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from polymarket_qe.core.scanner import BTC15MinMarketScanner
from polymarket_qe.core.feeder import PolymarketFeeder
from polymarket_qe.utils.config import Config

def main():
    scanner = BTC15MinMarketScanner()
    config = Config.load()
    feeder = PolymarketFeeder(config.api_url, config=config)

    print("Scanning for most recent non-closed market...")
    market = scanner.find_last_market(closed=False)

    if not market:
        print("No market found.")
        return

    up_token = next((t for t in market.tokens if t.name == "UP"), None)
    if not up_token:
        print("UP token not found.")
        return

    token_id = up_token.token_id
    output_file = "market_data_dump.csv"
    
    print(f"Targeting: {market.title}")
    print(f"Token ID:  {token_id}")
    print(f"Writing 5 snapshots to {output_file}...")

    headers = ["timestamp", "market", "mid", "last", "bid", "ask"]
    
    with open(output_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(headers)

        for i in range(5):
            try:
                snapshot = feeder.get_snapshot(token_id)
                tick = snapshot.get("tick", {})
                ts_str = datetime.fromtimestamp(snapshot['timestamp'], tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
                
                row = [
                    ts_str,
                    market.title,
                    tick.get('mid_price'),
                    tick.get('last_price'),
                    tick.get('best_bid'),
                    tick.get('best_ask')
                ]
                writer.writerow(row)
                print(f"[{i+1}/5] Saved: {row}")
                time.sleep(2)
            except Exception as e:
                print(f"Error capturing snapshot: {e}")
                time.sleep(2)

    print(f"\nDone! CSV file created at: {os.path.abspath(output_file)}")

if __name__ == "__main__":
    main()
