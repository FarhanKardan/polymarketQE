import unittest
from unittest.mock import MagicMock, patch, mock_open
from polymarket_qe.etl import MarketETL
import json

class TestMarketETL(unittest.TestCase):
    def setUp(self):
        self.config = {
            "api_url": "http://test",
            "market_token_id": "123",
            "poll_interval_seconds": 0.1,
            "output_file": "test.csv"
        }
        
    def test_init_loads_config(self):
        with patch('builtins.open', mock_open(read_data=json.dumps(self.config))):
            etl = MarketETL("dummy_config.json")
            self.assertEqual(etl.config['market_token_id'], "123")

    @patch('polymarket_qe.etl.PolymarketFeeder')
    def test_run_writes_csv(self, MockFeeder):
        # Mock feeder stream
        mock_instance = MockFeeder.return_value
        mock_instance.stream.return_value = iter([
            {"timestamp": 100, "mid_price": 0.5, "last_price": 0.5, "best_bid": 0.4, "best_ask": 0.6, "last_trade_side": "BUY"}
        ])
        
        with patch('builtins.open', mock_open(read_data=json.dumps(self.config))) as m_open:
            etl = MarketETL("dummy_config.json")
            
            # Run ETL
            etl.run()
            
            # Check file writes
            # Init write (header) + Data write
            # We expect write calls.
            handle = m_open()
            self.assertTrue(handle.write.called)

if __name__ == '__main__':
    unittest.main()
