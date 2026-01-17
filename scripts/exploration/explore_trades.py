from polymarket_qe.feeder import PolymarketFeeder
import json

def explore_trades():
    # Use the known working Token ID from previous context
    token_id = "24394670903706558879845790079760859552309100903651562795058188175118941818512"
    
    feeder = PolymarketFeeder("https://clob.polymarket.com", token_id)
    client = feeder.client
    
    print(f"Fetching trades for {token_id}...")
    try:
        from py_clob_client.clob_types import TradeParams
        
        # Using TradeParams correctly
        resp = client.get_trades(
            TradeParams(
                asset_id=token_id,
            )
        )
        print("Trades response:")
        print(json.dumps(resp, indent=2, default=str))
        
    except Exception as e:
        print(f"Error fetching trades: {e}")
        # Try finding the method signature
        import inspect
        print(inspect.signature(client.get_trades))

if __name__ == "__main__":
    explore_trades()
