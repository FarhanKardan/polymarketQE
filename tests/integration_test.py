import unittest
import os
import csv
import time
from unittest.mock import MagicMock, patch
from polymarket_qe.pipeline.manager import PipelineManager
from polymarket_qe.core.scanner import Market, OutcomeToken
from polymarket_qe.utils.config import Config
from datetime import datetime, timezone, timedelta

class TestIntegrationETL(unittest.TestCase):
    def setUp(self):
        self.config_path = "test_config_refactor.json"
        import json
        with open(self.config_path, "w") as f:
            json.dump({
                "api_url": "https://clob.polymarket.com",
                "poll_interval_seconds": 0.01
            }, f)
        
        self.config = Config.load(self.config_path)
        with patch('polymarket_qe.core.feeder.ClobClient'):
            self.manager = PipelineManager(self.config)

    def tearDown(self):
        if os.path.exists(self.config_path):
            os.remove(self.config_path)
        # Cleanup any generated CSVs
        for f in os.listdir("."):
            if f.startswith("btc_updown_") and f.endswith(".csv"):
                os.remove(f)

    @patch('polymarket_qe.core.scanner.BTC15MinMarketScanner.find_last_market')
    @patch('polymarket_qe.core.feeder.PolymarketFeeder.get_snapshot')
    @patch('time.sleep', return_value=None)
    def test_full_refactored_cycle(self, mock_sleep, mock_snapshot, mock_find):
        """Integration test for the new modular pipeline."""
        now = datetime.now(timezone.utc)
        mock_market = Market(
            market_id="123",
            title="Integrate Test",
            question="Is BTC up?",
            start_time=now - timedelta(seconds=1),
            end_time=now + timedelta(seconds=2),
            tokens=[OutcomeToken("t123", "UP")]
        )
        mock_find.return_value = mock_market
        
        mock_snapshot.return_value = {
            'timestamp': time.time(),
            'orderbook': {'bids': [], 'asks': [], 'hash': 'h1'},
            'tick': {
                'mid_price': 0.505,
                'last_price': 0.5,
                'best_bid': 0.5,
                'best_ask': 0.51
            }
        }

        # Set mode to current to run once
        self.manager.mode = "current"
        
        # Run in a separate thread to avoid blocking
        import threading
        def run_manager():
            self.manager.run()
            
        thread = threading.Thread(target=run_manager)
        thread.start()
        thread.join(timeout=5)
        
        # Verify files
        files = os.listdir(".")
        tick_files = [f for f in files if f.endswith("_ticks.csv")]
        self.assertTrue(len(tick_files) > 0)
        
        with open(tick_files[0], 'r') as f:
            reader = csv.reader(f)
            rows = list(reader)
            self.assertGreater(len(rows), 1)
            self.assertEqual(rows[1][1], "Is BTC up?")
            self.assertEqual(rows[1][2], "t123")

if __name__ == '__main__':
    unittest.main()
