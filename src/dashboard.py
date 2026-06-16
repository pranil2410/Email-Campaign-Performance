import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
import os
import logging
from sqlalchemy import create_engine, text

logger = logging.getLogger(__name__)

def generate_dashboard(db_path: str = "database/email_marketing.db"):
    """Generates a professional 2x2 visual dashboard and saves it as a PNG."""
    logger.info("Initializing dashboard plotting engine...")
    engine = create_engine(f"sqlite:///{db_path}")
    
    # 1. Load data
    with engine.connect() as conn:
        camp_kpis = pd.read_sql("SELECT * FROM campaign_kpis ORDER BY send_date", conn)
        seg_kpis = pd.read_sql("SELECT * FROM segment_kpis", conn)
        
        ab_tests = pd.DataFrame()
        if conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='ab_test_results'")).fetchone():
            ab_tests = pd.read_sql("SELECT * FROM ab_test_results", conn)
            
    # Set styling
    sns.set_theme(style="whitegrid")
    plt.rcParams["font.family"] = "sans-serif"
    plt.rcParams["font.sans-serif"] = ["Calibri", "Arial", "DejaVu Sans"]
    
    fig, axes = plt.subplots(2, 2, figsize=(16, 10), dpi=300)
    fig.suptitle("Email Marketing Performance & Audience Analytics", fontsize=18, fontweight="bold", color="#1B365D", y=0.98)
    
    # Palette definition
    primary_color = "#1B365D"  # Navy
    secondary_color = "#4A90E2" # Soft Blue
    accent_color = "#50E3C2"    # Teal
    highlight_color = "#F5A623" # Amber
    coral_color = "#FF6B6B"     # Coral
    
    # --- Subplot 1: Open Rate and CTR Trends ---
    ax1 = axes[0, 0]
    # Clean campaign names for plotting
    camp_kpis["short_name"] = camp_kpis["campaign_name"].str.replace(" - Variant A", " (A)").str.replace(" - Variant B", " (B)")
    
    # Line plots
    ax1.plot(camp_kpis["short_name"], camp_kpis["open_rate"] * 100, marker="o", color=primary_color, linewidth=2.5, label="Open Rate")
    ax1.plot(camp_kpis["short_name"], camp_kpis["ctr"] * 100, marker="s", color=secondary_color, linewidth=2, linestyle="--", label="CTR")
    
    ax1.set_title("Engagement Performance Trends", fontsize=12, fontweight="bold", color=primary_color)
    ax1.set_ylabel("Rate (%)", fontsize=10, fontweight="bold")
    ax1.set_xticklabels(camp_kpis["short_name"], rotation=35, ha="right", fontsize=8)
    ax1.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:.1f}%"))
    ax1.legend(loc="upper right", frameon=True)
    ax1.grid(True, linestyle=":", alpha=0.6)
    
    # --- Subplot 2: Conversion Funnel ---
    ax2 = axes[0, 1]
    # Aggregate sums across campaigns
    total_sent = camp_kpis["delivered"].sum()
    total_opens = camp_kpis["opens"].sum()
    total_clicks = camp_kpis["clicks"].sum()
    total_convs = camp_kpis["conversions"].sum()
    
    funnel_stages = ["Delivered", "Opened", "Clicked", "Converted"]
    funnel_values = [total_sent, total_opens, total_clicks, total_convs]
    
    # Calculate conversion percentage relative to previous step (drop-off) and total
    funnel_pct = [100.0]
    for idx in range(1, len(funnel_values)):
        funnel_pct.append((funnel_values[idx] / funnel_values[0]) * 100)
        
    sns.barplot(x=funnel_values, y=funnel_stages, ax=ax2, palette="Blues_r", hue=funnel_stages, legend=False)
    ax2.set_title("Global Campaign Conversion Funnel", fontsize=12, fontweight="bold", color=primary_color)
    ax2.set_xlabel("Subscriber Actions", fontsize=10, fontweight="bold")
    
    # Annotate bar values & cumulative conversions
    for i, val in enumerate(funnel_values):
        ax2.text(val + (total_sent * 0.01), i, f"{val:,} ({funnel_pct[i]:.1f}%)", va="center", fontweight="bold", color="#333333")
        
    ax2.set_xlim(0, total_sent * 1.25)
    ax2.xaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(x):,}"))
    ax2.grid(False)
    
    # --- Subplot 3: Revenue by RFM Segment ---
    ax3 = axes[1, 0]
    rfm_data = seg_kpis[seg_kpis["segment_type"] == "rfm_segment"].copy()
    rfm_data = rfm_data.sort_values(by="revenue", ascending=False)
    
    sns.barplot(x="segment_value", y="revenue", data=rfm_data, ax=ax3, palette="viridis", hue="segment_value", legend=False)
    ax3.set_title("Revenue Contribution by RFM Segment", fontsize=12, fontweight="bold", color=primary_color)
    ax3.set_xlabel("RFM Cohort", fontsize=10, fontweight="bold")
    ax3.set_ylabel("Total Revenue ($)", fontsize=10, fontweight="bold")
    ax3.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"${y:,.0f}"))
    
    # Annotate bars with currency
    for i, row in enumerate(rfm_data.itertuples()):
        ax3.text(i, row.revenue + (rfm_data["revenue"].max() * 0.01), f"${row.revenue:,.0f}", ha="center", va="bottom", fontsize=9, fontweight="bold")
        
    ax3.set_ylim(0, rfm_data["revenue"].max() * 1.15)
    
    # --- Subplot 4: A/B Testing Lift Comparison ---
    ax4 = axes[1, 1]
    if not ab_tests.empty:
        # We plot the Lift percentages for Open Rate, CTR, and Conversion Rate across campaign pairs
        ab_plot_data = pd.melt(ab_tests, id_vars=["campaign_group"], value_vars=["open_lift_pct", "click_lift_pct", "conv_lift_pct"], 
                               var_name="Metric", value_name="Lift (%)")
        
        ab_plot_data["Metric"] = ab_plot_data["Metric"].map({
            "open_lift_pct": "Open Rate",
            "click_lift_pct": "CTR",
            "conv_lift_pct": "Conversion Rate"
        })
        
        sns.barplot(x="campaign_group", y="Lift (%)", hue="Metric", data=ab_plot_data, ax=ax4, palette="Set2")
        ax4.set_title("A/B Test Lift performance (Variant B vs A)", fontsize=12, fontweight="bold", color=primary_color)
        ax4.set_xlabel("Campaign Group", fontsize=10, fontweight="bold")
        ax4.set_ylabel("Lift (%)", fontsize=10, fontweight="bold")
        ax4.yaxis.set_major_formatter(plt.FuncFormatter(lambda y, _: f"{y:+.1f}%"))
        ax4.axhline(0, color="black", linestyle="--", linewidth=1)
        ax4.legend(title="Metric", loc="lower right", fontsize=8, title_fontsize=9)
        ax4.set_xticklabels(ab_tests["campaign_group"], rotation=15, ha="right")
    else:
        ax4.text(0.5, 0.5, "No A/B test data available", ha="center", va="center", fontsize=14, color="gray")
        ax4.set_title("A/B Test Lift performance", fontsize=12, fontweight="bold", color=primary_color)
        
    plt.tight_layout(rect=[0, 0.03, 1, 0.95])
    
    # Ensure dashboards folder exists
    os.makedirs("dashboards", exist_ok=True)
    
    # Save Image
    plt.savefig("dashboards/dashboard.png", dpi=300, facecolor="white")
    plt.close()
    logger.info("Visual dashboard image created and saved to dashboards/dashboard.png")

if __name__ == "__main__":
    from sqlalchemy import text
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    # Quick fix for text import error
    try:
        generate_dashboard()
    except Exception as e:
        logger.error(f"Dashboard creation failed: {e}")
