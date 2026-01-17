import unittest
import time
import os
import csv
from unittest.mock import MagicMock, patch
from polymarket_qe.rolling_etl import RollingETL
from polymarket_qe.scanner import Market, OutcomeToken
from datetime import datetime, timezone, timedelta

class TestIntegrationETL(unittest.TestCase):
    def setUp(self):
        self.config_path = "test_config.json"
        import json
        with open(self.config_path, "w") as f:
            json.dump({
                "api_url": "https://clob.polymarket.com",
                "poll_interval_seconds": 0.1
            }, f)
        
        self.etl = RollingETL(config_file=self.config_path)

    def tearDown(self):
        if os.path.exists(self.config_path):
            os.remove(self.config_path)
        # Cleanup any generated CSVs starting with test_btc
        for f in os.listdir("."):
            if f.startswith("btc_updown_test"):
                os.remove(f)

    @patch('src.polymarket_qe.scanner.BTC15MinMarketScanner.find_active_market')
    @patch('src.polymarket_qe.feeder.PolymarketFeeder.stream')
    def test_full_cycle(self, mock_stream, mock_find):
        # 1. Mock Market Discovery
        now = datetime.now(timezone.utc)
        mock_market = Market(
            market_id="test_mid",
            title="Test Event",
            question="Is BTC up?",
            start_time=now - timedelta(seconds=1),
            end_time=now + timedelta(seconds=2),
            tokens=[OutcomeToken("tid", "UP")]
        )
        mock_find.return_value = mock_market
        
        # 2. Mock Feeder Stream (Consolidated Snapshot)
        mock_snapshot = {
            'timestamp': time.time(),
            'orderbook': {'bids': [], 'asks': [], 'hash': 'h123'},
            'tick': {
                'mid_price': 0.505,
                'last_price': 0.5,
                'best_bid': 0.5,
                'best_ask': 0.51,
                'last_trade_side': 'buy'
            }
        }
        mock_stream.return_value = iter([mock_snapshot])

        # 3. Use threading to stop the ETL after a bit
        import threading
        def stop_etl():
            time.sleep(1.5)
            self.etl.running = False
        
        thread = threading.Thread(target=stop_etl)
        thread.start()
        
        # Run ETL
        try:
            self.etl.run()
        except Exception as e:
            print(f"ETL stopped: {e}")
        
        # 4. Verify Files Created
        files = os.listdir(".")
        tick_files = [f for f in files if f.endswith("_ticks.csv")]
        self.assertTrue(len(tick_files) > 0)
        
        # Verify Content
        with open(tick_files[0], 'r') as f:
            reader = csv.reader(f)
            rows = list(reader)
            self.assertGreater(len(rows), 1) # Header + at least one tick
            self.assertEqual(rows[1][1], "Is BTC up?")

if __name__ == '__main__':
    unittest.main()
