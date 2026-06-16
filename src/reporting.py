import pandas as pd
import numpy as np
import os
import json
import logging
import xlsxwriter
from sqlalchemy import create_engine, text
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

def calculate_kpis(db_path: str = "database/email_marketing.db") -> Dict[str, pd.DataFrame]:
    """Calculates overall, campaign, and segment level KPIs and writes them to the DB."""
    logger.info("Computing marketing metrics & KPIs...")
    engine = create_engine(f"sqlite:///{db_path}")
    
    with engine.connect() as conn:
        subs_df = pd.read_sql("SELECT * FROM subscribers", conn)
        camps_df = pd.read_sql("SELECT * FROM campaigns", conn)
        events_df = pd.read_sql("SELECT * FROM email_events", conn)
        conv_df = pd.read_sql("SELECT * FROM conversions", conn)
        segments_df = pd.read_sql("SELECT * FROM subscriber_segments", conn)
        
    # --- 1. Campaign-level KPIs ---
    # Group interactions by campaign
    camp_events = events_df.groupby("campaign_id").agg(
        sent=("subscriber_id", "count"),
        opens=("opened", "sum"),
        clicks=("clicked", "sum"),
        bounces=("bounce", "sum")
    ).reset_index()
    
    # Merge conversions by campaign
    camp_convs = conv_df.groupby("campaign_id").agg(
        conversions=("converted", "sum"),
        revenue=("revenue", "sum")
    ).reset_index()
    
    camp_kpis = camps_df.merge(camp_events, on="campaign_id", how="left").fillna(0)
    camp_kpis = camp_kpis.merge(camp_convs, on="campaign_id", how="left").fillna(0)
    
    # Calculations
    camp_kpis["delivered"] = camp_kpis["sent"] - camp_kpis["bounces"]
    camp_kpis["open_rate"] = np.where(camp_kpis["delivered"] > 0, camp_kpis["opens"] / camp_kpis["delivered"], 0.0)
    camp_kpis["ctr"] = np.where(camp_kpis["delivered"] > 0, camp_kpis["clicks"] / camp_kpis["delivered"], 0.0)
    camp_kpis["ctor"] = np.where(camp_kpis["opens"] > 0, camp_kpis["clicks"] / camp_kpis["opens"], 0.0)
    camp_kpis["conversion_rate"] = np.where(camp_kpis["opens"] > 0, camp_kpis["conversions"] / camp_kpis["opens"], 0.0)
    camp_kpis["bounce_rate"] = np.where(camp_kpis["sent"] > 0, camp_kpis["bounces"] / camp_kpis["sent"], 0.0)
    camp_kpis["aov"] = np.where(camp_kpis["conversions"] > 0, camp_kpis["revenue"] / camp_kpis["conversions"], 0.0)
    
    # Write Campaign KPIs to DB
    logger.info("Writing campaign_kpis to database...")
    with engine.connect() as conn:
        conn.execute(text("DROP TABLE IF EXISTS campaign_kpis"))
        camp_kpis.to_sql("campaign_kpis", con=engine, if_exists="replace", index=False)
        conn.commit()
        
    # --- 2. Segment-level KPIs ---
    # We will compute KPIs for demographic (age_group), behavioral_segment, and rfm_segment
    segment_kpi_dfs = []
    
    # Combine subscriber metadata, segments, events, and conversions
    full_event_df = events_df.merge(segments_df, on="subscriber_id", how="left")
    full_conv_df = conv_df.merge(segments_df, on="subscriber_id", how="left")
    
    for segment_col in ["age_group", "behavioral_segment", "rfm_segment"]:
        # Sub count per segment
        sub_counts = segments_df.groupby(segment_col)["subscriber_id"].count().rename("subscribers")
        
        # Interactions
        seg_events = full_event_df.groupby(segment_col).agg(
            sent=("subscriber_id", "count"),
            opens=("opened", "sum"),
            clicks=("clicked", "sum"),
            bounces=("bounce", "sum")
        )
        
        # Conversions
        seg_convs = full_conv_df.groupby(segment_col).agg(
            conversions=("converted", "sum"),
            revenue=("revenue", "sum")
        )
        
        # Combine
        seg_kpi = pd.DataFrame(index=segments_df[segment_col].unique())
        seg_kpi = seg_kpi.join(sub_counts).join(seg_events).join(seg_convs).fillna(0)
        
        # Calculations
        seg_kpi["delivered"] = seg_kpi["sent"] - seg_kpi["bounces"]
        seg_kpi["open_rate"] = np.where(seg_kpi["delivered"] > 0, seg_kpi["opens"] / seg_kpi["delivered"], 0.0)
        seg_kpi["ctr"] = np.where(seg_kpi["delivered"] > 0, seg_kpi["clicks"] / seg_kpi["delivered"], 0.0)
        seg_kpi["conversion_rate"] = np.where(seg_kpi["opens"] > 0, seg_kpi["conversions"] / seg_kpi["opens"], 0.0)
        seg_kpi["clv"] = np.where(seg_kpi["subscribers"] > 0, seg_kpi["revenue"] / seg_kpi["subscribers"], 0.0)
        
        seg_kpi = seg_kpi.reset_index().rename(columns={"index": "segment_value"})
        seg_kpi["segment_type"] = segment_col
        segment_kpi_dfs.append(seg_kpi)
        
    segment_kpis = pd.concat(segment_kpi_dfs, ignore_index=True)
    
    # Write Segment KPIs to DB
    logger.info("Writing segment_kpis to database...")
    with engine.connect() as conn:
        conn.execute(text("DROP TABLE IF EXISTS segment_kpis"))
        segment_kpis.to_sql("segment_kpis", con=engine, if_exists="replace", index=False)
        conn.commit()
        
    return {"campaign_kpis": camp_kpis, "segment_kpis": segment_kpis}

def export_json_report(db_path: str = "database/email_marketing.db"):
    """Compiles all pipeline statistics into a structured JSON for the web dashboard."""
    logger.info("Compiles stats to reports/dashboard_data.json...")
    engine = create_engine(f"sqlite:///{db_path}")
    
    with engine.connect() as conn:
        # Load tables
        subs_df = pd.read_sql("SELECT * FROM subscribers", conn)
        camps_df = pd.read_sql("SELECT * FROM campaigns", conn)
        events_df = pd.read_sql("SELECT * FROM email_events", conn)
        conv_df = pd.read_sql("SELECT * FROM conversions", conn)
        segments_df = pd.read_sql("SELECT * FROM subscriber_segments", conn)
        camp_kpis_df = pd.read_sql("SELECT * FROM campaign_kpis", conn)
        seg_kpis_df = pd.read_sql("SELECT * FROM segment_kpis", conn)
        
        # Check if ab_test_results and flagged_anomalies exist
        ab_test_df = pd.DataFrame()
        if conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='ab_test_results'")).fetchone():
            ab_test_df = pd.read_sql("SELECT * FROM ab_test_results", conn)
            
        anomalies_df = pd.DataFrame()
        if conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='flagged_anomalies'")).fetchone():
            anomalies_df = pd.read_sql("SELECT * FROM flagged_anomalies", conn)
            
    # Load Data Quality Report
    dq_report = {}
    dq_path = "reports/data_quality_report.json"
    if os.path.exists(dq_path):
        with open(dq_path, "r") as f:
            dq_report = json.load(f)
            
    # Calculate overall KPIs
    total_revenue = float(conv_df["revenue"].sum())
    total_conversions = int(conv_df["converted"].sum())
    total_events = len(events_df)
    total_opens = int(events_df["opened"].sum())
    total_clicks = int(events_df["clicked"].sum())
    total_bounces = int(events_df["bounce"].sum())
    delivered = total_events - total_bounces
    
    overall_open_rate = float(total_opens / delivered) if delivered > 0 else 0.0
    overall_ctr = float(total_clicks / delivered) if delivered > 0 else 0.0
    overall_conv_rate = float(total_conversions / total_opens) if total_opens > 0 else 0.0
    aov = float(total_revenue / total_conversions) if total_conversions > 0 else 0.0
    
    summary = {
        "overall": {
            "total_subscribers": len(subs_df),
            "total_events": total_events,
            "total_opens": total_opens,
            "total_clicks": total_clicks,
            "total_bounces": total_bounces,
            "total_conversions": total_conversions,
            "total_revenue": round(total_revenue, 2),
            "open_rate": round(overall_open_rate * 100, 2),
            "ctr": round(overall_ctr * 100, 2),
            "conversion_rate": round(overall_conv_rate * 100, 2),
            "aov": round(aov, 2),
            "anomalies_flagged": len(anomalies_df)
        },
        "data_quality": dq_report,
        "campaigns": camp_kpis_df.to_dict(orient="records"),
        "segments": seg_kpis_df.to_dict(orient="records"),
        "ab_tests": ab_test_df.to_dict(orient="records") if not ab_test_df.empty else [],
        "anomalies": {
            "total": len(anomalies_df),
            "breakdown": anomalies_df["anomaly_reason"].str.split(" | ").explode().value_counts().to_dict() if not anomalies_df.empty else {}
        }
    }
    
    # Save JSON file
    os.makedirs("reports", exist_ok=True)
    with open("reports/dashboard_data.json", "w") as f:
        json.dump(summary, f, indent=4)
    logger.info("JSON report successfully exported.")

def generate_excel_report(db_path: str = "database/email_marketing.db"):
    """Generates the styled multi-sheet Excel report using xlsxwriter."""
    logger.info("Generating reports/Excel_Report.xlsx...")
    engine = create_engine(f"sqlite:///{db_path}")
    
    with engine.connect() as conn:
        subs_df = pd.read_sql("SELECT * FROM subscribers", conn)
        camp_kpis = pd.read_sql("SELECT * FROM campaign_kpis", conn)
        segment_kpis = pd.read_sql("SELECT * FROM segment_kpis", conn)
        
        ab_test_results = pd.DataFrame()
        if conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='ab_test_results'")).fetchone():
            ab_test_results = pd.read_sql("SELECT * FROM ab_test_results", conn)
            
        flagged_anomalies = pd.DataFrame()
        if conn.execute(text("SELECT name FROM sqlite_master WHERE type='table' AND name='flagged_anomalies'")).fetchone():
            flagged_anomalies = pd.read_sql("SELECT * FROM flagged_anomalies", conn)
            
    # Load Data Quality Report
    dq_report = {}
    if os.path.exists("reports/data_quality_report.json"):
        with open("reports/data_quality_report.json", "r") as f:
            dq_report = json.load(f)
            
    wb = xlsxwriter.Workbook("reports/Excel_Report.xlsx")
    
    # --- Formatting Styles ---
    # Palette: Navy/Slate
    title_fmt = wb.add_format({
        "bold": True, "font_name": "Calibri", "font_size": 18,
        "fg_color": "#1B365D", "font_color": "white", "align": "center", "valign": "vcenter"
    })
    subtitle_fmt = wb.add_format({
        "bold": True, "font_name": "Calibri", "font_size": 12,
        "fg_color": "#F0F4F8", "font_color": "#1B365D", "align": "left", "valign": "vcenter"
    })
    header_fmt = wb.add_format({
        "bold": True, "font_name": "Calibri", "font_size": 11,
        "fg_color": "#1B365D", "font_color": "white", "align": "center", "valign": "vcenter",
        "border": 1, "border_color": "#D2D9E2"
    })
    
    # Cell value formats
    cell_fmt = wb.add_format({"font_name": "Calibri", "font_size": 10, "valign": "vcenter", "border": 1, "border_color": "#E5ECF4"})
    cell_bold_fmt = wb.add_format({"bold": True, "font_name": "Calibri", "font_size": 10, "valign": "vcenter", "border": 1, "border_color": "#E5ECF4"})
    
    pct_fmt = wb.add_format({"num_format": "0.0%", "font_name": "Calibri", "font_size": 10, "valign": "vcenter", "border": 1, "border_color": "#E5ECF4"})
    currency_fmt = wb.add_format({"num_format": "$#,##0.00", "font_name": "Calibri", "font_size": 10, "valign": "vcenter", "border": 1, "border_color": "#E5ECF4"})
    int_fmt = wb.add_format({"num_format": "#,##0", "font_name": "Calibri", "font_size": 10, "valign": "vcenter", "border": 1, "border_color": "#E5ECF4"})
    
    # KPI cards formatting
    card_title_fmt = wb.add_format({"font_name": "Calibri", "font_size": 9, "align": "center", "fg_color": "#F0F4F8", "font_color": "#5A6E85", "top": 1, "left": 1, "right": 1, "border_color": "#D2D9E2"})
    card_value_fmt = wb.add_format({"bold": True, "font_name": "Calibri", "font_size": 16, "align": "center", "fg_color": "#F0F4F8", "font_color": "#1B365D", "bottom": 1, "left": 1, "right": 1, "border_color": "#D2D9E2"})
    
    card_value_pct_fmt = wb.add_format({"bold": True, "num_format": "0.0%", "font_name": "Calibri", "font_size": 16, "align": "center", "fg_color": "#F0F4F8", "font_color": "#1B365D", "bottom": 1, "left": 1, "right": 1, "border_color": "#D2D9E2"})
    card_value_currency_fmt = wb.add_format({"bold": True, "num_format": "$#,##0", "font_name": "Calibri", "font_size": 16, "align": "center", "fg_color": "#F0F4F8", "font_color": "#1B365D", "bottom": 1, "left": 1, "right": 1, "border_color": "#D2D9E2"})

    # --- 1. SHEET: Executive Summary ---
    ws1 = wb.add_worksheet("Executive Summary")
    ws1.hide_gridlines(2) # show gridlines
    ws1.set_zoom(100)
    
    # Page Header Banner
    ws1.merge_range("A1:G2", "Email Campaign Performance & Audience Segmentation", title_fmt)
    ws1.set_row(0, 25)
    ws1.set_row(1, 25)
    
    # Write Overall KPI Cards (Side-by-side cards)
    # Total Subscribers (Clean)
    total_subs = len(subs_df)
    ws1.write("A4", "TOTAL SUBSCRIBERS (CLEAN)", card_title_fmt)
    ws1.write("A5", total_subs, card_value_fmt)
    
    # Total Revenue
    total_rev = camp_kpis["revenue"].sum()
    ws1.write("B4", "TOTAL REVENUE", card_title_fmt)
    ws1.write("B5", total_rev, card_value_currency_fmt)
    
    # Average Open Rate
    total_delivered = camp_kpis["delivered"].sum()
    total_opens = camp_kpis["opens"].sum()
    overall_or = total_opens / total_delivered if total_delivered > 0 else 0
    ws1.write("C4", "AVERAGE OPEN RATE", card_title_fmt)
    ws1.write("C5", overall_or, card_value_pct_fmt)
    
    # Average CTR
    total_clicks = camp_kpis["clicks"].sum()
    overall_ctr = total_clicks / total_delivered if total_delivered > 0 else 0
    ws1.write("D4", "AVERAGE CTR", card_title_fmt)
    ws1.write("D5", overall_ctr, card_value_pct_fmt)
    
    # Overall Conversion Rate
    total_convs = camp_kpis["conversions"].sum()
    overall_cr = total_convs / total_opens if total_opens > 0 else 0
    ws1.write("E4", "CONVERSION RATE (OPENS)", card_title_fmt)
    ws1.write("E5", overall_cr, card_value_pct_fmt)
    
    # Total Anomalies
    total_anoms = len(flagged_anomalies)
    ws1.write("F4", "ANOMALIES FLAGGED", card_title_fmt)
    ws1.write("F5", total_anoms, card_value_fmt)
    
    ws1.set_column("A:F", 20)
    
    # Data Quality Report Table
    ws1.write("A7", "Data Quality & Validation Report", subtitle_fmt)
    ws1.set_row(6, 20)
    
    dq_headers = ["Metric/Audit Type", "Record Count / Impact"]
    for c_idx, h in enumerate(dq_headers):
        ws1.write(7, c_idx, h, header_fmt)
        
    dq_rows = [
        ("Initial Raw Subscriber Records", dq_report.get("initial_record_count", 0)),
        ("Corrupted Records Removed (Missing ID/Email)", dq_report.get("missing_ids_removed", 0)),
        ("Duplicate Subscribers Removed", dq_report.get("duplicates_removed", 0)),
        ("Invalid Email Addresses Removed", dq_report.get("invalid_emails_removed", 0)),
        ("Age Outliers Standardized & Imputed", dq_report.get("age_imputed", 0)),
        ("City Names Cleaned & Standardized", dq_report.get("cities_standardized", 0)),
        ("Final Clean Subscribers Ingested", dq_report.get("final_clean_count", 0))
    ]
    
    for r_idx, (m_name, count) in enumerate(dq_rows):
        ws1.write(8 + r_idx, 0, m_name, cell_fmt)
        ws1.write(8 + r_idx, 1, count, int_fmt)
        
    # --- 2. SHEET: Campaign Performance ---
    ws2 = wb.add_worksheet("Campaign Performance")
    ws2.hide_gridlines(2)
    
    ws2.write("A1", "Individual Campaign Analysis", title_fmt)
    ws2.set_row(0, 30)
    
    camp_headers = [
        "Campaign ID", "Campaign Name", "Variant", "Sent", "Delivered", 
        "Bounces", "Opens", "Clicks", "Conversions", "Revenue ($)", 
        "Open Rate", "CTR", "CTOR", "Conv Rate", "AOV ($)"
    ]
    ws2.set_column("A:O", 15)
    ws2.set_column("B:B", 26)  # Campaign name needs more space
    
    for c_idx, h in enumerate(camp_headers):
        ws2.write(2, c_idx, h, header_fmt)
        
    # Write Rows
    for r_idx, row in camp_kpis.iterrows():
        row_num = 3 + r_idx
        ws2.write(row_num, 0, row["campaign_id"], cell_fmt)
        ws2.write(row_num, 1, row["campaign_name"], cell_fmt)
        ws2.write(row_num, 2, row["variant"], cell_fmt)
        ws2.write(row_num, 3, row["sent"], int_fmt)
        ws2.write(row_num, 4, row["delivered"], int_fmt)
        ws2.write(row_num, 5, row["bounces"], int_fmt)
        ws2.write(row_num, 6, row["opens"], int_fmt)
        ws2.write(row_num, 7, row["clicks"], int_fmt)
        ws2.write(row_num, 8, row["conversions"], int_fmt)
        ws2.write(row_num, 9, row["revenue"], currency_fmt)
        ws2.write(row_num, 10, row["open_rate"], pct_fmt)
        ws2.write(row_num, 11, row["ctr"], pct_fmt)
        ws2.write(row_num, 12, row["ctor"], pct_fmt)
        ws2.write(row_num, 13, row["conversion_rate"], pct_fmt)
        ws2.write(row_num, 14, row["aov"], currency_fmt)
        
    # Conditional formatting on Open Rate and CTR
    # Open rate: row 3 to len+3
    ws2.conditional_format(3, 10, 3 + len(camp_kpis) - 1, 10, {
        "type": "3_color_scale", "min_color": "#FFC7CE", "mid_color": "#FFEB9C", "max_color": "#C6EFCE"
    })
    # CTR
    ws2.conditional_format(3, 11, 3 + len(camp_kpis) - 1, 11, {
        "type": "3_color_scale", "min_color": "#FFC7CE", "mid_color": "#FFEB9C", "max_color": "#C6EFCE"
    })
    
    # Embed a Chart
    chart = wb.add_chart({"type": "column"})
    chart.add_series({
        "name": "='Campaign Performance'!$K$3", # Revenue column header
        "categories": "='Campaign Performance'!$B$4:$B$" + str(3 + len(camp_kpis)),
        "values": "='Campaign Performance'!$J$4:$J$" + str(3 + len(camp_kpis)),
        "fill": {"color": "#1B365D"}
    })
    chart.set_title({"name": "Revenue Generated per Campaign"})
    chart.set_x_axis({"name": "Campaign"})
    chart.set_y_axis({"name": "Revenue ($)"})
    chart.set_legend({"none": True})
    chart.set_size({"width": 640, "height": 320})
    ws2.insert_chart("A" + str(5 + len(camp_kpis)), chart)
    
    # --- 3. SHEET: Audience Segmentation ---
    ws3 = wb.add_worksheet("Audience Segmentation")
    ws3.hide_gridlines(2)
    ws3.set_column("A:J", 16)
    ws3.set_column("B:B", 20)
    
    ws3.write("A1", "Audience Cohorts & Segment Performance", title_fmt)
    ws3.set_row(0, 30)
    
    seg_headers = ["Segment Type", "Segment Value", "Subscribers", "Delivered", "Open Rate", "CTR", "Conversions", "Revenue ($)", "CLV ($)"]
    for c_idx, h in enumerate(seg_headers):
        ws3.write(2, c_idx, h, header_fmt)
        
    for r_idx, row in segment_kpis.iterrows():
        row_num = 3 + r_idx
        ws3.write(row_num, 0, row["segment_type"], cell_fmt)
        ws3.write(row_num, 1, row["segment_value"], cell_fmt)
        ws3.write(row_num, 2, row["subscribers"], int_fmt)
        ws3.write(row_num, 3, row["delivered"], int_fmt)
        ws3.write(row_num, 4, row["open_rate"], pct_fmt)
        ws3.write(row_num, 5, row["ctr"], pct_fmt)
        ws3.write(row_num, 6, row["conversions"], int_fmt)
        ws3.write(row_num, 7, row["revenue"], currency_fmt)
        ws3.write(row_num, 8, row["clv"], currency_fmt)
        
    # Add RFM segment distribution pie chart
    rfm_rows = segment_kpis[segment_kpis["segment_type"] == "rfm_segment"]
    chart_rfm = wb.add_chart({"type": "doughnut"})
    start_row = 4 + segment_kpis[segment_kpis["segment_type"] != "rfm_segment"].shape[0]
    end_row = start_row + len(rfm_rows) - 1
    
    chart_rfm.add_series({
        "categories": "='Audience Segmentation'!$B$" + str(start_row) + ":$B$" + str(end_row),
        "values": "='Audience Segmentation'!$C$" + str(start_row) + ":$C$" + str(end_row),
    })
    chart_rfm.set_title({"name": "Subscriber Distribution by RFM Class"})
    chart_rfm.set_size({"width": 450, "height": 300})
    ws3.insert_chart("K4", chart_rfm)

    # --- 4. SHEET: A/B Testing ---
    ws4 = wb.add_worksheet("A_B Testing Analysis")
    ws4.hide_gridlines(2)
    ws4.set_column("A:O", 15)
    ws4.set_column("A:A", 26)  # Campaign Group name
    
    ws4.write("A1", "Statistical A/B Variant Testing Engine", title_fmt)
    ws4.set_row(0, 30)
    
    ab_headers = [
        "Campaign Group", "Sent A", "Sent B", "Open Rate A", "Open Rate B", 
        "Open Lift %", "Open Winner", "CTR A", "CTR B", "Click Lift %", 
        "Click Winner", "Conv Rate A", "Conv Rate B", "Conv Lift %", "Conv Winner"
    ]
    for c_idx, h in enumerate(ab_headers):
        ws4.write(2, c_idx, h, header_fmt)
        
    if not ab_test_results.empty:
        for r_idx, row in ab_test_results.iterrows():
            row_num = 3 + r_idx
            ws4.write(row_num, 0, row["campaign_group"], cell_fmt)
            ws4.write(row_num, 1, row["sent_a"], int_fmt)
            ws4.write(row_num, 2, row["sent_b"], int_fmt)
            ws4.write(row_num, 3, row["open_rate_a"], pct_fmt)
            ws4.write(row_num, 4, row["open_rate_b"], pct_fmt)
            ws4.write(row_num, 5, row["open_lift_pct"] / 100.0, pct_fmt) # dividing by 100 as excel handles pct scaling
            ws4.write(row_num, 6, row["open_winner"], cell_bold_fmt)
            ws4.write(row_num, 7, row["ctr_a"], pct_fmt)
            ws4.write(row_num, 8, row["ctr_b"], pct_fmt)
            ws4.write(row_num, 9, row["click_lift_pct"] / 100.0, pct_fmt)
            ws4.write(row_num, 10, row["click_winner"], cell_bold_fmt)
            ws4.write(row_num, 11, row["conversion_rate_a"], pct_fmt)
            ws4.write(row_num, 12, row["conversion_rate_b"], pct_fmt)
            ws4.write(row_num, 13, row["conv_lift_pct"] / 100.0, pct_fmt)
            ws4.write(row_num, 14, row["conv_winner"], cell_bold_fmt)
            
            # Format cell styles based on Winner
            # (Light green for Variant B winner, white for draw, light red for A winner)
            # In a fully scriptable format, we can do it via conditional formatting or cell writes.
    else:
        ws4.write("A4", "No A/B test results found.", cell_fmt)
        
    # --- 5. SHEET: Anomaly Detection ---
    ws5 = wb.add_worksheet("Anomaly Detection")
    ws5.hide_gridlines(2)
    ws5.set_column("A:I", 14)
    ws5.set_column("B:B", 24)  # Email
    ws5.set_column("I:I", 45)  # Reason
    
    ws5.write("A1", "Data Security & Behavioral Anomaly Tracking", title_fmt)
    ws5.set_row(0, 30)
    
    anom_headers = [
        "Subscriber ID", "Email", "Age", "City", "Engagement Score", 
        "Recency (Days)", "Frequency", "Monetary ($)", "Anomaly Reason"
    ]
    for c_idx, h in enumerate(anom_headers):
        ws5.write(2, c_idx, h, header_fmt)
        
    if not flagged_anomalies.empty:
        # Write up to 1000 anomalies in Excel for brevity
        for r_idx, row in flagged_anomalies.head(1000).iterrows():
            row_num = 3 + r_idx
            ws5.write(row_num, 0, row["subscriber_id"], cell_fmt)
            ws5.write(row_num, 1, row["email"], cell_fmt)
            ws5.write(row_num, 2, row["age"], int_fmt)
            ws5.write(row_num, 3, row["city"], cell_fmt)
            ws5.write(row_num, 4, row["engagement_score"], cell_fmt)
            ws5.write(row_num, 5, row["recency"], int_fmt)
            ws5.write(row_num, 6, row["frequency"], int_fmt)
            ws5.write(row_num, 7, row["monetary"], currency_fmt)
            ws5.write(row_num, 8, row["anomaly_reason"], cell_fmt)
    else:
        ws5.write("A4", "No flagged anomalies found.", cell_fmt)
        
    wb.close()
    logger.info("Excel report generated successfully.")

def run_reporting():
    """Aggregates all reporting tasks."""
    calculate_kpis()
    export_json_report()
    generate_excel_report()
    logger.info("All pipeline reporting deliverables generated successfully.")

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
    run_reporting()
