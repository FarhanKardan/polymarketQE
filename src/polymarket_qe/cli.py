"""
CLI entry point for the Polymarket BTC 15m Rolling ETL.
"""

import argparse
import sys
from .rolling_etl import RollingETL

def main():
    parser = argparse.ArgumentParser(description="Polymarket BTC 15m Rolling ETL Feeder")
    parser.add_argument(
        "--mode",
        type=str,
        default="rolling",
        choices=["rolling", "last-closed", "current"],
        help="Capture mode: 'rolling' (continuous), 'last-closed' (most recent resolved), 'current' (most recent started)"
    )
    
    args = parser.parse_args()
    
    try:
        etl = RollingETL(config_file=args.config, mode=args.mode)
        etl.run()
    except KeyboardInterrupt:
        print("\nStopping ETL pipeline...")
        sys.exit(0)
    except Exception as e:
        print(f"Critical Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
