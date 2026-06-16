import pandas as pd
import logging
import os
from typing import Dict

logger = logging.getLogger(__name__)

def extract_clean_data(data_dir: str = "data") -> Dict[str, pd.DataFrame]:
    """Extracts cleaned datasets from the data folder and returns a dictionary of DataFrames.
    
    Args:
        data_dir: Directory containing the clean CSV files.
        
    Returns:
        Dict of string keys and pandas DataFrames.
    """
    logger.info("Extracting cleaned datasets for database ingestion...")
    
    files = {
        "subscribers": "clean_subscribers.csv",
        "campaigns": "campaigns.csv",  # Campaigns generated cleanly from generator
        "email_events": "clean_email_events.csv",
        "conversions": "clean_conversions.csv"
    }
    
    dataframes = {}
    
    for key, filename in files.items():
        filepath = os.path.join(data_dir, filename)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"Clean file not found: {filepath}. Run validation.py first.")
            
        logger.info(f"Extracting {key} from {filepath}...")
        dataframes[key] = pd.read_csv(filepath)
        logger.info(f"Successfully loaded {key} with shape {dataframes[key].shape}")
        
    return dataframes

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    try:
        dfs = extract_clean_data()
        print("Extraction complete. Tables loaded:", list(dfs.keys()))
    except Exception as e:
        logger.error(f"Extraction failed: {e}")
