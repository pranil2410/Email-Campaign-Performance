import pandas as pd
import numpy as np
import logging
from datetime import datetime
from sqlalchemy import create_engine, text

logger = logging.getLogger(__name__)

def compute_age_group(age: int) -> str:
    """Categorizes age into demographic segments."""
    if age <= 25:
        return "18-25"
    elif age <= 35:
        return "26-35"
    elif age <= 50:
        return "36-50"
    else:
        return "50+"

def run_segmentation(db_path: str = "database/email_marketing.db"):
    """Loads subscriber data and interaction events, computes segments, and writes back to DB."""
    logger.info(f"Connecting to database at {db_path} to run segmentation...")
    engine = create_engine(f"sqlite:///{db_path}")
    
    # 1. Load Data from SQLite
    with engine.connect() as conn:
        subs_df = pd.read_sql("SELECT * FROM subscribers", conn)
        events_df = pd.read_sql("SELECT * FROM email_events", conn)
        conv_df = pd.read_sql("SELECT * FROM conversions", conn)
        camps_df = pd.read_sql("SELECT * FROM campaigns", conn)
        
    logger.info(f"Loaded {len(subs_df)} subscribers and {len(events_df)} email events.")
    
    # 2. Compute basic event stats per subscriber
    # Find total campaigns sent to each subscriber (count of events)
    sent_counts = events_df.groupby("subscriber_id")["campaign_id"].count().rename("sent_count")
    open_counts = events_df.groupby("subscriber_id")["opened"].sum().rename("open_count")
    click_counts = events_df.groupby("subscriber_id")["clicked"].sum().rename("click_count")
    bounce_counts = events_df.groupby("subscriber_id")["bounce"].sum().rename("bounce_count")
    
    # Merge event stats
    stats_df = pd.DataFrame(index=subs_df["subscriber_id"])
    stats_df = stats_df.join(sent_counts, how="left").fillna(0)
    stats_df = stats_df.join(open_counts, how="left").fillna(0)
    stats_df = stats_df.join(click_counts, how="left").fillna(0)
    stats_df = stats_df.join(bounce_counts, how="left").fillna(0)
    
    # Merge revenue/conversion stats
    rev_stats = conv_df.groupby("subscriber_id").agg(
        total_revenue=("revenue", "sum"),
        conv_count=("converted", "sum")
    )
    stats_df = stats_df.join(rev_stats, how="left").fillna(0)
    
    # Join subscriber metadata (age, signup_date)
    stats_df = stats_df.join(subs_df.set_index("subscriber_id")[["age", "signup_date"]], how="left")
    
    # 3. Calculate Rates & Engagement Score
    # Open rate: opens / (sent - bounces), clamp to 1.0
    stats_df["delivered_count"] = stats_df["sent_count"] - stats_df["bounce_count"]
    stats_df["open_rate"] = np.where(
        stats_df["delivered_count"] > 0, 
        stats_df["open_count"] / stats_df["delivered_count"], 
        0.0
    )
    stats_df["open_rate"] = stats_df["open_rate"].clip(upper=1.0)
    
    # CTR: clicks / (sent - bounces), clamp to 1.0
    stats_df["ctr"] = np.where(
        stats_df["delivered_count"] > 0, 
        stats_df["click_count"] / stats_df["delivered_count"], 
        0.0
    )
    stats_df["ctr"] = stats_df["ctr"].clip(upper=1.0)
    
    # Engagement Score = (Open Rate * 40) + (CTR * 60). Scale of 0 - 100.
    # Exclude bots/anomalies with high clicks (will handle in anomaly module, but clamp here)
    stats_df["engagement_score"] = (stats_df["open_rate"] * 40.0) + (stats_df["ctr"] * 60.0)
    stats_df["engagement_score"] = stats_df["engagement_score"].clip(upper=100.0)
    
    # 4. Demographic Segmentation
    stats_df["age_group"] = stats_df["age"].apply(compute_age_group)
    
    # 5. Behavioral Segmentation
    # Let's check when they signed up
    # We will assume a reference date which is the max campaign send date + 1 day
    camps_df["send_date_dt"] = pd.to_datetime(camps_df["send_date"])
    ref_date = camps_df["send_date_dt"].max() + pd.Timedelta(days=1)
    if pd.isna(ref_date):
        ref_date = datetime(2025, 12, 31)
        
    stats_df["signup_date_dt"] = pd.to_datetime(stats_df["signup_date"])
    stats_df["days_since_signup"] = (ref_date - stats_df["signup_date_dt"]).dt.days
    
    # Determine recency of interaction:
    # Look at campaigns joined with events to find the date of the latest opened/clicked campaign
    event_campaigns = events_df.merge(camps_df, on="campaign_id")
    # Filter for campaigns with opens/clicks
    interacted_events = event_campaigns[(event_campaigns["opened"] == 1) | (event_campaigns["clicked"] == 1)]
    
    latest_interaction = interacted_events.groupby("subscriber_id")["send_date_dt"].max().rename("latest_interaction_date")
    stats_df = stats_df.join(latest_interaction, how="left")
    stats_df["days_since_interaction"] = (ref_date - stats_df["latest_interaction_date"]).dt.days
    # If no interaction, recency is days since signup
    stats_df["days_since_interaction"] = stats_df["days_since_interaction"].fillna(stats_df["days_since_signup"])
    
    # Define Behavioral Segments:
    # - Highly Engaged: Open rate > 60% and CTR > 15%, sent_count >= 3
    # - Active: Days since interaction <= 60 and open_count > 0, not Highly Engaged
    # - At Risk: Days since interaction is between 61 and 180 and open_count > 0
    # - Dormant: Days since interaction > 180 or open_count == 0
    def categorize_behavioral(row):
        if row["open_count"] == 0:
            return "Dormant"
        if row["open_rate"] >= 0.60 and row["ctr"] >= 0.15 and row["sent_count"] >= 3:
            return "Highly Engaged"
        if row["days_since_interaction"] <= 60:
            return "Active"
        if 60 < row["days_since_interaction"] <= 180:
            return "At Risk"
        return "Dormant"
        
    stats_df["behavioral_segment"] = stats_df.apply(categorize_behavioral, axis=1)
    
    # 6. RFM Segmentation
    # Recency = days_since_interaction (lower is better, so R-score 5 is lowest days_since_interaction)
    # Frequency = open_count + click_count + conv_count (higher is better)
    # Monetary = total_revenue (higher is better)
    
    # We will compute scores (1 to 5) based on quantiles.
    # Note: If many values are identical (like monetary = 0), we use rank or handle duplicates in qcut.
    
    # Recency Score: lower days_since_interaction -> higher score
    try:
        stats_df["r_score"] = pd.qcut(stats_df["days_since_interaction"], q=5, labels=[5, 4, 3, 2, 1], duplicates="drop")
    except ValueError:
        # Fallback if qcut fails due to duplicate edges
        stats_df["r_score"] = pd.cut(stats_df["days_since_interaction"], bins=5, labels=[5, 4, 3, 2, 1])
        
    # Frequency Score: higher open_count/click_count/conv_count -> higher score
    total_activity = stats_df["open_count"] + stats_df["click_count"] + stats_df["conv_count"]
    stats_df["activity_metric"] = total_activity
    try:
        stats_df["f_score"] = pd.qcut(total_activity, q=5, labels=[1, 2, 3, 4, 5], duplicates="drop")
    except ValueError:
        stats_df["f_score"] = pd.cut(total_activity, bins=5, labels=[1, 2, 3, 4, 5])
        
    # Monetary Score: higher total_revenue -> higher score
    # Many users have 0 revenue. We will separate non-zero and zero revenue users.
    stats_df["m_score"] = 1
    has_rev = stats_df["total_revenue"] > 0
    if has_rev.sum() > 0:
        try:
            m_scores_nonzero = pd.qcut(stats_df.loc[has_rev, "total_revenue"], q=4, labels=[2, 3, 4, 5])
            stats_df.loc[has_rev, "m_score"] = m_scores_nonzero
        except ValueError:
            stats_df.loc[has_rev, "m_score"] = 3  # default average for positive revenue if qcut fails
            
    # Convert scores to numeric
    stats_df["r_score"] = stats_df["r_score"].astype(int)
    stats_df["f_score"] = stats_df["f_score"].astype(int)
    stats_df["m_score"] = stats_df["m_score"].astype(int)
    
    # Calculate RFM Segment Label
    # VIP: high scores across R, F, M (average RFM >= 4.0 and monetary > 0)
    # Loyal: high frequency and recency, moderate monetary (R >= 3, F >= 4)
    # Potential: new/active but low frequency/monetary (R >= 4, F < 3)
    # Churn Risk: low recency but high past frequency/monetary (R <= 2, F >= 3)
    # Idle/Unengaged: low scores across all (others)
    
    def categorize_rfm(row):
        r, f, m = row["r_score"], row["f_score"], row["m_score"]
        avg_rfm = (r + f + m) / 3.0
        
        if avg_rfm >= 4.0 and row["total_revenue"] > 0:
            return "VIP"
        elif r >= 3 and f >= 4:
            return "Loyal"
        elif r >= 4 and f < 3:
            return "Potential"
        elif r <= 2 and f >= 3:
            return "Churn Risk"
        else:
            return "Idle/Unengaged"
            
    stats_df["rfm_segment"] = stats_df.apply(categorize_rfm, axis=1)
    
    # 7. Prepare final segments table
    segments_to_db = stats_df[[
        "age_group", 
        "behavioral_segment", 
        "rfm_segment", 
        "engagement_score",
        "days_since_interaction",
        "activity_metric",
        "total_revenue"
    ]].reset_index()
    
    segments_to_db = segments_to_db.rename(columns={
        "days_since_interaction": "recency",
        "activity_metric": "frequency",
        "total_revenue": "monetary"
    })
    
    # Write back to DB
    logger.info("Writing segments data to database...")
    with engine.connect() as conn:
        # Drop table if exists
        conn.execute(text("DROP TABLE IF EXISTS subscriber_segments"))
        segments_to_db.to_sql("subscriber_segments", con=engine, if_exists="replace", index=False)
        # Create primary key index
        conn.execute(text("CREATE UNIQUE INDEX ix_sub_seg_sub_id ON subscriber_segments (subscriber_id)"))
        conn.commit()
        
    logger.info(f"Segmentation table created with {len(segments_to_db)} subscriber records.")
    
    # Log segment distribution summary
    logger.info("Behavioral segment counts:\n" + str(segments_to_db["behavioral_segment"].value_counts()))
    logger.info("RFM segment counts:\n" + str(segments_to_db["rfm_segment"].value_counts()))

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    run_segmentation()
