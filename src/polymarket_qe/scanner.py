"""
Market discovery for Polymarket BTC 15-minute Up/Down markets.

Source of truth: Gamma API (/events endpoint)
Invariant: min(endDate > now)
Mental Model: 
- Gamma API "active"  != tradable future window.
- Gamma API "closed"  = resolved.
- ETL invariant       = earliest endDate > now.
- Discovery ≠ Trading.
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
        limit: int = 300,
        timeout: float = 10.0,
    ):
        self.series_slug = series_slug
        self.limit = limit
        self.timeout = timeout

    def find_active_market(self) -> Optional[Market]:
        """
        Returns the next resolving BTC 15-minute market.
        Invariant: min(endDate > now)
        """
        return self.find_last_market(closed=False, next_resolving=True)

    def find_last_market(self, closed: bool = False, next_resolving: bool = False) -> Optional[Market]:
        """
        Returns a BTC 15-minute market based on criteria.
        
        Args:
            closed (bool): If True, looks for markets that are closed/resolved.
            next_resolving (bool): If True, looks for the market that ends next in the future.
        """
        now = datetime.now(timezone.utc)
        
        resp = requests.get(
            f"{GAMMA_API}/events",
            params={
                "closed": "true" if closed else "false",
                "archived": "false",
                "order": "startDate",
                "ascending": "false",
                "limit": self.limit,
            },
            timeout=self.timeout,
        )
        resp.raise_for_status()

        candidates = []

        for event in resp.json():
            title = event.get("title", "")
            if "Bitcoin Up or Down" not in title:
                continue

            # Check series slug
            for series in event.get("series", []):
                if series.get("slug") != self.series_slug:
                    continue

                for m in event.get("markets", []):
                    # Filter by closed state if requested (sometimes events have mix)
                    is_closed = m.get("closed", False)
                    if closed != is_closed:
                        continue

                    end_raw = m.get("endDate")
                    if not end_raw:
                        continue

                    end_dt = datetime.fromisoformat(end_raw.replace("Z", "+00:00"))

                    if next_resolving:
                        if end_dt > now:
                            candidates.append((end_dt, m, title))
                    else:
                        # Just collect them all for sorting
                        candidates.append((end_dt, m, title))

        if not candidates:
            return None

        # Sort logic:
        # If next_resolving: earliest endDate first
        # If closed: latest endDate first
        # If current (not closed, not next_resolving): latest endDate that is >= now? 
        # Actually "last" usually means most recent.
        if next_resolving:
            candidates.sort(key=lambda x: x[0])
        else:
            # Most recent endDate first
            candidates.sort(key=lambda x: x[0], reverse=True)
            
        # For 'current' mode (closed=False, next_resolving=False), 
        # we might want the one where now is between start and end.
        if not closed and not next_resolving:
             # Find the most recent one that has started OR is about to start
             pass # Already sorted by endDate desc
        
        end_dt, m, event_title = candidates[0]
        
        start_raw = m.get("startTime") or m.get("eventStartTime")
        start_dt = datetime.fromisoformat(start_raw.replace("Z", "+00:00")) if start_raw else now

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

    @staticmethod
    def _parse_time(ts: str) -> datetime:
        """Helper to parse ISO strings (with Z) to UTC datetime."""
        return datetime.fromisoformat(ts.replace("Z", "+00:00"))

