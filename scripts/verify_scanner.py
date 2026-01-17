from polymarket_qe.scanner import BTC15MinMarketScanner

def verify():
    scanner = BTC15MinMarketScanner()
    print("Searching for active BTC 15m market using BTC15MinMarketScanner...")
    market = scanner.find_active_market()
    
    if market:
        print(f"✅ Found: {market.title}")
        print(f"   Market ID: {market.market_id}")
        print(f"   Window: {market.start_time} to {market.end_time}")
        for token in market.tokens:
            print(f"   - {token.name}: {token.token_id}")
    else:
        print("❌ No active BTC 15m market found.")

if __name__ == "__main__":
    verify()
