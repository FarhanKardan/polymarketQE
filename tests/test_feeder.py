import unittest
from unittest.mock import MagicMock, patch
from polymarket_qe.core.feeder import PolymarketFeeder
from polymarket_qe.utils.config import Config

class TestPolymarketFeeder(unittest.TestCase):
    def setUp(self):
        self.config = Config(api_url="https://fake.url")
        with patch('polymarket_qe.core.feeder.ClobClient') as MockClient:
            self.feeder = PolymarketFeeder("https://fake.url", config=self.config)

    @patch('polymarket_qe.core.feeder.PolymarketFeeder.get_order_book')
    @patch('polymarket_qe.core.feeder.PolymarketFeeder.get_ticker')
    def test_get_snapshot_normalization(self, mock_ticker, mock_ob):
        """Test that get_snapshot yields normalized data."""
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
        
        snapshot = self.feeder.get_snapshot("token123")
        
        self.assertEqual(snapshot['orderbook']['hash'], 'hash123')
        self.assertEqual(snapshot['tick']['mid_price'], '0.505')
        self.assertEqual(snapshot['tick']['best_bid'], '0.50')
        self.assertIn('timestamp', snapshot)

    @patch('polymarket_qe.core.feeder.PolymarketFeeder.get_snapshot')
    def test_subscribe_market_data(self, mock_snap):
        """Test the subscription generator."""
        mock_snap.return_value = {"timestamp": 100, "tick": {}, "orderbook": {}}
        
        gen = self.feeder.subscribe_market_data("token123", interval=0.01)
        
        # Take 1 item and stop
        data = next(gen)
        self.assertEqual(data["timestamp"], 100)
        self.feeder.running = False

if __name__ == '__main__':
    unittest.main()
