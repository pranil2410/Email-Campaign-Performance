import pandas as pd
import numpy as np
import logging
import os
from sklearn.ensemble import IsolationForest
from sqlalchemy import create_engine, text
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

def run_anomaly_detection(db_path: str = "database/email_marketing.db"):
    """Identifies behavioral anomalies using rule-based filters and Isolation Forest."""
    logger.info(f"Connecting to database at {db_path} to run anomaly detection...")
    engine = create_engine(f"sqlite:///{db_path}")
    
    # 1. Load data from DB
    with engine.connect() as conn:
        subs_df = pd.read_sql("SELECT * FROM subscribers", conn)
        events_df = pd.read_sql("SELECT * FROM email_events", conn)
        conv_df = pd.read_sql("SELECT * FROM conversions", conn)
        segments_df = pd.read_sql("SELECT * FROM subscriber_segments", conn)
        
    logger.info(f"Loaded {len(subs_df)} subscribers and {len(events_df)} events for anomaly detection.")
    
    # 2. Rule-Based Anomaly 1: Click Spikes (Excessive Clicks per campaign - Bot detection)
    # Group events by subscriber and campaign to check click frequency
    # (Since our event logs might have duplicate clicks injected for bots)
    click_spikes = events_df.groupby(["subscriber_id", "campaign_id"]).agg(
        click_count=("clicked", "sum"),
        open_count=("opened", "sum")
    ).reset_index()
    
    # Flag bot clicks (e.g., > 10 clicks in a single campaign)
    bot_clicks = click_spikes[click_spikes["click_count"] > 10]
    bot_subs_set = set(bot_clicks["subscriber_id"])
    logger.info(f"Rule-based detection: Found {len(bot_subs_set)} subscribers showing bot click behavior (>10 clicks/campaign).")
    
    # Rule-Based Anomaly 2: High Bounce Rates (e.g., bounce rate > 80% for users sent >= 3 campaigns)
    sent_bounces = events_df.groupby("subscriber_id").agg(
        sent_count=("campaign_id", "count"),
        bounce_count=("bounce", "sum")
    ).reset_index()
    sent_bounces["bounce_rate"] = sent_bounces["bounce_count"] / sent_bounces["sent_count"]
    high_bouncers = sent_bounces[(sent_bounces["bounce_rate"] > 0.8) & (sent_bounces["sent_count"] >= 3)]
    high_bouncer_set = set(high_bouncers["subscriber_id"])
    logger.info(f"Rule-based detection: Found {len(high_bouncer_set)} subscribers with bounce rate > 80%.")
    
    # 3. Machine Learning-Based Anomaly Detection (Isolation Forest)
    # Features: age, engagement_score, recency, frequency, monetary
    # We merge all features
    ml_features_df = segments_df.merge(subs_df[["subscriber_id", "age"]], on="subscriber_id", how="left")
    
    # Fill any null values
    ml_features_df["monetary"] = ml_features_df["monetary"].fillna(0.0)
    ml_features_df["engagement_score"] = ml_features_df["engagement_score"].fillna(0.0)
    
    feature_cols = ["age", "engagement_score", "recency", "frequency", "monetary"]
    X = ml_features_df[feature_cols].copy()
    
    # Fit Isolation Forest
    # contamination rate is set to 2% (expected anomaly proportion)
    clf = IsolationForest(n_estimators=150, contamination=0.02, random_state=42)
    clf.fit(X)
    ml_features_df["anomaly_score"] = clf.decision_function(X)
    ml_features_df["ml_flag"] = clf.predict(X)  # -1 for anomaly, 1 for normal
    
    ml_anomalies = ml_features_df[ml_features_df["ml_flag"] == -1]
    ml_anomaly_set = set(ml_anomalies["subscriber_id"])
    logger.info(f"ML Isolation Forest: Flagged {len(ml_anomalies)} subscribers as multivariate outliers (2% contamination).")
    
    # 4. Consolidate and Categorize Flagged Anomalies
    all_anomaly_subs = bot_subs_set.union(high_bouncer_set).union(ml_anomaly_set)
    logger.info(f"Consolidated: Identified {len(all_anomaly_subs)} unique anomalous subscribers.")
    
    flagged_records = []
    for sub_id in all_anomaly_subs:
        # Get metadata
        sub_info = subs_df[subs_df["subscriber_id"] == sub_id].iloc[0]
        seg_info = segments_df[segments_df["subscriber_id"] == sub_id].iloc[0]
        
        # Reasons
        reasons = []
        if sub_id in bot_subs_set:
            max_clicks = bot_clicks[bot_clicks["subscriber_id"] == sub_id]["click_count"].max()
            reasons.append(f"Bot Click Activity (Max clicks/campaign: {max_clicks})")
        if sub_id in high_bouncer_set:
            b_rate = sent_bounces[sent_bounces["subscriber_id"] == sub_id].iloc[0]["bounce_rate"]
            reasons.append(f"High Bounce Rate ({b_rate:.2%})")
        if sub_id in ml_anomaly_set:
            ml_score = ml_features_df[ml_features_df["subscriber_id"] == sub_id].iloc[0]["anomaly_score"]
            reasons.append(f"ML Multivariate Outlier (Isolation Forest Score: {ml_score:.4f})")
            
        flagged_records.append({
            "subscriber_id": sub_id,
            "email": sub_info["email"],
            "age": int(sub_info["age"]),
            "city": sub_info["city"],
            "engagement_score": float(seg_info["engagement_score"]),
            "recency": float(seg_info["recency"]),
            "frequency": int(seg_info["frequency"]),
            "monetary": float(seg_info["monetary"]),
            "anomaly_reason": " | ".join(reasons)
        })
        
    flagged_df = pd.DataFrame(flagged_records)
    
    # Ensure reports folder exists
    os.makedirs("reports", exist_ok=True)
    
    if not flagged_df.empty:
        # Save to CSV
        flagged_df.to_csv("reports/flagged_anomalies.csv", index=False)
        logger.info(f"Saved {len(flagged_df)} anomalies to reports/flagged_anomalies.csv")
        
        # Write back to Database
        logger.info("Writing flagged anomalies to database...")
        with engine.connect() as conn:
            conn.execute(text("DROP TABLE IF EXISTS flagged_anomalies"))
            flagged_df.to_sql("flagged_anomalies", con=engine, if_exists="replace", index=False)
            conn.commit()
            
        logger.info("Database flagged_anomalies table created successfully.")
    else:
        logger.warning("No anomalies identified to export.")
        # Create empty table in DB
        with engine.connect() as conn:
            conn.execute(text("DROP TABLE IF EXISTS flagged_anomalies"))
            conn.execute(text("""
                CREATE TABLE flagged_anomalies (
                    subscriber_id TEXT PRIMARY KEY,
                    email TEXT,
                    age INTEGER,
                    city TEXT,
                    engagement_score REAL,
                    recency REAL,
                    frequency INTEGER,
                    monetary REAL,
                    anomaly_reason TEXT
                )
            """))
            conn.commit()

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    run_anomaly_detection()
