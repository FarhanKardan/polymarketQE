from py_clob_client.client import ClobClient

client = ClobClient('https://clob.polymarket.com')
try:
    resp = client.get_markets(next_cursor="")
    if resp and 'data' in resp and len(resp['data']) > 0:
        print("Market structure example:")
        print(resp['data'][0].keys())
        print(f"Example market: {resp['data'][0]}")
    else:
        print("No markets found or unexpected structure.")
except Exception as e:
    print(f"Error getting markets: {e}")
