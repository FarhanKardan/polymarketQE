import argparse
import sys
from .utils.config import Config
from .pipeline.manager import PipelineManager

def main():
    parser = argparse.ArgumentParser(description="Polymarket BTC 15m Data Feeder & ETL")
    parser.add_argument(
        "--config", 
        type=str, 
        default="config.json", 
        help="Path to config.json file"
    )
    parser.add_argument(
        "--mode",
        type=str,
        default="rolling",
        choices=["rolling", "last-closed", "current"],
        help="Capture mode"
    )
    
    args = parser.parse_args()
    
    try:
        config = Config.load(args.config)
        manager = PipelineManager(config=config, mode=args.mode)
        manager.run()
    except KeyboardInterrupt:
        print("\nStopping pipeline...")
        sys.exit(0)
    except Exception as e:
        print(f"Critical Error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
