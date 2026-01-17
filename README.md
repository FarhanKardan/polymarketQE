# Polymarket BTC 15m Data Feeder (polymarketQE)

A professional, modular, and time-aware data collection pipeline for Polymarket's Bitcoin "Up or Down" 15-minute markets.

## Features
- **Modular Architecture**: Clean separation between core logic, data pipeline, and utilities.
- **Flexible Discovery**: Automatically finds the "next" tradeable market, or can target recently closed/current markets.
- **Robust ETL**: Continuous collection with automatic rollover, timezone-aware scheduling, and robust error handling.
- **Streamlined Feeding**: Consolidated snapshots providing synchronized orderbook and price data.
- **Specialized Storage**: Separate high-fidelity CSVs for tick data and orderbook summaries.
- **Environment Aware**: Configurable via JSON or environment variables for API credentials.

## Project Structure
```
polymarket_QE/
├── src/
│   └── polymarket_qe/
│       ├── core/            # Market discovery & API interaction
│       │   ├── scanner.py   # Gamma API discovery
│       │   └── feeder.py    # CLOB API data extraction
│       ├── pipeline/        # ETL & management
│       │   ├── manager.py   # Orchestrates rollover & data flow
│       │   └── writer.py    # Standardized CSV management
│       ├── utils/           # Shared utilities
│       │   ├── config.py    # Pydantic-like configuration
│       │   └── logging.py   # Standardized logging
│       ├── cli.py           # User interface
│       └── __init__.py      # Package entry points
├── scripts/                 # Maintenance scripts
├── tests/                   # Modular unit & integration tests
├── pyproject.toml           # Build system config
└── README.md
```

## Setup
1. **Installation**:
   ```bash
   pip install -e .
   ```
2. **Configuration**: 
   - Edit `config.json` for general settings.
   - Create a `.env` file for CLOB credentials:
     ```env
     CLOB_API_KEY=...
     CLOB_API_SECRET=...
     CLOB_API_PASSPHRASE=...
     ```

## Usage
Run the pipeline in continuous mode:
```bash
python -m polymarket_qe.cli --mode rolling
```

Capture the final state of the most recently closed market:
```bash
python -m polymarket_qe.cli --mode last-closed
```

Capture the current active market and stop upon completion:
```bash
python -m polymarket_qe.cli --mode current
```

## Testing
Run the comprehensive test suite:
```bash
export PYTHONPATH=$PYTHONPATH:$(pwd)/src
python3 tests/test_scanner.py
python3 tests/test_feeder.py
python3 tests/test_etl.py
python3 tests/integration_test.py
```

## License
MIT
