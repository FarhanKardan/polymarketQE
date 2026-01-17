import unittest
from unittest.mock import MagicMock, patch
from datetime import datetime, timezone, timedelta
from polymarket_qe.core.scanner import BTC15MinMarketScanner, Market, OutcomeToken

class TestBTC15MinMarketScanner(unittest.TestCase):
    def setUp(self):
        self.scanner = BTC15MinMarketScanner(limit=10)

    @patch('polymarket_qe.core.scanner.requests.get')
    def test_find_active_market_selection(self, mock_get):
        # Setup mock now
        now = datetime(2026, 1, 17, 10, 0, tzinfo=timezone.utc)
        
        # Create mock data
        # 1. Past market
        # 2. Correct next market (Resolves next)
        # 3. Future market (Resolves later)
        
        mock_events = [
            {
                "title": "Bitcoin Up or Down - Jan 17",
                "series": [{"slug": "btc-up-or-down-15m"}],
                "markets": [{
                    "id": "past",
                    "question": "Will BTC be up?",
                    "endDate": (now - timedelta(minutes=10)).isoformat(),
                    "clobTokenIds": "[\"1\", \"2\"]",
                    "closed": False
                }]
            },
            {
                "title": "Bitcoin Up or Down - Jan 17 Correct",
                "series": [{"slug": "btc-up-or-down-15m"}],
                "markets": [{
                    "id": "correct",
                    "question": "Will BTC be up?",
                    "endDate": (now + timedelta(minutes=15)).isoformat(),
                    "clobTokenIds": "[\"3\", \"4\"]",
                    "closed": False
                }]
            },
            {
                "title": "Bitcoin Up or Down - Jan 17 Future",
                "series": [{"slug": "btc-up-or-down-15m"}],
                "markets": [{
                    "id": "future",
                    "question": "Will BTC be up?",
                    "endDate": (now + timedelta(minutes=30)).isoformat(),
                    "clobTokenIds": "[\"5\", \"6\"]",
                    "closed": False
                }]
            }
        ]
        
        mock_get.return_value.json.return_value = mock_events
        mock_get.return_value.raise_for_status = MagicMock()

        with patch('polymarket_qe.core.scanner.datetime') as mock_dt:
            mock_dt.now.return_value = now
            mock_dt.fromisoformat = datetime.fromisoformat
            mock_dt.timezone = timezone
            
            market = self.scanner.find_active_market()
            
            self.assertIsNotNone(market)
            self.assertEqual(market.market_id, "correct")
            self.assertEqual(len(market.tokens), 2)
            self.assertEqual(market.tokens[0].name, "UP")

    @patch('polymarket_qe.core.scanner.requests.get')
    def test_find_last_market_closed(self, mock_get):
        # Setup mock closed events
        mock_events = [
            {
                "title": "Bitcoin Up or Down - Closed Recent",
                "series": [{"slug": "btc-up-or-down-15m"}],
                "markets": [{
                    "id": "closed_1",
                    "question": "Will BTC be up?",
                    "endDate": "2026-01-17T09:00:00Z",
                    "clobTokenIds": "[\"1\", \"2\"]",
                    "closed": True
                }]
            },
            {
                "title": "Bitcoin Up or Down - Closed Older",
                "series": [{"slug": "btc-up-or-down-15m"}],
                "markets": [{
                    "id": "closed_2",
                    "question": "Will BTC be up?",
                    "endDate": "2026-01-17T08:00:00Z",
                    "clobTokenIds": "[\"3\", \"4\"]",
                    "closed": True
                }]
            }
        ]
        mock_get.return_value.json.return_value = mock_events
        mock_get.return_value.raise_for_status = MagicMock()

        market = self.scanner.find_last_market(closed=True)
        
        self.assertIsNotNone(market)
        self.assertEqual(market.market_id, "closed_1") # Most recent endDate
        self.assertEqual(market.tokens[0].token_id, "1")

    def test_parse_time(self):
        ts = "2026-01-17T10:00:00Z"
        dt = self.scanner._parse_time(ts)
        self.assertEqual(dt.year, 2026)
        self.assertEqual(dt.tzinfo, timezone.utc)

if __name__ == '__main__':
    unittest.main()
