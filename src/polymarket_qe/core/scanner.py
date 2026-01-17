"""
Market discovery for Polymarket BTC 15-minute Up/Down markets.
"""

import json
import requests
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

GAMMA_API = "https://gamma-api.polymarket.com"

@dataclass(frozen=True)
class OutcomeToken:
    token_id: str
    name: str

@dataclass(frozen=True)
class Market:
    market_id: str
    title: str
    question: str
    start_time: datetime
    end_time: datetime
    tokens: List[OutcomeToken]

class BTC15MinMarketScanner:
    """
    Discovers the currently active or next upcoming BTC 15-minute 'Up or Down' market
    using Gamma API /events + series filtering.
    """

    def __init__(
        self,
        series_slugs: List[str] = ["btc-up-or-down-15m", "btc-up-or-down-5m", "btc-up-or-down-hourly"],
        limit: int = 500,
        timeout: float = 10.0,
    ):
        self.series_slugs = series_slugs
        self.limit = limit
        self.timeout = timeout

    def find_active_market(self) -> Optional[Market]:
        # For active/upcoming markets, we want the one resolving SOONEST
        return self.find_last_market(closed=False, next_resolving=True)

    def find_last_market(self, closed: bool = False, next_resolving: bool = False) -> Optional[Market]:
        """Returns a BTC 'Up or Down' market based on criteria."""
        now = datetime.now(timezone.utc)
        
        resp = requests.get(
            f"{GAMMA_API}/events",
            params={
                "closed": "true" if closed else "false",
                "archived": "false",
                "order": "endDate" if not closed else "startDate",
                "ascending": "true" if not closed else "false",
                "limit": self.limit,
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()

        candidates = []

        for event in resp.json():
            title = event.get("title", "")
            # Flexible matching for Bitcoin Up or Down
            if "Bitcoin" not in title or "Up or Down" not in title:
                continue

            # Check for series match
            event_series_slugs = [s.get("slug") for s in event.get("series", [])]
            matched_series = [s for s in event_series_slugs if s in self.series_slugs]
            
            if not matched_series:
                continue

            # Pick the highest priority slug this event matches
            best_slug = sorted(matched_series, key=lambda s: self.series_slugs.index(s))[0]

            for m in event.get("markets", []):
                if closed != m.get("closed", False):
                    continue

                end_raw = m.get("endDate")
                if not end_raw:
                    continue

                end_dt = self._parse_time(end_raw)

                if next_resolving:
                    if end_dt > now:
                        candidates.append((end_dt, m, title, best_slug))
                else:
                    candidates.append((end_dt, m, title, best_slug))

        if not candidates:
            return None

        if next_resolving:
            # Sort by endDate ASC to get the soonest expiring market
            candidates.sort(key=lambda x: x[0])
            
            # CRITICAL: Prioritize any market that is CURRENTLY live (now is within start/end)
            live_candidates = []
            for end_dt, m, title, slug in candidates:
                start_raw = m.get("startTime") or m.get("eventStartTime")
                start_dt = self._parse_time(start_raw) if start_raw else now
                if start_dt <= now < end_dt:
                    live_candidates.append((end_dt, m, title, slug))
            
            if live_candidates:
                # Prioritize series order (15m > 5m > hourly) and then soonest expiry
                # We sort by (series_index, end_dt)
                def get_priority(cand):
                    end_dt, m, title, slug = cand
                    try:
                        pref_index = self.series_slugs.index(slug)
                    except ValueError:
                        pref_index = 999
                    return (pref_index, end_dt)
                
                final_candidates = sorted(live_candidates, key=get_priority)
            else:
                final_candidates = candidates
        else:
            # Most recent endDate first (for closed=True or current=False)
            candidates.sort(key=lambda x: x[0], reverse=True)
            final_candidates = candidates

        if not final_candidates:
            return None
        
        end_dt, m, event_title, _ = final_candidates[0]
        
        start_raw = m.get("startTime") or m.get("eventStartTime")
        start_dt = self._parse_time(start_raw) if start_raw else now

        return Market(
            market_id=m["id"],
            title=event_title,
            question=m.get("question", ""),
            start_time=start_dt,
            end_time=end_dt,
            tokens=self._extract_clob_tokens(m),
        )

    @staticmethod
    def _extract_clob_tokens(market: dict) -> List[OutcomeToken]:
        token_ids = market.get("clobTokenIds", [])
        if isinstance(token_ids, str):
            token_ids = json.loads(token_ids)
            
        sides = ["UP", "DOWN"]
        return [
            OutcomeToken(token_id=tid, name=side)
            for tid, side in zip(token_ids, sides)
        ]

    @staticmethod
    def _parse_time(ts: str) -> datetime:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))
