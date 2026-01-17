from src.feeder import PolymarketFeeder
import json

def explore_last_trades():
    token_id = "24394670903706558879845790079760859552309100903651562795058188175118941818512"
    feeder = PolymarketFeeder("https://clob.polymarket.com", token_id)
    client = feeder.client
    
    print("Trying get_last_trade_price...")
    try:
        resp = client.get_last_trade_price(token_id)
        print(f"Last Price: {resp}")
    except Exception as e:
        print(f"Error last price: {e}")

    # Check if there's a public trades endpoint that doesn't need auth
    # Maybe get_market_trades_events?
    print("\nTrying get_market_trades_events (might work?)...") 
    try:
       # Does it exist?
       if hasattr(client, 'get_market_trades_events'):
           # Usually takes conditions
           # We'll just print if it exists and what the sig is.
           import inspect
           print(inspect.signature(client.get_market_trades_events))
       else:
           print("No get_market_trades_events method.")
    except Exception as e:
         print(f"Error checking events: {e}")

if __name__ == "__main__":
    explore_last_trades()
