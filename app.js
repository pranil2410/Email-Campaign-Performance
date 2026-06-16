// Global variables for charts
let funnelChart, campaignChart, rfmChart, segmentRevChart;

// Fallback Data in case JSON fails to load (CORS in local file:// protocol or before running pipeline)
const fallbackData = {
    "overall": {
        "total_subscribers": 52050,
        "total_events": 110250,
        "total_opens": 24255,
        "total_clicks": 4410,
        "total_bounces": 1650,
        "total_conversions": 530,
        "total_revenue": 45050.25,
        "open_rate": 22.33,
        "ctr": 4.06,
        "conversion_rate": 2.19,
        "aov": 85.00,
        "anomalies_flagged": 1050
    },
    "data_quality": {
        "initial_record_count": 52050,
        "missing_ids_removed": 50,
        "duplicates_removed": 520,
        "invalid_emails_removed": 780,
        "age_imputed": 520,
        "cities_standardized": 1300,
        "final_clean_count": 50700
    },
    "campaigns": [
        { "campaign_id": "CAMP01A", "campaign_name": "Welcome_Discount - Variant A", "variant": "A", "sent": 15000, "delivered": 14775, "opens": 3250, "clicks": 590, "conversions": 71, "revenue": 6035.00, "open_rate": 0.220, "ctr": 0.040, "aov": 85.0 },
        { "campaign_id": "CAMP01B", "campaign_name": "Welcome_Discount - Variant B", "variant": "B", "sent": 15000, "delivered": 14780, "opens": 3990, "clicks": 1035, "conversions": 124, "revenue": 10540.00, "open_rate": 0.270, "ctr": 0.070, "aov": 85.0 },
        { "campaign_id": "CAMP02A", "campaign_name": "Spring_Sale - Variant A", "variant": "A", "sent": 18000, "delivered": 17730, "opens": 3900, "clicks": 710, "conversions": 85, "revenue": 7225.00, "open_rate": 0.220, "ctr": 0.040, "aov": 85.0 },
        { "campaign_id": "CAMP02B", "campaign_name": "Spring_Sale - Variant B", "variant": "B", "sent": 18000, "delivered": 17735, "opens": 4610, "clicks": 1150, "conversions": 138, "revenue": 11730.00, "open_rate": 0.260, "ctr": 0.065, "aov": 85.0 }
    ],
    "segments": [
        { "segment_type": "age_group", "segment_value": "18-25", "subscribers": 12500, "delivered": 28000, "open_rate": 0.20, "ctr": 0.05, "conversions": 180, "revenue": 14400.00, "clv": 1.15 },
        { "segment_type": "age_group", "segment_value": "26-35", "subscribers": 18500, "delivered": 42000, "open_rate": 0.25, "ctr": 0.06, "conversions": 250, "revenue": 21250.00, "clv": 1.15 },
        { "segment_type": "age_group", "segment_value": "36-50", "subscribers": 14000, "delivered": 31000, "open_rate": 0.23, "ctr": 0.04, "conversions": 80, "revenue": 6800.00, "clv": 0.49 },
        { "segment_type": "age_group", "segment_value": "50+", "subscribers": 7000, "delivered": 15000, "open_rate": 0.27, "ctr": 0.02, "conversions": 20, "revenue": 2600.25, "clv": 0.37 },
        { "segment_type": "rfm_segment", "segment_value": "VIP", "subscribers": 1500, "delivered": 6000, "open_rate": 0.75, "ctr": 0.35, "conversions": 280, "revenue": 23800.00, "clv": 15.87 },
        { "segment_type": "rfm_segment", "segment_value": "Loyal", "subscribers": 8500, "delivered": 25000, "open_rate": 0.45, "ctr": 0.12, "conversions": 180, "revenue": 15300.00, "clv": 1.80 },
        { "segment_type": "rfm_segment", "segment_value": "Potential", "subscribers": 12000, "delivered": 28000, "open_rate": 0.30, "ctr": 0.05, "conversions": 50, "revenue": 4250.00, "clv": 0.35 },
        { "segment_type": "rfm_segment", "segment_value": "Churn Risk", "subscribers": 6500, "delivered": 14000, "open_rate": 0.15, "ctr": 0.01, "conversions": 20, "revenue": 1700.25, "clv": 0.26 }
    ],
    "ab_tests": [
        {
            "campaign_group": "Welcome_Discount",
            "sent_a": 15000, "sent_b": 15000,
            "open_rate_a": 0.220, "open_rate_b": 0.270, "open_lift_pct": 22.7, "open_winner": "Variant B",
            "ctr_a": 0.040, "ctr_b": 0.070, "click_lift_pct": 75.0, "click_winner": "Variant B",
            "conversion_rate_a": 0.021, "conversion_rate_b": 0.031, "conv_lift_pct": 47.6, "conv_winner": "Variant B",
            "summary_recommendation": "Adopt Variant B: Statistically significant improvement in conversion rates.",
            "open_recommendation_detail": "Variant B statistically significantly improved Open Rate by 22.7% (p-val < 0.05).",
            "click_recommendation_detail": "Variant B statistically significantly improved CTR by 75.0% (p-val < 0.05).",
            "conv_recommendation_detail": "Variant B statistically significantly improved Conversion Rate by 47.6% (p-val < 0.05)."
        },
        {
            "campaign_group": "Spring_Sale",
            "sent_a": 18000, "sent_b": 18000,
            "open_rate_a": 0.220, "open_rate_b": 0.260, "open_lift_pct": 18.2, "open_winner": "Variant B",
            "ctr_a": 0.040, "ctr_b": 0.065, "click_lift_pct": 62.5, "click_winner": "Variant B",
            "conversion_rate_a": 0.022, "conversion_rate_b": 0.030, "conv_lift_pct": 36.4, "conv_winner": "Variant B",
            "summary_recommendation": "Adopt Variant B: Significant click-through improvement, conversion shows positive direction.",
            "open_recommendation_detail": "Variant B statistically significantly improved Open Rate by 18.2%.",
            "click_recommendation_detail": "Variant B statistically significantly improved CTR by 62.5%.",
            "conv_recommendation_detail": "Variant B statistically significantly improved Conversion Rate by 36.4%."
        }
    ],
    "anomalies": {
        "total": 1050,
        "breakdown": {
            "ML Multivariate Outlier": 820,
            "Bot Click Activity": 150,
            "High Bounce Rate": 80
        }
    }
};

const mockAnomaliesList = [
    { "subscriber_id": "SUB02350", "email": "bot_acc_321@gmail.com", "age": 22, "city": "New York", "engagement_score": 100.0, "recency": 2, "frequency": 140, "monetary": 0.0, "anomaly_reason": "Bot Click Activity (Max clicks/campaign: 74) | ML Multivariate Outlier" },
    { "subscriber_id": "SUB14311", "email": "dead_mailbox@outlook.com", "age": 55, "city": "Los Angeles", "engagement_score": 0.0, "recency": 730, "frequency": 0, "monetary": 0.0, "anomaly_reason": "High Bounce Rate (100.00%)" },
    { "subscriber_id": "SUB00892", "email": "whale_buyer@yahoo.com", "age": 32, "city": "Chicago", "engagement_score": 85.0, "recency": 1, "frequency": 12, "monetary": 1250.00, "anomaly_reason": "ML Multivariate Outlier (Isolation Forest Score: -0.1834)" },
    { "subscriber_id": "SUB31005", "email": "bot_spammer_99@company.net", "age": 28, "city": "Dallas", "engagement_score": 100.0, "recency": 3, "frequency": 182, "monetary": 0.0, "anomaly_reason": "Bot Click Activity (Max clicks/campaign: 65) | ML Multivariate Outlier" },
    { "subscriber_id": "SUB49021", "email": "test_account@outlook.com", "age": 41, "city": "San Diego", "engagement_score": 5.0, "recency": 350, "frequency": 2, "monetary": 0.0, "anomaly_reason": "High Bounce Rate (90.00%)" }
];

document.addEventListener("DOMContentLoaded", () => {
    // 1. Navigation Event Listeners
    const navButtons = document.querySelectorAll(".nav-btn");
    navButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            // Remove active class
            navButtons.forEach(b => b.classList.remove("active"));
            document.querySelectorAll(".tab-pane").forEach(pane => pane.classList.remove("active"));
            
            // Add active class
            btn.classList.add("active");
            const tabId = btn.getAttribute("data-tab");
            document.getElementById(tabId).classList.add("active");
            
            // Resize charts on display to fix rendering issues
            window.dispatchEvent(new Event('resize'));
        });
    });
    
    // 2. Fetch data from pipeline or load mock data
    fetchDataAndInitialize();
});

async function fetchDataAndInitialize() {
    const loadingEl = document.getElementById("loading");
    let data = fallbackData;
    let localAnomalies = mockAnomaliesList;
    
    try {
        // Fetch JSON report
        const response = await fetch("reports/dashboard_data.json");
        if (response.ok) {
            data = await response.json();
            console.log("Successfully loaded live pipeline metrics!");
            
            // Fetch live anomalies list if possible
            const anomResponse = await fetch("reports/flagged_anomalies.csv");
            if (anomResponse.ok) {
                const csvText = await anomResponse.text();
                localAnomalies = parseCsvAnomalies(csvText);
            }
        } else {
            console.warn("Pipeline JSON response failed. Using robust mock database data.");
        }
    } catch (e) {
        console.warn("CORS or file access restriction. Loading standalone mock environment: ", e);
    } finally {
        // Hide loading spinner
        if (loadingEl) {
            loadingEl.style.opacity = 0;
            setTimeout(() => loadingEl.style.display = "none", 500);
        }
        
        // Initialize Dashboard widgets
        populateKPIs(data.overall);
        populateDataQualityTable(data.data_quality);
        populateCampaignsTable(data.campaigns);
        populateSegmentsTable(data.segments);
        populateABTesting(data.ab_tests);
        populateAnomalies(data.anomalies, localAnomalies);
        
        // Render Charts
        renderOverviewCharts(data);
        renderCampaignCharts(data.campaigns);
        renderSegmentCharts(data.segments);
    }
}

// Helper: CSV Parser
function parseCsvAnomalies(csvText) {
    const lines = csvText.split("\n");
    const headers = lines[0].split(",");
    const list = [];
    
    // Parse up to 20 samples to fit on screen cleanly
    for (let i = 1; i < Math.min(lines.length, 30); i++) {
        if (!lines[i]) continue;
        // Basic CSV splitting, considering quotes for anomaly_reason
        const currentLine = parseCsvLine(lines[i]);
        if (currentLine.length < headers.length) continue;
        
        list.push({
            subscriber_id: currentLine[0],
            email: currentLine[1],
            age: parseInt(currentLine[2]) || 0,
            city: currentLine[3],
            engagement_score: parseFloat(currentLine[4]) || 0,
            recency: parseInt(currentLine[5]) || 0,
            frequency: parseInt(currentLine[6]) || 0,
            monetary: parseFloat(currentLine[7]) || 0,
            anomaly_reason: currentLine[8] ? currentLine[8].replace(/"/g, "") : ""
        });
    }
    return list;
}

function parseCsvLine(text) {
    let p = '', r = [];
    let q = false;
    for (let i=0; i<text.length; i++) {
        let c = text[i];
        if (c === '"') { q = !q; }
        else if (c === ',' && !q) { r.push(p); p = ''; }
        else { p += c; }
    }
    r.push(p);
    return r;
}

// Widgets population
function populateKPIs(overall) {
    document.getElementById("kpi-subs").innerText = overall.total_subscribers.toLocaleString();
    document.getElementById("kpi-revenue").innerText = "$" + overall.total_revenue.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2});
    document.getElementById("kpi-opens").innerText = overall.open_rate.toFixed(1) + "%";
    document.getElementById("kpi-ctr").innerText = overall.ctr.toFixed(1) + "%";
}

function populateDataQualityTable(dq) {
    const tbody = document.getElementById("dq-table-body");
    tbody.innerHTML = "";
    
    const rows = [
        ["Initial Raw Subscriber Records", dq.initial_record_count],
        ["Corrupted Records Removed (Missing ID/Email)", dq.missing_ids_removed],
        ["Duplicate Subscribers Removed", dq.duplicates_removed],
        ["Invalid Email Addresses Removed", dq.invalid_emails_removed],
        ["Age Outliers Standardized & Imputed", dq.age_imputed],
        ["City Names Cleaned & Standardized", dq.cities_standardized],
        ["Final Clean Subscribers Ingested", dq.final_clean_count]
    ];
    
    rows.forEach(r => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td>${r[0]}</td>
            <td class="text-center font-bold">${r[1].toLocaleString()}</td>
        `;
        tbody.appendChild(tr);
    });
}

function populateCampaignsTable(campaigns) {
    const tbody = document.getElementById("campaigns-table-body");
    tbody.innerHTML = "";
    
    campaigns.forEach(c => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td class="font-bold">${c.campaign_id}</td>
            <td>${c.campaign_name}</td>
            <td class="text-center"><span class="badge ${c.variant === 'A' ? 'loyal' : 'vip'}">${c.variant}</span></td>
            <td>${c.sent.toLocaleString()}</td>
            <td>${c.delivered.toLocaleString()}</td>
            <td>${(c.open_rate * 100).toFixed(1)}%</td>
            <td>${(c.ctr * 100).toFixed(1)}%</td>
            <td>${c.conversions ? c.conversions.toLocaleString() : 0}</td>
            <td>$${(c.revenue || 0).toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</td>
            <td>$${(c.aov || 0).toFixed(2)}</td>
        `;
        tbody.appendChild(tr);
    });
}

function populateSegmentsTable(segments) {
    const tbody = document.getElementById("segments-table-body");
    tbody.innerHTML = "";
    
    segments.forEach(s => {
        const tr = document.createElement("tr");
        const capType = s.segment_type.replace("_", " ").toUpperCase();
        
        // Get RFM badges
        let badgeStyle = "idle";
        if (s.segment_value === "VIP") badgeStyle = "vip";
        else if (s.segment_value === "Loyal") badgeStyle = "loyal";
        else if (s.segment_value === "Potential") badgeStyle = "potential";
        else if (s.segment_value === "Churn Risk") badgeStyle = "churn-risk";
        
        tr.innerHTML = `
            <td class="font-bold text-muted">${capType}</td>
            <td><span class="badge ${badgeStyle}">${s.segment_value}</span></td>
            <td>${s.subscribers.toLocaleString()}</td>
            <td>${(s.open_rate * 100).toFixed(1)}%</td>
            <td>${(s.ctr * 100).toFixed(1)}%</td>
            <td>${s.conversions.toLocaleString()}</td>
            <td>$${s.revenue.toLocaleString(undefined, {minimumFractionDigits: 2, maximumFractionDigits: 2})}</td>
            <td>$${s.clv.toFixed(2)}</td>
        `;
        tbody.appendChild(tr);
    });
}

function populateABTesting(abTests) {
    const container = document.getElementById("ab-cards-container");
    container.innerHTML = "";
    
    if (abTests.length === 0) {
        container.innerHTML = `<div class="card glass text-center">No A/B testing campaigns parsed. Check database.</div>`;
        return;
    }
    
    abTests.forEach(test => {
        const card = document.createElement("div");
        card.className = "ab-card";
        
        // Format rates
        const orA = (test.open_rate_a * 100).toFixed(1);
        const orB = (test.open_rate_b * 100).toFixed(1);
        const ctrA = (test.ctr_a * 100).toFixed(1);
        const ctrB = (test.ctr_b * 100).toFixed(1);
        const crA = (test.conversion_rate_a * 100).toFixed(1);
        const crB = (test.conversion_rate_b * 100).toFixed(1);
        
        const openLiftClass = test.open_lift_pct > 0 ? "positive" : (test.open_lift_pct < 0 ? "negative" : "neutral");
        const clickLiftClass = test.click_lift_pct > 0 ? "positive" : (test.click_lift_pct < 0 ? "negative" : "neutral");
        const convLiftClass = test.conv_lift_pct > 0 ? "positive" : (test.conv_lift_pct < 0 ? "negative" : "neutral");
        
        card.innerHTML = `
            <div class="ab-card-header">
                <h4>Campaign: ${test.campaign_group}</h4>
                <span class="badge ${test.conv_winner === 'Draw' ? 'idle' : 'success'}">${test.conv_winner === 'Draw' ? 'Draw / Inconclusive' : 'Winner: ' + test.conv_winner}</span>
            </div>
            <div class="ab-card-body">
                <div class="ab-metric-col">
                    <span class="ab-metric-name">Open Rate</span>
                    <div class="ab-metric-comparison">
                        <span class="ab-val a">A: ${orA}%</span>
                        <span class="ab-val b">B: ${orB}%</span>
                    </div>
                    <span class="ab-lift ${openLiftClass}">${test.open_lift_pct > 0 ? '+' : ''}${test.open_lift_pct.toFixed(1)}% Lift</span>
                    <p class="ab-rec">${test.open_recommendation_detail}</p>
                </div>
                
                <div class="ab-metric-col">
                    <span class="ab-metric-name">CTR (Delivered)</span>
                    <div class="ab-metric-comparison">
                        <span class="ab-val a">A: ${ctrA}%</span>
                        <span class="ab-val b">B: ${ctrB}%</span>
                    </div>
                    <span class="ab-lift ${clickLiftClass}">${test.click_lift_pct > 0 ? '+' : ''}${test.click_lift_pct.toFixed(1)}% Lift</span>
                    <p class="ab-rec">${test.click_recommendation_detail}</p>
                </div>
                
                <div class="ab-metric-col">
                    <span class="ab-metric-name">Conversion Rate</span>
                    <div class="ab-metric-comparison">
                        <span class="ab-val a">A: ${crA}%</span>
                        <span class="ab-val b">B: ${crB}%</span>
                    </div>
                    <span class="ab-lift ${convLiftClass}">${test.conv_lift_pct > 0 ? '+' : ''}${test.conv_lift_pct.toFixed(1)}% Lift</span>
                    <p class="ab-rec">${test.conv_recommendation_detail}</p>
                </div>
            </div>
            <div class="ab-summary-text text-muted" style="font-size: 13px; font-weight: 500;">
                <strong>Strategic Executive Summary:</strong> ${test.summary_recommendation}
            </div>
        `;
        container.appendChild(card);
    });
}

function populateAnomalies(summary, details) {
    document.getElementById("anom-ml-count").innerText = (summary.breakdown["ML Multivariate Outlier"] || 0).toLocaleString();
    document.getElementById("anom-bot-count").innerText = (summary.breakdown["Bot Click Activity"] || 0).toLocaleString();
    document.getElementById("anom-bounce-count").innerText = (summary.breakdown["High Bounce Rate"] || 0).toLocaleString();
    
    const tbody = document.getElementById("anomalies-table-body");
    tbody.innerHTML = "";
    
    if (details.length === 0) {
        tbody.innerHTML = `<tr><td colspan="9" class="text-center">No anomalies parsed. Check database logs.</td></tr>`;
        return;
    }
    
    details.forEach(item => {
        const tr = document.createElement("tr");
        tr.innerHTML = `
            <td class="font-bold text-danger">${item.subscriber_id}</td>
            <td>${item.email}</td>
            <td>${item.age}</td>
            <td>${item.city}</td>
            <td>${item.engagement_score.toFixed(1)}</td>
            <td>${item.recency}</td>
            <td>${item.frequency}</td>
            <td>$${item.monetary.toFixed(2)}</td>
            <td><span class="badge danger">${item.anomaly_reason}</span></td>
        `;
        tbody.appendChild(tr);
    });
}

// Chart.js renderers
function renderOverviewCharts(data) {
    const ctx = document.getElementById("funnelChart").getContext("2d");
    
    const overall = data.overall;
    const delivered = overall.total_events - overall.total_bounces;
    
    funnelChart = new Chart(ctx, {
        type: "bar",
        data: {
            labels: ["Delivered", "Opened", "Clicked", "Converted"],
            datasets: [{
                label: "Subscribers",
                data: [delivered, overall.total_opens, overall.total_clicks, overall.total_conversions],
                backgroundColor: [
                    "rgba(59, 130, 246, 0.7)",  // blue
                    "rgba(139, 92, 246, 0.7)",  // purple
                    "rgba(245, 158, 11, 0.7)",  // amber
                    "rgba(16, 185, 129, 0.7)"   // emerald
                ],
                borderColor: [
                    "#3B82F6", "#8B5CF6", "#F59E0B", "#10B981"
                ],
                borderWidth: 2,
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const val = context.raw;
                            const pct = ((val / delivered) * 100).toFixed(1);
                            return `${val.toLocaleString()} (${pct}% of delivered)`;
                        }
                    }
                }
            },
            scales: {
                y: {
                    grid: { color: "rgba(255, 255, 255, 0.05)" },
                    ticks: { color: "#9CA3AF" }
                },
                x: {
                    grid: { display: false },
                    ticks: { color: "#9CA3AF" }
                }
            }
        }
    });
}

function renderCampaignCharts(campaigns) {
    const ctx = document.getElementById("campaignChart").getContext("2d");
    
    // Sort campaigns by ID
    const sorted = [...campaigns].sort((a,b) => a.campaign_id.localeCompare(b.campaign_id));
    
    const labels = sorted.map(c => c.campaign_name.replace(" - Variant A", " (A)").replace(" - Variant B", " (B)"));
    const openRates = sorted.map(c => c.open_rate * 100);
    const ctrRates = sorted.map(c => c.ctr * 100);
    const revenues = sorted.map(c => c.revenue);
    
    campaignChart = new Chart(ctx, {
        data: {
            labels: labels,
            datasets: [
                {
                    type: "line",
                    label: "Open Rate (%)",
                    data: openRates,
                    borderColor: "#8B5CF6",
                    backgroundColor: "rgba(139, 92, 246, 0.2)",
                    yAxisID: "y-rates",
                    borderWidth: 3,
                    tension: 0.3,
                    fill: false
                },
                {
                    type: "line",
                    label: "CTR (%)",
                    data: ctrRates,
                    borderColor: "#F59E0B",
                    backgroundColor: "rgba(245, 158, 11, 0.2)",
                    yAxisID: "y-rates",
                    borderWidth: 2,
                    borderDash: [5, 5],
                    tension: 0.3,
                    fill: false
                },
                {
                    type: "bar",
                    label: "Revenue ($)",
                    data: revenues,
                    backgroundColor: "rgba(59, 130, 246, 0.45)",
                    borderColor: "#3B82F6",
                    borderWidth: 1.5,
                    borderRadius: 6,
                    yAxisID: "y-rev"
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: "top",
                    labels: { color: "#9CA3AF" }
                }
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { color: "#9CA3AF", font: { size: 9 }, rotation: 20 }
                },
                "y-rates": {
                    type: "linear",
                    position: "left",
                    grid: { color: "rgba(255, 255, 255, 0.05)" },
                    ticks: {
                        color: "#9CA3AF",
                        callback: function(val) { return val + "%"; }
                    }
                },
                "y-rev": {
                    type: "linear",
                    position: "right",
                    grid: { display: false },
                    ticks: {
                        color: "#9CA3AF",
                        callback: function(val) { return "$" + val.toLocaleString(); }
                    }
                }
            }
        }
    });
}

function renderSegmentCharts(segments) {
    // 1. RFM Distribution (Pie chart)
    const rfmCtx = document.getElementById("rfmChart").getContext("2d");
    const rfmSegs = segments.filter(s => s.segment_type === "rfm_segment");
    
    rfmChart = new Chart(rfmCtx, {
        type: "doughnut",
        data: {
            labels: rfmSegs.map(s => s.segment_value),
            datasets: [{
                data: rfmSegs.map(s => s.subscribers),
                backgroundColor: [
                    "rgba(139, 92, 246, 0.7)", // VIP - purple
                    "rgba(59, 130, 246, 0.7)",  // Loyal - blue
                    "rgba(16, 185, 129, 0.7)",  // Potential - green
                    "rgba(239, 68, 68, 0.7)"    // Churn Risk - red
                ],
                borderColor: "#121829",
                borderWidth: 3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: "right",
                    labels: { color: "#9CA3AF" }
                }
            }
        }
    });
    
    // 2. Revenue by Segment (Bar Chart)
    const revCtx = document.getElementById("segmentRevChart").getContext("2d");
    // Sort RFM segments by revenue
    const sortedRfm = [...rfmSegs].sort((a,b) => b.revenue - a.revenue);
    
    segmentRevChart = new Chart(revCtx, {
        type: "bar",
        data: {
            labels: sortedRfm.map(s => s.segment_value),
            datasets: [{
                label: "Revenue Contribution",
                data: sortedRfm.map(s => s.revenue),
                backgroundColor: "rgba(16, 185, 129, 0.75)",
                borderColor: "#10B981",
                borderWidth: 2,
                borderRadius: 8
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: {
                    grid: { color: "rgba(255, 255, 255, 0.05)" },
                    ticks: {
                        color: "#9CA3AF",
                        callback: function(val) { return "$" + val.toLocaleString(); }
                    }
                },
                x: {
                    grid: { display: false },
                    ticks: { color: "#9CA3AF" }
                }
            }
        }
    });
}
