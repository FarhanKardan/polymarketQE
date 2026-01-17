"""
Example script to print details and market data for the most recently closed BTC 15m market.
"""

import sys
import os
from datetime import datetime, timezone

# Add src to path for direct execution
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from polymarket_qe.core.scanner import BTC15MinMarketScanner
from polymarket_qe.core.feeder import PolymarketFeeder
from polymarket_qe.utils.config import Config

def main():
    scanner = BTC15MinMarketScanner()
    config = Config.load() # Use default or config.json
    feeder = PolymarketFeeder(config.api_url, config=config)

    print("--- Searching for Latest Active BTC 15m Market ---")
    market = scanner.find_last_market(closed=False)

    if not market:
        print("No active markets found.")
        return

    print("="*40)
    print(f"MARKET DETAILS")
    print(f"Title:    {market.title}")
    print(f"Question: {market.question}")
    print(f"ID:       {market.market_id}")
    print(f"Start:    {market.start_time.astimezone(timezone.utc)}")
    print(f"End:      {market.end_time.astimezone(timezone.utc)}")
    print("="*40)
    
    up_token = next((t for t in market.tokens if t.name == "UP"), None)
    if not up_token:
        print("UP token not found.")
        return

    print(f"\nStreaming ticks for: {up_token.name} ({up_token.token_id})")
    print("Press Ctrl+C to stop.\n")
    print(f"{'Timestamp':<20} | {'Mid':<10} | {'Last':<10} | {'Bid':<10} | {'Ask':<10}")
    print("-" * 75)

    try:
        for snapshot in feeder.subscribe_market_data(up_token.token_id, interval=2.0):
            tick = snapshot.get("tick", {})
            ts_str = datetime.fromtimestamp(snapshot['timestamp'], tz=timezone.utc).strftime('%H:%M:%S')
            
            print(f"{ts_str:<20} | {str(tick.get('mid_price')):<10} | {str(tick.get('last_price')):<10} | {str(tick.get('best_bid')):<10} | {str(tick.get('best_ask')):<10}")
            
            if datetime.now(timezone.utc) >= market.end_time:
                print("\nMarket has reached its end time.")
                break
    except KeyboardInterrupt:
        print("\nStreaming stopped.")

if __name__ == "__main__":
    main()
