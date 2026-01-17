import unittest
from unittest.mock import MagicMock, patch, PropertyMock
from polymarket_qe.feeder import PolymarketFeeder
from polymarket_qe.etl import MarketETL

class TestPolymarketFeeder(unittest.TestCase):
    def setUp(self):
        # Patch the network calls in __init__
        with patch('polymarket_qe.feeder.ClobClient') as MockClient:
            self.feeder = PolymarketFeeder("https://fake.url", "123", poll_interval=0.1)
            self.feeder.logger = MagicMock()

    def test_resolve_token_id_numeric(self):
        """Test numeric string is treated as Token ID directly."""
        self.feeder.market_input = "12345678901234567890"
        tid = self.feeder._resolve_market_id()
        self.assertEqual(tid, "12345678901234567890")

    @patch('polymarket_qe.feeder.PolymarketFeeder.get_order_book')
    @patch('polymarket_qe.feeder.PolymarketFeeder.get_ticker')
    def test_stream_data_flow(self, mock_ticker, mock_ob):
        """Test that stream yields normalized data."""
        self.feeder.token_id = "123"
        self.feeder.poll_interval = 0  # No delay for test
        
        # 1. Mock Orderbook 
        mock_ob.return_value = {
            "type": "orderbook",
            "timestamp": 12345.67,
            "bids": [{"price": "0.50", "size": "100"}],
            "asks": [{"price": "0.51", "size": "100"}],
            "hash": "hash123"
        }
        
        # 2. Mock Ticker
        mock_ticker.return_value = {"mid": "0.505", "last": "0.50"}
        
        self.feeder.running = True
        gen = self.feeder.stream()
        
        # Consuming the first consolidated snapshot
        snapshot = next(gen)
        self.assertEqual(snapshot['orderbook']['hash'], 'hash123')
        self.assertEqual(snapshot['tick']['mid_price'], '0.505')
        self.assertIn('timestamp', snapshot)
        
        self.feeder.running = False

if __name__ == '__main__':
    unittest.main()
