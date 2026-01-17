# Polymarket BTC 15m Data Feeder (polymarketQE)

A robust, time-aware data collection pipeline for Polymarket's Bitcoin "Up or Down" 15-minute markets.

## Features
- **Intelligent Discovery**: Automatically finds the "next" tradeable 15m BTC market using the Gamma API (filters by `seriesSlug="btc-up-or-down-15m"` and selects `min(endDate > now)`).
- **Rolling ETL**: Continuous data collection that automatically rolls over to the next market upon expiry.
- **Combined Streaming**: High-efficiency generator yielding consolidated snapshots (Orderbook + Ticker/Tick data).
- **CSV Storage**: High-fidelity logging of orderbook snapshots and tick data (best bid/ask, mid price, last trade).
- **Authenticated Access**: Supports Polymarket CLOB API credentials for private data/higher rate limits.

## 4. Performance & Stability Improvements

- **Consolidated Streaming**: Optimized the `feeder.stream()` to yield a single combined snapshot (`{timestamp, orderbook, tick}`) per poll cycle. This reduces processing overhead in the ETL pipeline and improves data synchronization between the orderbook and prices.
- **Robust Mocks**: Simplified the test suite with specialized mocks for the consolidated data structure.

## 5. GitHub Migration

The project has been successfully initialized as a Git repository and pushed to GitHub:
- **Repository**: `git@github.com:FarhanKardan/polymarketQE.git`
- **Branch**: `main`
- **Inclusions**: Full source code, management scripts, and comprehensive unit/integration tests.
- **Security**: `.gitignore` implemented to prevent accidental leaks of `.env` files or bulky CSV data.

## 🚀 Final Status
- **Refactoring**: Complete ✅
- **Testing**: Comprehensive Suite Passing ✅
- **Documentation**: Professional README & Walkthrough ✅
- **Deployment**: Pushed to GitHub ✅

The system is now fully production-ready for continuous Polymarket data capture.

## Project Structure
```
polymarket_QE/
├── src/
│   └── polymarket_qe/       # Core package
│       ├── scanner.py       # Market discovery logic
│       ├── feeder.py        # CLOB API interaction & streaming
│       ├── rolling_etl.py   # Continuous pipeline manager
│       └── etl.py           # Data storage logic
├── scripts/                 # Management scripts
├── tests/                   # Unit & Integration tests
├── pyproject.toml           # Package configuration
└── README.md
```

## Setup
1. **Installation**:
   ```bash
   pip install -e .
   ```
2. **Configuration**: Create a `.env` file with your Polymarket CLOB credentials (optional for read-only).
3. **Usage**:
   ```bash
   python -m polymarket_qe.cli --config config.json
   ```

## Testing
Run the test suite using `unittest`:
```bash
export PYTHONPATH=$PYTHONPATH:$(pwd)/src
python3 tests/test_scanner.py
python3 tests/test_feeder.py
python3 tests/integration_test.py
```

## License
MIT
