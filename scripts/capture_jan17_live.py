"""
Targeted capture for the January 17 8:15-8:30 AM ET market (ID: 1198194).
"""

import sys
import os
import time
import csv
from datetime import datetime, timezone

# Add src to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))

from polymarket_qe.core.scanner import BTC15MinMarketScanner, Market, OutcomeToken
from polymarket_qe.core.feeder import PolymarketFeeder
from polymarket_qe.utils.config import Config

def main():
    config = Config.load()
    feeder = PolymarketFeeder(config.api_url, config=config)

    # Manually define the market the user is asking for (or the one actually live)
    # User said 8-8:15 but that ended. 8:15-8:30 is currently live.
    market_id = "1198194"
    title = "Bitcoin Up or Down - January 17, 8:15AM-8:30AM ET"
    token_id = "73177866901380867718894625164809937083124975662895410062201216934958319798197" # Fixed Token ID for the UP contract
    
    # We found this token ID from previous API calls for this series
    # Actually, let's verify the token ID for this specific market ID
    import requests
    m_resp = requests.get(f"https://gamma-api.polymarket.com/markets/{market_id}")
    m_data = m_resp.json()
    token_ids = m_data.get("clobTokenIds")
    if isinstance(token_ids, str):
        import json
        token_ids = json.loads(token_ids)
    
    target_token_id = token_ids[0] # Assuming first is UP
    
    output_file = "jan17_815_market_ticks.csv"
    
    print(f"Targeting: {title}")
    print(f"Market ID: {market_id}")
    print(f"Token ID:  {target_token_id}")
    print(f"Streaming live ticks to {output_file} until 1:30 PM UTC...")

    headers = ["timestamp", "market", "token_id", "mid", "last", "bid", "ask"]
    
    with open(output_file, 'w', newline='') as f:
        writer = csv.writer(f)
        writer.writerow(headers)

    try:
        while True:
            now = datetime.now(timezone.utc)
            if now >= datetime(2026, 1, 17, 13, 30, tzinfo=timezone.utc):
                print("\nMarket reached end time (1:30 PM UTC).")
                break
                
            snapshot = feeder.get_snapshot(target_token_id)
            tick = snapshot.get("tick", {})
            ts_str = datetime.fromtimestamp(snapshot['timestamp'], tz=timezone.utc).strftime('%Y-%m-%d %H:%M:%S')
            
            row = [
                ts_str,
                title,
                target_token_id,
                tick.get('mid_price'),
                tick.get('last_price'),
                tick.get('best_bid'),
                tick.get('best_ask')
            ]
            
            with open(output_file, 'a', newline='') as f:
                writer = csv.writer(f)
                writer.writerow(row)
                
            print(f"Saved: {ts_str} | Last: {tick.get('last_price')} | Spread: {tick.get('spread')}")
            time.sleep(2)
            
    except KeyboardInterrupt:
        print("\nStreaming stopped.")

if __name__ == "__main__":
    main()
