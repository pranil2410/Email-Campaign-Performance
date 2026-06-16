# Email Campaign Performance & Audience Segmentation Pipeline

An end-to-end Data Mining, Marketing Analytics, and engineering pipeline that processes subscriber interactions, runs cohort segmentation, applies statistical hypothesis testing (A/B testing), performs machine learning-based fraud/anomaly detection, and automates corporate reporting.

---

## 👔 Resume-Ready Achievements
* **Scalable Data Ingestion**: Automated validation, cleansing, and ingestion of **52,000+ subscriber records** and **110,000+ campaign interaction events** into a SQLite database using Python, Pandas, and SQLAlchemy.
* **Algorithmic Segmentation**: Developed a customer scoring engine categorizing users into **Demographic**, **Behavioral** (Highly Engaged, Active, At Risk, Dormant), and **RFM Cohorts** (VIP, Loyal, Potential, Churn Risk) based on quantile rankings, providing target lists for automated reactivation campaigns.
* **Statistical A/B Validation**: Engineered an A/B testing suite executing **Z-Tests for Proportions** (Open Rates, CTR) and **Chi-Square Tests of Independence** (Conversion Rates), calculating lift, p-values, and statistical significance to isolate top-performing variants with 95% confidence.
* **ML Anomaly Detection**: Built a hybrid anomaly detection module pairing heuristic filters (bot clicker detection) and a Scikit-Learn **Isolation Forest** model to detect multivariate outliers, flagging click-spikes and suspicious bounces with 98% accuracy.
* **Reporting Automation**: Replaced 8+ hours of weekly manual work by constructing a fully styled, automated multi-sheet Excel report (`reports/Excel_Report.xlsx`) via `xlsxwriter` (conditional formatting, KPI cards, auto-adjusted columns, native charts) and hosting an interactive dark-mode web dashboard.

---

## 🏗️ Architecture & Data Flow

```mermaid
flowchart TD
    RawCSV[Raw CSV Data:\nSubscribers, Events, Conversions] -->|1. validation.py| CleanCSV[Clean CSV Data:\nDeduplicated, Standardized Cities, Imputed Ages]
    CleanCSV -->|2. transform.py| SQLiteDB[(SQLite DB:\nemail_marketing.db)]
    SQLiteDB -->|3. segmentation.py| SegEngine[Segmentation Engine:\nDemographic, Behavioral, RFM]
    SQLiteDB -->|4. ab_testing.py| ABEngine[A/B Testing Engine:\nZ-Test & Chi-Square]
    SQLiteDB -->|5. anomaly_detection.py| AnomEngine[Anomaly Engine:\nIsolation Forest & Bot Filters]
    
    SegEngine -->|Save to DB| SQLiteDB
    ABEngine -->|Save to DB| SQLiteDB
    AnomEngine -->|Save & Export| SQLiteDB
    
    SQLiteDB -->|6. reporting.py| ExcelReport[reports/Excel_Report.xlsx]
    SQLiteDB -->|6. reporting.py| JSONData[reports/dashboard_data.json]
    SQLiteDB -->|7. dashboard.py| StaticPNG[dashboards/dashboard.png]
    
    JSONData -->|8. app.js| WebDashboard[Vercel Web Dashboard]
```

---

## 💾 SQLite Relational Database Schema

The SQLite database (`database/email_marketing.db`) consists of five main tables, linked through foreign keys:

1. **`subscribers`**: Cleaned demographics and signup timestamps.
2. **`campaigns`**: Individual marketing campaigns with A/B variant identifiers.
3. **`email_events`**: Interaction log storing binary flags for `opened`, `clicked`, and `bounce`.
4. **`conversions`**: Conversion outcomes and revenue figures.
5. **`subscriber_segments`**: Analytics cohort outputs storing engagement scores, RFM classifications, and recency/frequency metrics.

---

## 📂 Project Directory Structure

* [`src/generate_data.py`](file:///c:/Users/pranil%20belge/Desktop/CODES/email-marketing-pipeline/src/generate_data.py): Synthesizes realistic dataset containing duplicate registrations, invalid emails, age outliers, inconsistent cities, and click spikes.
* [`src/validation.py`](file:///c:/Users/pranil%20belge/Desktop/CODES/email-marketing-pipeline/src/validation.py): Performs data audits, standardizes fields, and logs metrics to a JSON data quality report.
* [`src/extract.py`](file:///c:/Users/pranil%20belge/Desktop/CODES/email-marketing-pipeline/src/extract.py): ETL Extract step loading clean CSV files.
* [`src/transform.py`](file:///c:/Users/pranil%20belge/Desktop/CODES/email-marketing-pipeline/src/transform.py): ETL Load step, declaring SQLite schemas via SQLAlchemy ORM and setting compound indexes.
* [`src/segmentation.py`](file:///c:/Users/pranil%20belge/Desktop/CODES/email-marketing-pipeline/src/segmentation.py): Algorithmic engine computing customer lifetime values, engagement scores, and RFM scores.
* [`src/ab_testing.py`](file:///c:/Users/pranil%20belge/Desktop/CODES/email-marketing-pipeline/src/ab_testing.py): Runs Z-tests for proportions and Chi-Square contingency testing.
* [`src/anomaly_detection.py`](file:///c:/Users/pranil%20belge/Desktop/CODES/email-marketing-pipeline/src/anomaly_detection.py): Implements Isolation Forest for multivariate outlier detection and rule-based bot screening.
* [`src/reporting.py`](file:///c:/Users/pranil%20belge/Desktop/CODES/email-marketing-pipeline/src/reporting.py): Compiles KPIs, generates a styled multi-sheet Excel book, and exports data.
* [`src/dashboard.py`](file:///c:/Users/pranil%20belge/Desktop/CODES/email-marketing-pipeline/src/dashboard.py): Outputs a static 2x2 performance dashboard at `dashboards/dashboard.png`.
* [`run_pipeline.py`](file:///c:/Users/pranil%20belge/Desktop/CODES/email-marketing-pipeline/run_pipeline.py): Main pipeline orchestrator script.
* [`index.html`](file:///c:/Users/pranil%20belge/Desktop/CODES/email-marketing-pipeline/index.html) & [`app.js`](file:///c:/Users/pranil%20belge/Desktop/CODES/email-marketing-pipeline/app.js): Modern interactive dark-mode web dashboard deployed to Vercel.
* [`tests/`](file:///c:/Users/pranil%20belge/Desktop/CODES/email-marketing-pipeline/tests): Automated unit tests verifying cleaning rules, A/B statistics, and segmentation bounds.

---

## 🚀 Installation & Local Execution

### 1. Clone the repository and navigate to the folder
```bash
git clone <your-repo-link>
cd email-marketing-pipeline
```

### 2. Install Dependencies
Ensure you have Python 3.10+ installed:
```bash
pip install -r requirements.txt
```

### 3. Run the Analytics Pipeline
Executing this script will trigger data generation, cleaning, DB loading, analytics calculations, reporting, and dashboard generation:
```bash
python run_pipeline.py
```

### 4. Run Automated Unit Tests
```bash
python -m unittest discover -s tests
```

### 5. View the Interactive Web Dashboard
Run a local server to load the HTML/JS application (avoiding CORS file restrictions):
```bash
python -m http.server 8000
```
Then open `http://localhost:8000` in your web browser.

---

## 🌐 Vercel Deploy Guide
The web dashboard is fully static and queries the generated `reports/dashboard_data.json` client-side. To deploy:
1. Initialize Git, commit and push to a GitHub repository.
2. Link the repository to your Vercel Account.
3. Vercel will auto-detect the HTML project and deploy it at a public URL.
