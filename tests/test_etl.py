import unittest
from unittest.mock import MagicMock, patch
from polymarket_qe.pipeline.manager import PipelineManager
from polymarket_qe.core.scanner import Market, OutcomeToken
from polymarket_qe.utils.config import Config
from datetime import datetime, timezone, timedelta

class TestPipelineManager(unittest.TestCase):
    def setUp(self):
        self.config = Config(api_url="https://fake.url")
        with patch('polymarket_qe.core.feeder.ClobClient'):
            self.manager = PipelineManager(self.config)

    @patch('polymarket_qe.core.scanner.BTC15MinMarketScanner.find_last_market')
    @patch('polymarket_qe.core.feeder.PolymarketFeeder.subscribe_market_data')
    @patch('polymarket_qe.pipeline.writer.DataWriter.write_snapshot')
    @patch('time.sleep', return_value=None)
    def test_single_market_cycle(self, mock_sleep, mock_write, mock_subscribe, mock_find):
        """Test manager discovers and processes a single market."""
        now = datetime.now(timezone.utc)
        mock_market = Market(
            market_id="m1",
            title="Test Market",
            question="Up?",
            start_time=now - timedelta(seconds=1),
            end_time=now + timedelta(seconds=1),
            tokens=[OutcomeToken("t1", "UP")]
        )
        mock_find.return_value = mock_market
        
        # Mock generator yielding one snapshot then stopping the manager
        def mock_sub(*args):
            yield {"timestamp": now.timestamp(), "tick": {}, "orderbook": {}}
            self.manager.running = False
            
        mock_subscribe.side_effect = mock_sub
        
        self.manager.mode = "current" 
        self.manager.run()
        
        mock_find.assert_called_with(closed=False)
        mock_subscribe.assert_called_with("t1", self.config.poll_interval_seconds)
        self.assertTrue(mock_write.called)

if __name__ == '__main__':
    unittest.main()
