"""
Market discovery for Polymarket BTC 15-minute Up/Down markets.

Source of truth: Gamma API (/events endpoint)
Invariant: series slug (btc-up-or-down-15m)
Output: fully resolved market with token IDs
"""

import json
import requests
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

GAMMA_API = "https://gamma-api.polymarket.com"


# =========================
# Data Models
# =========================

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


# =========================
# Market Scanner
# =========================

class BTC15MinMarketScanner:
    """
    Discovers the currently active or next upcoming BTC 15-minute 'Up or Down' market
    using Gamma API /events + series filtering.
    """

    def __init__(
        self,
        series_slug: str = "btc-up-or-down-15m",
        limit: int = 500,
        timeout: float = 10.0,
    ):
        self.series_slug = series_slug
        self.limit = limit
        self.timeout = timeout

    def _fetch_events(self) -> List[dict]:
        params = {
            "active": "true",
            "closed": "false",
            "archived": "false",
            "order": "startDate",
            "ascending": "false",
            "limit": self.limit
        }
        resp = requests.get(
            f"{GAMMA_API}/events",
            params=params,
            timeout=self.timeout,
        )
        resp.raise_for_status()
        return resp.json()

    @staticmethod
    def _parse_time(ts: str) -> datetime:
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))

    def find_active_market(self) -> Optional[Market]:
        """
        Returns the earliest BTC 15-minute market that hasn't ended yet, or None.
        Canonical definition of 'current': min(endDate > now)
        """
        now = datetime.now(timezone.utc)
        events = self._fetch_events()
        candidates = []

        for event in events:
            # 1. semantic filter
            title = event.get("title", "")
            if "Bitcoin Up or Down" not in title:
                continue

            # 2. series invariant filter
            series_list = event.get("series", [])
            if not any(s.get("slug") == self.series_slug for s in series_list):
                continue

            # 3. market unit selection
            for m in event.get("markets", []):
                if m.get("closed"):
                    continue

                end_raw = m.get("endDate")
                if not end_raw:
                    continue

                end_dt = self._parse_time(end_raw)

                # 4. Corrected condition: End time is in the future
                if end_dt > now:
                    start_raw = m.get("startTime") or m.get("eventStartTime")
                    start_dt = self._parse_time(start_raw) if start_raw else now # fallback if missing
                    candidates.append((end_dt, start_dt, m, event.get("title", "")))

        if not candidates:
            return None

        # Sort by end_time (0) and then start_time (1)
        candidates.sort(key=lambda x: (x[0], x[1]))
        
        end_dt, start_dt, m, event_title = candidates[0]
        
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
        """
        Extracts token IDs and pairs them with UP/DOWN.
        Poly's binary series always have [UP, DOWN] order in clobTokenIds.
        """
        token_ids = market.get("clobTokenIds", [])
        if isinstance(token_ids, str):
            token_ids = json.loads(token_ids)
            
        sides = ["UP", "DOWN"]
        return [
            OutcomeToken(token_id=tid, name=side)
            for tid, side in zip(token_ids, sides)
        ]
