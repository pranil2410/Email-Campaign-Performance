import pandas as pd
import numpy as np
import logging
from scipy import stats
from statsmodels.stats.proportion import proportions_ztest
from sqlalchemy import create_engine, text
from typing import Dict, Any, List, Tuple

logger = logging.getLogger(__name__)

def run_z_test(count_a: int, nobs_a: int, count_b: int, nobs_b: int) -> Tuple[float, float, float]:
    """Performs a two-proportion Z-test.
    
    Returns:
        lift (%), z_stat, p_value
    """
    rate_a = count_a / nobs_a if nobs_a > 0 else 0
    rate_b = count_b / nobs_b if nobs_b > 0 else 0
    
    lift = ((rate_b - rate_a) / rate_a * 100) if rate_a > 0 else 0.0
    
    if nobs_a == 0 or nobs_b == 0 or count_a == 0 or count_b == 0:
        return lift, 0.0, 1.0
        
    counts = np.array([count_b, count_a])
    nobs = np.array([nobs_b, nobs_a])
    
    z_stat, p_val = proportions_ztest(counts, nobs, alternative="two-sided")
    return lift, float(z_stat), float(p_val)

def run_chi_square_test(conv_a: int, total_a: int, conv_b: int, total_b: int) -> Tuple[float, float, float]:
    """Performs a Chi-Square test of independence on conversions contingency table.
    
    Returns:
        lift (%), chi2_stat, p_value
    """
    rate_a = conv_a / total_a if total_a > 0 else 0
    rate_b = conv_b / total_b if total_b > 0 else 0
    
    lift = ((rate_b - rate_a) / rate_a * 100) if rate_a > 0 else 0.0
    
    non_conv_a = total_a - conv_a
    non_conv_b = total_b - conv_b
    
    contingency_table = [
        [conv_a, non_conv_a],
        [conv_b, non_conv_b]
    ]
    
    # If any cell is extremely low (e.g. 0), return p_val = 1
    if conv_a == 0 or conv_b == 0 or total_a == 0 or total_b == 0:
        return lift, 0.0, 1.0
        
    chi2, p_val, dof, expected = stats.chi2_contingency(contingency_table)
    return lift, float(chi2), float(p_val)

def get_recommendation(metric: str, lift: float, p_val: float, sig: bool) -> str:
    """Generates business recommendations based on statistical significance and lift direction."""
    if not sig:
        return f"No statistically significant difference in {metric}. The observed lift of {lift:.2f}% is likely due to random variation. Recommendation: Run the test longer or keep the control (Variant A)."
        
    if lift > 0:
        return f"Variant B statistically significantly improved {metric} by {lift:.2f}% (p-val: {p_val:.4f}). Recommendation: Adopt Variant B for all subscribers."
    else:
        return f"Variant B statistically significantly decreased {metric} by {abs(lift):.2f}% (p-val: {p_val:.4f}). Recommendation: Reject Variant B and retain Variant A."

def analyze_ab_tests(db_path: str = "database/email_marketing.db") -> List[Dict[str, Any]]:
    """Loads database, runs statistical tests, creates recommendations, and stores back in DB."""
    logger.info(f"Connecting to database at {db_path} to run A/B Testing...")
    engine = create_engine(f"sqlite:///{db_path}")
    
    # 1. Load data
    with engine.connect() as conn:
        camps_df = pd.read_sql("SELECT * FROM campaigns", conn)
        events_df = pd.read_sql("SELECT * FROM email_events", conn)
        conv_df = pd.read_sql("SELECT * FROM conversions", conn)
        
    # 2. Pair campaigns by name base (excluding Variant A/B suffix)
    # E.g. "Welcome_Discount - Variant A" and "Welcome_Discount - Variant B"
    # Or extract prefix via regex
    camps_df["campaign_group"] = camps_df["campaign_name"].str.replace(" - Variant A", "").str.replace(" - Variant B", "")
    
    # Find matching pairs
    pairs = []
    groups = camps_df.groupby("campaign_group")
    for group_name, df_g in groups:
        if len(df_g) >= 2:
            camp_a = df_g[df_g["variant"] == "A"]
            camp_b = df_g[df_g["variant"] == "B"]
            if not camp_a.empty and not camp_b.empty:
                pairs.append({
                    "group_name": group_name,
                    "camp_id_a": camp_a.iloc[0]["campaign_id"],
                    "camp_id_b": camp_b.iloc[0]["campaign_id"]
                })
                
    results = []
    
    # 3. For each pair, run tests
    for p in pairs:
        g_name = p["group_name"]
        id_a, id_b = p["camp_id_a"], p["camp_id_b"]
        
        # Events stats
        events_a = events_df[events_df["campaign_id"] == id_a]
        events_b = events_df[events_df["campaign_id"] == id_b]
        
        sent_a = len(events_a)
        sent_b = len(events_b)
        
        bounces_a = events_a["bounce"].sum()
        bounces_b = events_b["bounce"].sum()
        
        # Delivered
        del_a = sent_a - bounces_a
        del_b = sent_b - bounces_b
        
        opens_a = events_a["opened"].sum()
        opens_b = events_b["opened"].sum()
        
        clicks_a = events_a["clicked"].sum()
        clicks_b = events_b["clicked"].sum()
        
        # Conversions
        convs_a = conv_df[conv_df["campaign_id"] == id_a]["converted"].sum()
        convs_b = conv_df[conv_df["campaign_id"] == id_b]["converted"].sum()
        
        # Calculate Rates
        open_rate_a = opens_a / del_a if del_a > 0 else 0
        open_rate_b = opens_b / del_b if del_b > 0 else 0
        
        ctr_a = clicks_a / del_a if del_a > 0 else 0
        ctr_b = clicks_b / del_b if del_b > 0 else 0
        
        conv_rate_a = convs_a / opens_a if opens_a > 0 else 0  # Conversion rate based on openers
        conv_rate_b = convs_b / opens_b if opens_b > 0 else 0
        
        # Stat tests
        # Open Rate (Z-Test)
        o_lift, o_z, o_p = run_z_test(opens_a, del_a, opens_b, del_b)
        o_sig = o_p < 0.05
        o_winner = "Variant B" if (o_sig and o_lift > 0) else ("Variant A" if (o_sig and o_lift < 0) else "Draw")
        
        # CTR (Z-Test)
        c_lift, c_z, c_p = run_z_test(clicks_a, del_a, clicks_b, del_b)
        c_sig = c_p < 0.05
        c_winner = "Variant B" if (c_sig and c_lift > 0) else ("Variant A" if (c_sig and c_lift < 0) else "Draw")
        
        # Conversion Rate (Chi-Square contingency)
        conv_lift, conv_chi2, conv_p = run_chi_square_test(convs_a, opens_a, convs_b, opens_b)
        conv_sig = conv_p < 0.05
        conv_winner = "Variant B" if (conv_sig and conv_lift > 0) else ("Variant A" if (conv_sig and conv_lift < 0) else "Draw")
        
        # Recommendations
        rec_open = get_recommendation("Open Rate", o_lift, o_p, o_sig)
        rec_click = get_recommendation("CTR", c_lift, c_p, c_sig)
        rec_conv = get_recommendation("Conversion Rate", conv_lift, conv_p, conv_sig)
        
        summary_rec = ""
        if conv_sig and conv_lift > 0:
            summary_rec = "Adopt Variant B: Statistically significant improvement in conversion rates."
        elif c_sig and c_lift > 0:
            summary_rec = "Adopt Variant B: Significant click-through improvement, conversion shows positive direction."
        elif o_sig and o_lift > 0:
            summary_rec = "Adopt Variant B: Better subject line/open performance, but conversion remains unchanged."
        else:
            summary_rec = "Retain Variant A: Variant B shows no statistically significant improvements in key metrics."
            
        results.append({
            "campaign_group": g_name,
            "campaign_id_a": id_a,
            "campaign_id_b": id_b,
            "sent_a": int(sent_a),
            "sent_b": int(sent_b),
            "open_rate_a": float(open_rate_a),
            "open_rate_b": float(open_rate_b),
            "open_lift_pct": float(o_lift),
            "open_p_value": float(o_p),
            "open_winner": o_winner,
            "ctr_a": float(ctr_a),
            "ctr_b": float(ctr_b),
            "click_lift_pct": float(c_lift),
            "click_p_value": float(c_p),
            "click_winner": c_winner,
            "conversion_rate_a": float(conv_rate_a),
            "conversion_rate_b": float(conv_rate_b),
            "conv_lift_pct": float(conv_lift),
            "conv_p_value": float(conv_p),
            "conv_winner": conv_winner,
            "summary_recommendation": summary_rec,
            "open_recommendation_detail": rec_open,
            "click_recommendation_detail": rec_click,
            "conv_recommendation_detail": rec_conv
        })
        
    # 4. Save results to Database
    results_df = pd.DataFrame(results)
    if not results_df.empty:
        logger.info("Saving A/B test results to database...")
        with engine.connect() as conn:
            conn.execute(text("DROP TABLE IF EXISTS ab_test_results"))
            results_df.to_sql("ab_test_results", con=engine, if_exists="replace", index=False)
            conn.commit()
            
        logger.info(f"Successfully processed {len(results)} A/B test campaign pairs.")
    else:
        logger.warning("No paired campaigns found for A/B testing analysis.")
        
    return results

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    r = analyze_ab_tests()
    for row in r[:2]:
        print(f"\nCampaign Group: {row['campaign_group']}")
        print(f"  Open Rate: A={row['open_rate_a']:.2%}, B={row['open_rate_b']:.2%} | Lift={row['open_lift_pct']:.2f}% | Winner={row['open_winner']}")
        print(f"  CTR:       A={row['ctr_a']:.2%}, B={row['ctr_b']:.2%} | Lift={row['click_lift_pct']:.2f}% | Winner={row['click_winner']}")
        print(f"  Conversion:A={row['conversion_rate_a']:.2%}, B={row['conversion_rate_b']:.2%} | Lift={row['conv_lift_pct']:.2f}% | Winner={row['conv_winner']}")
        print(f"  Rec:       {row['summary_recommendation']}")
