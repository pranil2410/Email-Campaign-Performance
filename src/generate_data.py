import os
import random
import csv
import uuid
from datetime import datetime, timedelta
from typing import List, Tuple

# Set random seed for reproducibility
random.seed(42)

# Configuration
NUM_SUBSCRIBERS = 52000
NUM_CAMPAIGNS = 12
TOTAL_EVENTS_TARGET = 110000

CITIES = [
    "New York", "Los Angeles", "Chicago", "Houston", "Phoenix", 
    "Philadelphia", "San Antonio", "San Diego", "Dallas", "San Jose"
]

CITY_INCONSISTENCIES = {
    "New York": ["New York", "NY", "NYC", "nyc", "New York City"],
    "Los Angeles": ["Los Angeles", "LA", "la", "L.A."],
    "Chicago": ["Chicago", "Chi", "chi-town"],
    "San Diego": ["San Diego", "SD", "s.d."],
    "Dallas": ["Dallas", "dallas", "DAL"]
}

GENDERS = ["M", "F", "O", ""]

def generate_subscribers(num_subs: int) -> Tuple[List[dict], List[str]]:
    """Generates subscriber database with realistic cleaning issues."""
    subscribers = []
    subscriber_ids = []
    
    start_date = datetime(2024, 1, 1)
    
    print(f"Generating {num_subs} subscriber records...")
    
    for i in range(num_subs):
        sub_id = f"SUB{i+1:05d}"
        subscriber_ids.append(sub_id)
        
        # Email generation
        username = f"user_{sub_id.lower()}"
        domain = random.choice(["gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "company.net", "edu.org"])
        email = f"{username}@{domain}"
        
        # Inject invalid emails (approx 1.5%)
        if random.random() < 0.015:
            invalid_type = random.choice([
                f"{username}@",              # missing domain
                f"@{domain}",                # missing username
                f"{username}@{domain} ",     # trailing space
                f"{username} @{domain}",     # space inside
                f"{username}.{domain}",      # missing @
                f"{username}@@{domain}"      # double @
            ])
            email = invalid_type
            
        # Age generation (18 to 80)
        age = random.randint(18, 80)
        # Inject age outliers (approx 1%)
        if random.random() < 0.01:
            age = random.choice([-1, -15, 120, 150, None])
            
        # Gender
        gender = random.choices(GENDERS, weights=[45, 45, 8, 2])[0]
        
        # City with inconsistencies
        city = random.choice(CITIES)
        if city in CITY_INCONSISTENCIES and random.random() < 0.25:
            city = random.choice(CITY_INCONSISTENCIES[city])
            
        # Signup Date
        days_offset = random.randint(0, 730) # over 2 years
        signup_date = (start_date + timedelta(days=days_offset)).strftime("%Y-%m-%d")
        
        subscribers.append({
            "subscriber_id": sub_id,
            "email": email,
            "age": age,
            "gender": gender,
            "city": city,
            "signup_date": signup_date
        })
        
    # Inject Duplicate Subscribers (approx 1%)
    # Exact duplicates and duplicates with different signup dates
    duplicates_count = int(num_subs * 0.01)
    for _ in range(duplicates_count):
        dup_base = random.choice(subscribers)
        dup_sub = dup_base.copy()
        
        # Either exact duplicate or change date
        if random.random() < 0.5:
            # Different ID, same email (duplicate user entry)
            dup_sub["subscriber_id"] = f"SUB{len(subscribers)+1:05d}"
            # Keep email, change date to represent a re-signup
            old_date = datetime.strptime(dup_sub["signup_date"], "%Y-%m-%d")
            dup_sub["signup_date"] = (old_date + timedelta(days=30)).strftime("%Y-%m-%d")
        else:
            # Exact duplicate record
            pass
            
        subscribers.append(dup_sub)
        
    # Inject records with missing subscriber_id/emails (corrupted records)
    for _ in range(50):
        corrupted = {
            "subscriber_id": random.choice(["", None, f"SUB{len(subscribers)+1:05d}"]),
            "email": random.choice(["", None, "corrupt@email.com"]),
            "age": random.randint(20, 50),
            "gender": "M",
            "city": "Chicago",
            "signup_date": "2025-01-01"
        }
        subscribers.append(corrupted)
        
    return subscribers, subscriber_ids

def generate_campaigns() -> List[dict]:
    """Generates promotional and newsletter campaigns with A/B variants."""
    campaigns = []
    start_date = datetime(2024, 3, 1)
    
    # We will generate 6 campaign pairs (total 12 campaigns: A/B variants)
    campaign_types = [
        "Welcome_Discount",
        "Spring_Sale",
        "Summer_Clearance",
        "Product_Newsletter",
        "Black_Friday_VIP",
        "Holiday_Gift_Guide"
    ]
    
    for idx, name in enumerate(campaign_types):
        c_date = start_date + timedelta(days=idx * 60)
        c_id_a = f"CAMP{idx+1:02d}A"
        c_id_b = f"CAMP{idx+1:02d}B"
        
        campaigns.append({
            "campaign_id": c_id_a,
            "campaign_name": f"{name} - Variant A",
            "send_date": c_date.strftime("%Y-%m-%d"),
            "variant": "A"
        })
        campaigns.append({
            "campaign_id": c_id_b,
            "campaign_name": f"{name} - Variant B",
            "send_date": (c_date + timedelta(days=1)).strftime("%Y-%m-%d"), # sent next day
            "variant": "B"
        })
        
    return campaigns

def generate_interactions_and_conversions(
    subscribers: List[dict], 
    campaigns: List[dict]
) -> Tuple[List[dict], List[dict]]:
    """Generates email events (open, click, bounce) and conversions with realistic distributions."""
    events = []
    conversions = []
    
    print("Generating events and conversions...")
    
    # We will simulate engagement behaviors based on age and campaign variant.
    # Variant B generally performs 5-10% better.
    # Younger users (18-35) have higher conversion rates.
    # VIP/highly active users will emerge based on consistent engagement.
    
    # Filter subscribers to get valid IDs
    valid_subs = [s for s in subscribers if s.get("subscriber_id") and s.get("email")]
    
    # Let's target approximately 110,000 interactions
    # Each campaign reaches a subset of subscribers
    for camp in campaigns:
        camp_id = camp["campaign_id"]
        variant = camp["variant"]
        
        # Segment response boosts
        open_boost = 0.05 if variant == "B" else 0.0
        click_boost = 0.03 if variant == "B" else 0.0
        conv_boost = 0.02 if variant == "B" else 0.0
        
        # Select target size (each campaign reaches 20% to 50% of the active subscribers)
        sample_pct = random.uniform(0.2, 0.4)
        targeted_subs = random.sample(valid_subs, int(len(valid_subs) * sample_pct))
        
        for sub in targeted_subs:
            sub_id = sub["subscriber_id"]
            
            # Skip generator if subscriber signup date is after campaign send date
            sub_signup = datetime.strptime(sub["signup_date"], "%Y-%m-%d")
            camp_send = datetime.strptime(camp["send_date"], "%Y-%m-%d")
            if sub_signup > camp_send:
                continue
                
            # Baseline probabilities
            bounce_prob = 0.015
            open_prob = 0.22 + open_boost
            click_prob = 0.04 + click_boost
            conv_prob = 0.12 + conv_boost
            
            # Demographic adjustments
            age = sub.get("age")
            if isinstance(age, (int, float)):
                if 18 <= age <= 25:
                    open_prob -= 0.02
                    click_prob += 0.01
                    conv_prob += 0.03
                elif 26 <= age <= 35:
                    open_prob += 0.03
                    click_prob += 0.02
                    conv_prob += 0.04
                elif age > 50:
                    open_prob += 0.05
                    click_prob -= 0.015
                    conv_prob -= 0.04
                    
            # Determine outcomes
            is_bounce = random.random() < bounce_prob
            is_open = False
            is_click = False
            is_converted = False
            revenue = 0.0
            
            if not is_bounce:
                is_open = random.random() < open_prob
                if is_open:
                    is_click = random.random() < (click_prob / open_prob)
                    if is_click:
                        is_converted = random.random() < conv_prob
                        if is_converted:
                            revenue = round(random.uniform(15.00, 150.00), 2)
            
            events.append({
                "subscriber_id": sub_id,
                "campaign_id": camp_id,
                "opened": 1 if is_open else 0,
                "clicked": 1 if is_click else 0,
                "bounce": 1 if is_bounce else 0
            })
            
            if is_converted:
                conversions.append({
                    "subscriber_id": sub_id,
                    "campaign_id": camp_id,
                    "converted": 1,
                    "revenue": revenue
                })
                
    # Inject Anomaly: Bot accounts (High click count spikes)
    # A few subscribers click multiple campaigns dozens of times
    bot_subs = random.sample(valid_subs, 12)
    print(f"Injecting bot anomalies for {len(bot_subs)} subscribers...")
    for bot in bot_subs:
        bot_id = bot["subscriber_id"]
        # Generate extreme click spikes for a couple of campaigns
        for _ in range(random.randint(2, 4)):
            camp = random.choice(campaigns)
            # Add 25-60 duplicate clicked entries in the email event logs for this bot
            # (or we simulate click events)
            click_count = random.randint(30, 80)
            for _ in range(click_count):
                events.append({
                    "subscriber_id": bot_id,
                    "campaign_id": camp["campaign_id"],
                    "opened": 1,
                    "clicked": 1,
                    "bounce": 0
                })
                
    # Inject Anomaly: Bounce anomaly (bounces where open/click are 1)
    for _ in range(100):
        sub = random.choice(valid_subs)
        camp = random.choice(campaigns)
        events.append({
            "subscriber_id": sub["subscriber_id"],
            "campaign_id": camp["campaign_id"],
            "opened": 1,
            "clicked": 1,
            "bounce": 1
        })
        
    return events, conversions

def save_csv(data: List[dict], filepath: str, fieldnames: List[str]):
    """Helper to save data lists to CSV file."""
    with open(filepath, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)
    print(f"Saved {len(data)} records to {filepath}")

def main():
    print("Starting Synthetic Data Generation...")
    
    # Ensure data directory exists
    os.makedirs("data", exist_ok=True)
    
    subscribers, subscriber_ids = generate_subscribers(NUM_SUBSCRIBERS)
    campaigns = generate_campaigns()
    events, conversions = generate_interactions_and_conversions(subscribers, campaigns)
    
    # Save files
    save_csv(
        subscribers, 
        "data/subscribers.csv", 
        ["subscriber_id", "email", "age", "gender", "city", "signup_date"]
    )
    save_csv(
        campaigns, 
        "data/campaigns.csv", 
        ["campaign_id", "campaign_name", "send_date", "variant"]
    )
    save_csv(
        events, 
        "data/email_events.csv", 
        ["subscriber_id", "campaign_id", "opened", "clicked", "bounce"]
    )
    save_csv(
        conversions, 
        "data/conversions.csv", 
        ["subscriber_id", "campaign_id", "converted", "revenue"]
    )
    
    print("Data generation finished successfully.")

if __name__ == "__main__":
    main()
