import json
import os
from dataclasses import dataclass, field
from typing import List, Optional
from dotenv import load_dotenv

@dataclass
class Config:
    api_url: str = "https://clob.polymarket.com"
    poll_interval_seconds: float = 2.0
    csv_columns: List[str] = field(default_factory=lambda: [
        "timestamp", 
        "market_question", 
        "token_id", 
        "best_bid", 
        "best_ask", 
        "mid_price", 
        "last_price"
    ])
    clob_api_key: Optional[str] = None
    clob_api_secret: Optional[str] = None
    clob_api_passphrase: Optional[str] = None
    clob_funder: Optional[str] = None

    @classmethod
    def load(cls, path: str = "config.json"):
        load_dotenv()
        
        data = {}
        if os.path.exists(path):
            with open(path, 'r') as f:
                data = json.load(f)
        
        # Override with env vars
        data["clob_api_key"] = os.getenv("CLOB_API_KEY", data.get("clob_api_key"))
        data["clob_api_secret"] = os.getenv("CLOB_API_SECRET", data.get("clob_api_secret"))
        data["clob_api_passphrase"] = os.getenv("CLOB_API_PASSPHRASE", data.get("clob_api_passphrase"))
        data["clob_funder"] = os.getenv("CLOB_FUNDER", data.get("clob_funder"))
        
        # Filter data to only include valid fields
        valid_fields = cls.__dataclass_fields__.keys()
        filtered_data = {k: v for k, v in data.items() if k in valid_fields and v is not None}
        
        return cls(**filtered_data)
