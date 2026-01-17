import requests
from typing import List, Dict, Any

def resolve_event_slug_to_tokens(slug: str) -> List[Dict[str, Any]]:
    """
    Resolves a Polymarket Event Slug to a list of Outcome Tokens using the Gamma API.
    
    Args:
        slug: The event slug from the URL (e.g., 'btc-updown-15m-1768609800').
        
    Returns:
        List of dictionaries containing market_id, token_id, and name.
    """
    url = "https://gamma-api.polymarket.com/events"
    headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    
    try:
        resp = requests.get(url, params={"slug": slug}, headers=headers)
        resp.raise_for_status()
        
        data = resp.json()
        if not data:
            return []

        event = data[0]
        tokens = []

        for market in event.get("markets", []):
            # The API might kind of return stringified JSON for these fields sometimes
            import json
            
            raw_outcomes = market.get("outcomes", "[]")
            raw_ids = market.get("clobTokenIds", "[]")
            
            # If they are strings, parse them
            if isinstance(raw_outcomes, str):
                outcome_names = json.loads(raw_outcomes)
            else:
                outcome_names = raw_outcomes

            if isinstance(raw_ids, str):
                token_ids = json.loads(raw_ids)
            else:
                token_ids = raw_ids

            market_question = market.get("question")

            # Zip them together
            for name, tid in zip(outcome_names, token_ids):
                tokens.append({
                    "market_id": market["id"],
                    "token_id": tid,
                    "name": name,
                    "question": market_question
                })

        return tokens
        
    except Exception as e:
        print(f"Error resolving slug '{slug}': {e}")
        return []
