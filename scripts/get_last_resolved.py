import requests
import json
from datetime import datetime, timezone

GAMMA_API = "https://gamma-api.polymarket.com"

def get():
    resp = requests.get(
        f"{GAMMA_API}/events",
        params={
            "closed": "true",
            "archived": "false",
            "order": "startDate",
            "ascending": "false",
            "limit": 100,
        },
        timeout=10,
    )
    events = resp.json()
    candidates = []
    
    for event in events:
        title = event.get("title", "")
        if "Bitcoin Up or Down" not in title:
            continue
            
        series_slugs = [s.get("slug") for s in event.get("series", [])]
        if "btc-up-or-down-15m" not in series_slugs:
            continue
            
        for m in event.get("markets", []):
            if not m.get("closed"):
                continue
            
            end_raw = m.get("endDate")
            if not end_raw:
                continue
            
            end_dt = datetime.fromisoformat(end_raw.replace("Z", "+00:00"))
            candidates.append((end_dt, m, title))

    if not candidates:
        print("No resolved markets found.")
        return

    # Sort by end_dt descending to get the most recent one
    candidates.sort(key=lambda x: x[0], reverse=True)
    
    end_dt, m, ev_title = candidates[0]
    print(f"TITLE: {ev_title}")
    print(f"QUESTION: {m.get('question')}")
    print(f"END TIME (UTC): {end_dt}")
    
    # In Polymarket closed events, the 'outcomes' field often has the final price/result info or we look at tokens
    # But usually resolved markets have a 'status' or similar. 
    # Actually, Gamma API results for closed markets indicate the winner.
    print(f"STATUS: {m.get('status')}")
    print(f"OUTCOMES: {m.get('outcomes')}")
    
    # We can also check if there's a result in the 'outcome' or 'clobTokenIds'
    # For resolved markets, 'winner' or specific outcome name might be present.
    # Let's just print the whole market object for a few items to be sure.
    # print(json.dumps(m, indent=2))

get()
