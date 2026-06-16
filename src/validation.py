import pandas as pd
import re
import os
import json
import logging
from typing import Tuple, Dict, Any

# Configure logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# Email validation regex
EMAIL_REGEX = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")

CITY_MAP = {
    # New York mapping
    "ny": "New York",
    "nyc": "New York",
    "new york city": "New York",
    # Los Angeles mapping
    "la": "Los Angeles",
    "l.a.": "Los Angeles",
    # Chicago mapping
    "chi": "Chicago",
    "chi-town": "Chicago",
    # San Diego mapping
    "sd": "San Diego",
    "s.d.": "San Diego",
    # Dallas mapping
    "dal": "Dallas",
}

def clean_email(email_val: Any) -> str:
    """Cleans and standardizes an email address string. Returns empty string if invalid."""
    if pd.isna(email_val) or not isinstance(email_val, str):
        return ""
    email_str = email_val.strip().lower()
    # Remove interior spaces if any
    email_str = email_str.replace(" ", "")
    return email_str

def is_valid_email(email_str: str) -> bool:
    """Checks if the email matches the regex pattern."""
    if not email_str:
        return False
    return bool(EMAIL_REGEX.match(email_str))

def standardize_city(city_val: Any) -> str:
    """Maps inconsistent city abbreviations to standardized names."""
    if pd.isna(city_val) or not isinstance(city_val, str):
        return "Unknown"
    
    city_str = city_val.strip().lower()
    # Strip dots
    city_clean = city_str.replace(".", "")
    
    # Check map
    if city_clean in CITY_MAP:
        return CITY_MAP[city_clean]
        
    # Standardize capitalization
    return city_val.strip().title()

def clean_subscribers(filepath: str) -> Tuple[pd.DataFrame, Dict[str, Any]]:
    """Loads, cleans, and validates subscriber data.
    
    Returns:
        Cleaned DataFrame and a dictionary containing data quality metrics.
    """
    logger.info(f"Loading raw subscribers from {filepath}...")
    df = pd.read_csv(filepath)
    
    metrics = {
        "initial_record_count": len(df),
        "missing_ids_removed": 0,
        "duplicates_removed": 0,
        "invalid_emails_removed": 0,
        "age_imputed": 0,
        "cities_standardized": 0,
        "final_clean_count": 0
    }
    
    # 1. Drop rows with missing subscriber_id
    initial_len = len(df)
    df = df.dropna(subset=["subscriber_id"])
    df = df[df["subscriber_id"].astype(str).str.strip() != ""]
    metrics["missing_ids_removed"] = initial_len - len(df)
    
    # 2. Handle duplicates (keep latest signup_date)
    # Convert signup_date to datetime for sorting
    df["signup_date_dt"] = pd.to_datetime(df["signup_date"], errors="coerce")
    # Sort by signup_date descending, so drop_duplicates keeps the latest signup
    df = df.sort_values(by="signup_date_dt", ascending=False)
    
    initial_len = len(df)
    # Deduplicate on email (clean first to catch duplicates like 'User@gmail.com' and 'user@gmail.com')
    df["clean_email"] = df["email"].apply(clean_email)
    df = df.drop_duplicates(subset=["clean_email"], keep="first")
    metrics["duplicates_removed"] = initial_len - len(df)
    
    # 3. Validate email addresses
    initial_len = len(df)
    df["email_valid"] = df["clean_email"].apply(is_valid_email)
    df = df[df["email_valid"] == True]
    df["email"] = df["clean_email"] # update email with cleaned version
    df = df.drop(columns=["clean_email", "email_valid"])
    metrics["invalid_emails_removed"] = initial_len - len(df)
    
    # 4. Age Validation & Imputation
    # Force age to numeric
    df["age"] = pd.to_numeric(df["age"], errors="coerce")
    
    # Find valid age distribution for median calculation
    valid_ages = df["age"][(df["age"] >= 18) & (df["age"] <= 100)]
    median_age = int(valid_ages.median()) if len(valid_ages) > 0 else 35
    
    # Flag rows that need age imputation
    anomalous_age_mask = (df["age"].isna()) | (df["age"] < 18) | (df["age"] > 100)
    metrics["age_imputed"] = int(anomalous_age_mask.sum())
    
    # Impute age
    df.loc[anomalous_age_mask, "age"] = median_age
    df["age"] = df["age"].astype(int)
    
    # 5. City standardization
    df["standard_city"] = df["city"].apply(standardize_city)
    # Count changes
    city_changes = (df["standard_city"] != df["city"].fillna("Unknown")).sum()
    metrics["cities_standardized"] = int(city_changes)
    df["city"] = df["standard_city"]
    df = df.drop(columns=["standard_city"])
    
    # Cleanup sorting column
    df = df.drop(columns=["signup_date_dt"])
    
    metrics["final_clean_count"] = len(df)
    
    logger.info(f"Cleaning complete. Cleaned subscribers: {len(df)}")
    return df, metrics

def clean_email_events(filepath: str, clean_subscribers_df: pd.DataFrame) -> pd.DataFrame:
    """Cleans the email events file. Relies on clean subscriber list."""
    logger.info(f"Loading raw email events from {filepath}...")
    df = pd.read_csv(filepath)
    
    # Filter out events for subscribers that were removed during cleaning
    valid_subs = set(clean_subscribers_df["subscriber_id"])
    initial_len = len(df)
    df = df[df["subscriber_id"].isin(valid_subs)]
    logger.info(f"Filtered events. Kept {len(df)} out of {initial_len} events (removed subscribers dropped).")
    
    # Ingest event validation:
    # A bounce cannot open or click. If bounce is 1, open and click should be 0.
    bounce_mask = df["bounce"] == 1
    df.loc[bounce_mask, "opened"] = 0
    df.loc[bounce_mask, "clicked"] = 0
    
    # An open is required for a click. If click is 1 and open is 0, set open to 1.
    click_no_open_mask = (df["clicked"] == 1) & (df["opened"] == 0)
    df.loc[click_no_open_mask, "opened"] = 1
    
    return df

def clean_conversions(filepath: str, clean_subscribers_df: pd.DataFrame) -> pd.DataFrame:
    """Cleans conversions dataset."""
    logger.info(f"Loading raw conversions from {filepath}...")
    df = pd.read_csv(filepath)
    
    # Filter out conversions for subscribers that were removed during cleaning
    valid_subs = set(clean_subscribers_df["subscriber_id"])
    df = df[df["subscriber_id"].isin(valid_subs)]
    
    # Ensure conversions have valid revenue (converted = 1 must have revenue > 0, else revenue = 0)
    df["converted"] = df["converted"].fillna(0).astype(int)
    df["revenue"] = pd.to_numeric(df["revenue"], errors="coerce").fillna(0.0)
    
    no_conv_mask = df["converted"] == 0
    df.loc[no_conv_mask, "revenue"] = 0.0
    
    return df

def run_validation():
    """Main function to run validation and save data quality reports."""
    os.makedirs("reports", exist_ok=True)
    
    sub_df, sub_metrics = clean_subscribers("data/subscribers.csv")
    events_df = clean_email_events("data/email_events.csv", sub_df)
    conversions_df = clean_conversions("data/conversions.csv", sub_df)
    
    # Save clean versions to data directory (prefixed with clean_)
    sub_df.to_csv("data/clean_subscribers.csv", index=False)
    events_df.to_csv("data/clean_email_events.csv", index=False)
    conversions_df.to_csv("data/clean_conversions.csv", index=False)
    
    # Write quality metrics to JSON
    with open("reports/data_quality_report.json", "w") as f:
        json.dump(sub_metrics, f, indent=4)
        
    logger.info("Validation completed. Clean files generated.")

if __name__ == "__main__":
    run_validation()
