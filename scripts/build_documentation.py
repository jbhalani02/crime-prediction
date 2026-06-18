"""Generate the project documentation Word file (.docx).

Run:  python scripts/build_documentation.py
Output:  AI_Crime_Intelligence_Project_Documentation.docx  (project root)
"""
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Pt, RGBColor, Inches

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "AI_Crime_Intelligence_Project_Documentation.docx"

NAVY = RGBColor(0x0F, 0x23, 0x49)
BLUE = RGBColor(0x1D, 0x4E, 0xD8)
DARK = RGBColor(0x1E, 0x29, 0x3B)
GREY = RGBColor(0x55, 0x5F, 0x6D)

doc = Document()

# ---- Base styles ----
normal = doc.styles["Normal"]
normal.font.name = "Calibri"
normal.font.size = Pt(11)
normal.font.color.rgb = DARK


def _set_heading_color(style_name, color, size):
    st = doc.styles[style_name]
    st.font.color.rgb = color
    st.font.size = Pt(size)
    st.font.name = "Calibri"
    st.font.bold = True


_set_heading_color("Heading 1", NAVY, 17)
_set_heading_color("Heading 2", BLUE, 13.5)
_set_heading_color("Heading 3", DARK, 12)


def add_para(text="", size=11, bold=False, italic=False, color=DARK, align=None, space_after=6):
    p = doc.add_paragraph()
    run = p.add_run(text)
    run.font.size = Pt(size)
    run.bold = bold
    run.italic = italic
    run.font.color.rgb = color
    if align:
        p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    return p


def add_bullets(items):
    for it in items:
        p = doc.add_paragraph(style="List Bullet")
        if isinstance(it, tuple):
            r = p.add_run(it[0] + ": ")
            r.bold = True
            p.add_run(it[1])
        else:
            p.add_run(it)


def add_numbered(items):
    for it in items:
        doc.add_paragraph(it, style="List Number")


def add_table(headers, rows, widths=None):
    t = doc.add_table(rows=1, cols=len(headers))
    t.style = "Light Grid Accent 1"
    t.alignment = WD_TABLE_ALIGNMENT.CENTER
    hdr = t.rows[0].cells
    for i, h in enumerate(headers):
        hdr[i].text = ""
        run = hdr[i].paragraphs[0].add_run(h)
        run.bold = True
        run.font.size = Pt(10.5)
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)
        _shade(hdr[i], "1D4ED8")
    for row in rows:
        cells = t.add_row().cells
        for i, val in enumerate(row):
            cells[i].text = ""
            run = cells[i].paragraphs[0].add_run(str(val))
            run.font.size = Pt(10)
    if widths:
        for i, w in enumerate(widths):
            for row in t.rows:
                row.cells[i].width = Inches(w)
    doc.add_paragraph()
    return t


def _shade(cell, hex_color):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.makeelement(qn("w:shd"), {qn("w:fill"): hex_color})
    tcPr.append(shd)


def qa(q, a):
    p = doc.add_paragraph()
    r = p.add_run("Q: " + q)
    r.bold = True
    r.font.color.rgb = NAVY
    r.font.size = Pt(11)
    p.paragraph_format.space_after = Pt(2)
    ans = doc.add_paragraph()
    ra = ans.add_run("A: " + a)
    ra.font.size = Pt(11)
    ans.paragraph_format.space_after = Pt(10)


def page_break():
    doc.add_page_break()


# ======================= TITLE PAGE =======================
for _ in range(3):
    doc.add_paragraph()
add_para("AI CRIME INTELLIGENCE &", 26, bold=True, color=NAVY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=0)
add_para("HOTSPOT PREDICTION SYSTEM", 26, bold=True, color=NAVY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=14)
add_para("An Enterprise-Grade AI Platform for Crime Analytics, "
         "Hotspot Detection, Forecasting and Law-Enforcement Decision Support",
         13, italic=True, color=GREY, align=WD_ALIGN_PARAGRAPH.CENTER, space_after=40)
add_para("Final Year Project Documentation", 14, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER, color=BLUE)
add_para("Complete Project Explanation + Viva / Exam Question Bank", 11,
         italic=True, align=WD_ALIGN_PARAGRAPH.CENTER, color=GREY, space_after=40)
add_para("Technologies: Next.js · TypeScript · FastAPI · Python · Scikit-learn · "
         "XGBoost · Prophet · DBSCAN · K-Means · Leaflet",
         10.5, align=WD_ALIGN_PARAGRAPH.CENTER, color=DARK)
page_break()

# ======================= TABLE OF CONTENTS =======================
doc.add_heading("Table of Contents", level=1)
toc = [
    "1. Abstract",
    "2. Introduction & Problem Statement",
    "3. Objectives",
    "4. Scope of the Project",
    "5. Technology Stack",
    "6. System Architecture",
    "7. Module-by-Module Explanation",
    "8. Machine Learning Explained (Simple Language)",
    "9. Intelligent Field Auto-Detection",
    "10. Database Design",
    "11. Project Folder Structure",
    "12. How to Run the Project",
    "13. Explainable AI & Model Evaluation",
    "14. Advantages",
    "15. Limitations",
    "16. Future Scope",
    "17. Conclusion",
    "18. Viva / Exam Question Bank (with Answers)",
]
for t in toc:
    doc.add_paragraph(t, style="List Bullet")
page_break()

# ======================= 1. ABSTRACT =======================
doc.add_heading("1. Abstract", level=1)
add_para(
    "The AI Crime Intelligence & Hotspot Prediction System is a full-stack, AI-powered "
    "platform that helps law-enforcement agencies and smart-city authorities convert raw "
    "historical crime data into actionable intelligence. The system accepts crime datasets "
    "from any country, state, city or region and automatically adapts to their structure "
    "through intelligent preprocessing and field mapping. It then analyses crime patterns, "
    "detects high-risk hotspots using machine-learning clustering, predicts the most likely "
    "type of crime for a given time and place, forecasts future crime volume, computes area "
    "risk scores, and generates concrete patrol recommendations and downloadable PDF "
    "intelligence reports. A key design principle is Explainable AI: every prediction and "
    "score is accompanied by a plain-language justification so that non-technical decision "
    "makers can understand and trust the output. The platform is built with a modern, "
    "enterprise-style technology stack (Next.js front end, FastAPI back end, and a suite of "
    "Python machine-learning libraries) and a professional dark 'command-center' user "
    "interface."
)

# ======================= 2. INTRODUCTION =======================
doc.add_heading("2. Introduction & Problem Statement", level=1)
add_para(
    "Police departments and city authorities collect huge volumes of crime data, but most "
    "of it remains locked away in spreadsheets and is never used effectively for planning. "
    "Traditional crime records tell us what has already happened, but they do not, by "
    "themselves, tell officers where to patrol tonight, which areas are becoming dangerous, "
    "or what kind of crime is likely at a particular time and location."
)
add_para(
    "This project solves that gap. It is a single, unified platform that takes historical "
    "crime data and turns it into forward-looking intelligence using machine learning, while "
    "remaining simple enough for a non-technical officer to operate. Instead of being tied to "
    "one city's data format, it is designed to work with any dataset that contains the "
    "relevant information, automatically figuring out which column means what."
)

# ======================= 3. OBJECTIVES =======================
doc.add_heading("3. Objectives", level=1)
add_numbered([
    "To build an AI system that analyses historical crime datasets from any region.",
    "To automatically adapt to different dataset structures through intelligent field detection and preprocessing.",
    "To identify crime patterns across time, type, location and season.",
    "To detect crime hotspots using density-based (DBSCAN) and partition-based (K-Means) clustering.",
    "To predict the most likely crime type based on time and location using classification models.",
    "To forecast future crime volume for the next 7, 30 and 90 days.",
    "To compute explainable area-wise risk scores and generate patrol recommendations.",
    "To produce professional, presentation-ready PDF intelligence reports.",
    "To present everything in a polished, responsive, enterprise-grade dashboard with Explainable AI.",
])

# ======================= 4. SCOPE =======================
doc.add_heading("4. Scope of the Project", level=1)
add_bullets([
    ("Data input", "CSV and Excel files; automatic cleaning, field mapping and quality scoring."),
    ("Analytics", "Trends over time, by crime type, by day, by hour, monthly and seasonal distributions."),
    ("Geospatial", "Interactive maps with incident points, heatmaps, hotspot zones and risk overlays."),
    ("Prediction", "Crime-type classification and future crime-volume forecasting."),
    ("Decision support", "Risk scoring, patrol recommendations and PDF reports."),
    ("Security", "Role-based demo authentication (Admin and Analyst)."),
    ("Out of scope", "Live/real-time data streaming and integration with real police databases "
     "(documented as future scope; the architecture is ready for it)."),
])

# ======================= 5. TECH STACK =======================
doc.add_heading("5. Technology Stack", level=1)
add_table(
    ["Layer", "Technologies", "Purpose"],
    [
        ["Frontend", "Next.js 14, TypeScript, Tailwind CSS, Recharts, React-Leaflet",
         "User interface, charts, maps"],
        ["Backend", "Python, FastAPI, Pydantic, Uvicorn",
         "REST API, request validation"],
        ["Machine Learning", "Pandas, NumPy, Scikit-learn, XGBoost, Prophet",
         "Data processing & models"],
        ["Clustering", "DBSCAN, K-Means", "Hotspot detection"],
        ["Database", "SQLite (dev), PostgreSQL-ready", "Users, dataset & model metadata"],
        ["Reporting", "ReportLab", "PDF report generation"],
        ["Auth", "JWT (JSON Web Tokens)", "Secure login & roles"],
    ],
    widths=[1.3, 3.1, 2.1],
)

# ======================= 6. ARCHITECTURE =======================
doc.add_heading("6. System Architecture", level=1)
add_para(
    "The system follows a clean three-tier architecture, which clearly separates the user "
    "interface, the application logic, and the data and machine-learning layer. This makes "
    "the project easy to understand, maintain and scale."
)
add_para("Tier 1 — Presentation (Client):", bold=True, space_after=2)
add_para("A Next.js single-page application that the user interacts with in the browser. It "
         "shows the dashboard, charts, maps and forms, and talks to the back end using secure "
         "REST API calls.")
add_para("Tier 2 — Application (API):", bold=True, space_after=2)
add_para("A FastAPI server that receives requests, checks the user's login token, and routes "
         "each request to the correct service (datasets, analytics, hotspots, prediction, "
         "forecast or reports). A global error handler ensures the API never crashes with an "
         "ugly error.")
add_para("Tier 3 — Data & Machine Learning:", bold=True, space_after=2)
add_para("A Python machine-learning service layer (preprocessing, clustering, classification, "
         "forecasting, risk scoring) that runs on top of an in-memory data store for fast "
         "analytics, plus a SQL database that stores user accounts and dataset metadata.")
add_para("Request flow (example):", bold=True, space_after=2)
add_para("User opens the dashboard → the browser sends a request with the login token → "
         "FastAPI validates the token → the ML layer computes statistics, charts and insights "
         "from the cached dataset → a single JSON response is returned → the UI renders the "
         "cards and charts. A typical request completes in well under a second.")
page_break()

# ======================= 7. MODULES =======================
doc.add_heading("7. Module-by-Module Explanation", level=1)

modules = [
    ("Authentication", "A secure login screen with two roles — Administrator and Analyst. "
     "Login is verified on the server, which issues a JWT token that is then sent with every "
     "request. This demonstrates real token-based security without needing any external service."),
    ("Dataset Upload & Preprocessing", "Users drag-and-drop a CSV or Excel file. The system "
     "automatically detects the important columns, cleans the data (removing duplicates and "
     "invalid rows), engineers time features (hour, day-of-week, weekend/night flags, season) "
     "and produces a data-quality score with a clear report of missing values and duplicates."),
    ("Command Dashboard", "Six key statistic cards (Total Crimes, High-Risk Areas, Predicted "
     "Hotspots, Most Common Crime, Risk Index, Crime Trend) and six interactive charts (Trends "
     "Over Time, By Type, By Day of Week, By Hour, Monthly, Seasonal). Every chart supports "
     "filtering, hover details and export-as-image. An AI-written executive summary explains "
     "the data in plain English."),
    ("Interactive Crime Map", "A professional dark-themed map with four switchable layers: "
     "individual incidents, a density heatmap, detected hotspot zones, and area risk overlays. "
     "It supports filtering, zoom, fullscreen, a legend, and clickable areas that show a "
     "profile (total crimes, top crime types, risk score and patrol advice)."),
    ("Hotspot Prediction Engine", "Detects crime hotspots using two different machine-learning "
     "approaches — DBSCAN and K-Means — and lets the user compare them side by side. Each "
     "hotspot shows its size, radius, dominant crime, confidence and a plain-language "
     "explanation, all visualised on the map."),
    ("Crime Type Prediction", "Trains two classification models (Random Forest and XGBoost), "
     "compares their accuracy, precision, recall and F1-score, and shows which features matter "
     "most plus a confusion matrix. A live predictor answers questions like: 'What crime is "
     "most likely at 11 PM on a Saturday?'"),
    ("Crime Forecasting", "Uses the Prophet time-series model to forecast future daily crime "
     "volume for the next 7, 30 or 90 days, with confidence intervals and a written "
     "interpretation of whether crime is expected to rise, fall or stay stable."),
    ("Risk Scoring & Patrol Recommendations", "Calculates a 0–100 risk score for each area by "
     "combining incident volume, crime severity, night-time concentration and recent trend. "
     "Areas are labelled Low/Medium/High/Critical, each with its contributing factors. The "
     "system then generates prioritised, explained patrol recommendations."),
    ("Crime Intelligence (Insights)", "Automatically generates insights: most dangerous areas, "
     "most frequent crimes, emerging crime patterns, weekend-vs-weekday and night-vs-day "
     "comparisons, and an overall executive summary in simple language."),
    ("Analytics Reports", "Generates a downloadable, professionally formatted PDF report "
     "containing the executive summary, key statistics, hotspot analysis, risk assessment, "
     "forecast and patrol recommendations — suitable for briefing authorities."),
]
for name, desc in modules:
    doc.add_heading(name, level=3)
    add_para(desc)
page_break()

# ======================= 8. ML EXPLAINED =======================
doc.add_heading("8. Machine Learning Explained (Simple Language)", level=1)

doc.add_heading("Data Preprocessing & Feature Engineering", level=3)
add_para("Before any model runs, the raw data is cleaned and enriched. From each incident's "
         "date and time we create extra columns: the hour, the day of the week, whether it was "
         "a weekend, whether it was night-time, and the season. These engineered 'features' are "
         "what the models actually learn from.")

doc.add_heading("DBSCAN (Density-Based Clustering)", level=3)
add_para("DBSCAN groups together incidents that are tightly packed in the same geographic area "
         "and treats isolated incidents as 'noise'. Think of it as finding the natural clusters "
         "of dots on a map. Its strength is that it finds hotspots of any shape and automatically "
         "ignores random one-off incidents. We use it as the primary hotspot detector.")

doc.add_heading("K-Means (Partition Clustering)", level=3)
add_para("K-Means divides the whole city into a fixed number of zones (for example 6) so that "
         "each incident belongs to the nearest zone centre. Its strength is producing clean, "
         "evenly-sized patrol sectors. We run it alongside DBSCAN so the analyst can compare a "
         "density view with a sector view.")

doc.add_heading("Random Forest & XGBoost (Classification)", level=3)
add_para("These two models learn the relationship between WHEN and WHERE a crime happens and "
         "WHAT type of crime it is. A Random Forest is a large team of decision trees that vote "
         "on the answer; XGBoost is a more advanced 'boosting' method where each new tree fixes "
         "the mistakes of the previous ones. We train both, compare their scores, and use the "
         "better one. They also tell us which feature (e.g. location) was most important.")

doc.add_heading("Prophet (Time-Series Forecasting)", level=3)
add_para("Prophet looks at the daily count of crimes over time and learns the overall trend and "
         "repeating weekly/seasonal patterns, then projects them into the future with a "
         "confidence band. If Prophet is not installed, the system automatically falls back to a "
         "simpler trend-plus-weekly-pattern forecaster, so the feature never fails.")

doc.add_heading("Risk Scoring (Rule-Based + Data-Driven)", level=3)
add_para("The risk score blends four measurable factors for each area: how many incidents occur "
         "(volume), how serious they are (severity), how concentrated they are at night, and "
         "whether the trend is rising. The result is a transparent 0–100 score where every point "
         "can be traced back to a specific factor.")
page_break()

# ======================= 9. FIELD DETECTION =======================
doc.add_heading("9. Intelligent Field Auto-Detection", level=1)
add_para(
    "Different agencies name their columns differently. One dataset may call the location "
    "column 'District', another 'Ward', and another 'place_name'. The system handles this "
    "automatically using a three-layer detection strategy:"
)
add_numbered([
    "Name matching: the column name is compared against a dictionary of known aliases "
    "(e.g. lat, latitude, y for latitude).",
    "Fuzzy matching: partial name matches are tried next (e.g. 'incident_date' matches 'date').",
    "Content inference: if the name gives no clue, the actual values are analysed. A numeric "
    "column ranging between -90 and 90 is recognised as latitude; a text column whose values "
    "contain crime words (theft, assault, robbery...) is recognised as the crime-type column; "
    "and a low-variety text column of place labels is recognised as the area.",
])
add_para("This is what allows the platform to work with almost any crime dataset with minimal "
         "manual configuration. Columns that cannot be confidently identified are reported back "
         "to the user with helpful suggestions.")

# ======================= 10. DATABASE =======================
doc.add_heading("10. Database Design", level=1)
add_para("SQLite is used during development for simplicity, and the code is written so that "
         "switching to PostgreSQL in production needs only a single configuration change. The "
         "database stores metadata; the actual crime rows are kept in a fast in-memory store "
         "for analytics.")
add_table(
    ["Table", "Key Fields", "Purpose"],
    [
        ["users", "id, username, full_name, hashed_password, role", "Login accounts & roles"],
        ["datasets", "id, name, row_count, quality_score, field_mapping", "Uploaded dataset metadata"],
        ["models", "id, dataset_id, model_type, task, metrics, status", "Trained-model registry"],
    ],
    widths=[1.2, 3.2, 2.1],
)

# ======================= 11. FOLDER STRUCTURE =======================
doc.add_heading("11. Project Folder Structure", level=1)
add_para("backend/  — FastAPI application and machine-learning code", bold=True, space_after=2)
add_bullets([
    ("app/main.py", "Application entry point, routing, CORS, error handling"),
    ("app/config.py, database.py, models.py, schemas.py, auth.py", "Core setup, DB, data models, validation, login"),
    ("app/routers/", "API endpoints (auth, datasets, analytics, hotspots, prediction, forecast, reports)"),
    ("app/ml/", "ML services (preprocessing, field_mapping, hotspots, classification, forecasting, risk_scoring, recommendations, insights)"),
    ("app/utils/", "In-memory data store and shared helpers"),
    ("scripts/", "Sample-data generator"),
])
add_para("frontend/  — Next.js user interface", bold=True, space_after=2)
add_bullets([
    ("app/", "Pages: login, dashboard, upload, map, hotspots, prediction, forecast, risk, insights, reports"),
    ("components/", "Reusable UI, charts, map and layout components"),
    ("lib/", "API client, global state store, helper functions"),
    ("types/, hooks/", "Shared TypeScript types and custom hooks"),
])

# ======================= 12. HOW TO RUN =======================
doc.add_heading("12. How to Run the Project", level=1)
add_para("Backend (Terminal 1):", bold=True, space_after=2)
add_para("cd backend  →  pip install -r requirements.txt  →  uvicorn app.main:app --reload --port 8000",
         color=NAVY)
add_para("Frontend (Terminal 2):", bold=True, space_after=2)
add_para("cd frontend  →  npm install  →  npm run dev", color=NAVY)
add_para("Then open http://localhost:3000 and log in with admin / admin123. A sample dataset "
         "of 4,200 incidents is loaded automatically so the system is ready to demonstrate "
         "immediately.")

# ======================= 13. EXPLAINABLE AI =======================
doc.add_heading("13. Explainable AI & Model Evaluation", level=1)
add_para("Because the output may influence real policing decisions, every result is explained. "
         "The classification models are evaluated on data they have never seen, using four "
         "standard metrics:")
add_bullets([
    ("Accuracy", "the percentage of predictions that are correct overall."),
    ("Precision", "of the cases predicted as a crime type, how many were actually that type."),
    ("Recall", "of the actual cases of a crime type, how many the model correctly found."),
    ("F1-Score", "a single balanced score combining precision and recall."),
])
add_para("A confusion matrix shows, class by class, where the model is right and where it gets "
         "confused. Feature importance shows which inputs (time, day, location) most influence "
         "the prediction. In addition, every hotspot, risk score and recommendation includes a "
         "written explanation in plain language.")
page_break()

# ======================= 14. ADVANTAGES =======================
doc.add_heading("14. Advantages", level=1)
add_bullets([
    "Works with almost any crime dataset through intelligent auto-detection.",
    "Combines multiple AI techniques (clustering, classification, forecasting) in one platform.",
    "Explainable: every output is justified in simple language.",
    "Professional, enterprise-grade and fully responsive user interface.",
    "Reliable: graceful fallbacks and friendly error handling — it does not crash.",
    "Scalable architecture, ready to move from SQLite to PostgreSQL.",
])

# ======================= 15. LIMITATIONS =======================
doc.add_heading("15. Limitations", level=1)
add_bullets([
    "Crime-type prediction is inherently difficult; accuracy is modest because the exact type "
    "of crime is only partly determined by time and place.",
    "Forecast quality depends on having enough historical data (at least a few weeks).",
    "If a crime column contains only numeric codes rather than crime names, automatic detection "
    "of that column may need a manual hint.",
    "The system inherits any biases present in the historical data, which is why it is designed "
    "to be advisory and explainable rather than fully automated.",
])

# ======================= 16. FUTURE SCOPE =======================
doc.add_heading("16. Future Scope", level=1)
add_bullets([
    "Migrate to PostgreSQL with geospatial (PostGIS) support for very large datasets.",
    "Activate the included deep-learning (LSTM) forecasting module.",
    "Add real-time data streaming and live incident ingestion.",
    "Integrate demographic and socioeconomic data for richer predictions.",
    "Build a mobile companion app for patrol officers.",
    "Add production-grade authentication (SSO/OAuth2) and multi-department support.",
])

# ======================= 17. CONCLUSION =======================
doc.add_heading("17. Conclusion", level=1)
add_para(
    "The AI Crime Intelligence & Hotspot Prediction System demonstrates how modern machine "
    "learning and full-stack engineering can be combined to turn raw crime data into practical, "
    "explainable intelligence. It moves an agency from simply 'having data' to knowing where to "
    "send patrols and why. With its adaptable data handling, multiple AI models, explainable "
    "outputs and professional interface, the project showcases end-to-end applied artificial "
    "intelligence suitable for real-world law-enforcement and smart-city use cases."
)
page_break()

# ======================= 18. Q&A =======================
doc.add_heading("18. Viva / Exam Question Bank (with Answers)", level=1)
add_para("The following questions and answers cover the concepts a professor is most likely to "
         "ask during the project viva.", italic=True, color=GREY)

doc.add_heading("A. General / Conceptual", level=2)
qa("What is your project about?",
   "It is an AI-powered platform that analyses historical crime data and turns it into "
   "actionable intelligence — detecting crime hotspots, predicting likely crime types, "
   "forecasting future crime volume, scoring area risk and recommending patrols, all with "
   "explainable results and a professional dashboard.")
qa("What problem does it solve?",
   "Agencies collect a lot of crime data but rarely use it for forward planning. My system "
   "converts that historical data into predictions and recommendations that help decide where "
   "and when to deploy police resources.")
qa("Why is it called 'intelligence' and not just a dashboard?",
   "A dashboard only shows what already happened. My system goes further — it predicts hotspots, "
   "forecasts future crime, scores risk and produces concrete recommendations, which is "
   "decision-support intelligence, not just reporting.")
qa("How does your system work with different datasets?",
   "It uses a three-layer field auto-detection: it matches column names against known aliases, "
   "then tries fuzzy matching, and finally analyses the actual values. For example, a numeric "
   "column between -90 and 90 is detected as latitude, and a text column containing words like "
   "'theft' or 'assault' is detected as the crime type — regardless of the column's name.")

doc.add_heading("B. Machine Learning", level=2)
qa("Which machine-learning algorithms did you use and why?",
   "DBSCAN and K-Means for hotspot clustering; Random Forest and XGBoost for crime-type "
   "classification; and Prophet for time-series forecasting. Clustering finds geographic "
   "hotspots, classification predicts crime type from time and place, and Prophet projects "
   "future crime volume.")
qa("What is the difference between DBSCAN and K-Means?",
   "DBSCAN is density-based: it finds clusters of any shape and ignores isolated points as "
   "noise, so it is great for natural hotspots. K-Means partitions the area into a fixed number "
   "of evenly-sized zones. I use both so the analyst can compare a density view with a clean "
   "patrol-sector view.")
qa("How does Random Forest work?",
   "It builds many decision trees, each trained on a random part of the data, and they vote on "
   "the final prediction. Combining many trees reduces overfitting and gives a robust, accurate "
   "result, plus it tells us which features were most important.")
qa("How is XGBoost different from Random Forest?",
   "Random Forest builds trees independently and averages them. XGBoost builds trees one after "
   "another, where each new tree focuses on correcting the errors of the previous ones "
   "(gradient boosting). XGBoost is often more accurate but a little more complex.")
qa("What is Prophet and why did you use it?",
   "Prophet is a time-series forecasting model that automatically captures trend and "
   "weekly/seasonal patterns and provides confidence intervals. It is robust and works well "
   "even with missing days, which suits crime data.")
qa("What features does your classification model use?",
   "Engineered time and place features: hour of day, day of week, month, weekend flag, "
   "night flag, and latitude/longitude when available.")
qa("Why is your crime-type prediction accuracy not very high?",
   "Predicting the exact type of crime from only time and location is genuinely hard because "
   "many factors are unobserved. My model still performs clearly better than random guessing, "
   "and importantly it correctly identifies location as the most influential factor, which "
   "matches real criminology. I show this honestly rather than overfitting to look impressive.")
qa("What is overfitting and how did you handle it?",
   "Overfitting is when a model memorises the training data and fails on new data. I handled it "
   "by splitting data into training and test sets, using ensemble methods (Random Forest), "
   "limiting tree depth, and evaluating on unseen test data.")
qa("How do you evaluate your models?",
   "Using Accuracy, Precision, Recall and F1-score on a held-out test set, plus a confusion "
   "matrix to see class-by-class performance.")
qa("What is a confusion matrix?",
   "A table that compares actual versus predicted classes. The diagonal shows correct "
   "predictions; off-diagonal cells show where the model confused one class for another.")
qa("What is the difference between precision and recall?",
   "Precision asks: of the items I predicted as positive, how many were truly positive. Recall "
   "asks: of all the truly positive items, how many did I correctly find. F1 balances both.")

doc.add_heading("C. Data & Preprocessing", level=2)
qa("What preprocessing steps do you perform?",
   "I detect and map columns, remove duplicates and invalid rows, parse dates, standardise "
   "text, and engineer time features (hour, day-of-week, weekend, night, season). I also "
   "compute a data-quality score.")
qa("How is the data-quality score calculated?",
   "It is a weighted measure of how complete the important fields are (location, date, crime "
   "type, area), with a penalty for duplicate rows, expressed as a 0–100 score.")
qa("What is feature engineering and why is it important?",
   "It is creating new, more useful input columns from raw data — like extracting the hour and "
   "weekend flag from a timestamp. Good features greatly improve model performance.")
qa("How do you handle missing or invalid fields?",
   "The system reports them, disables only the affected features (for example, no coordinates "
   "means the map is disabled), and keeps everything else working, with helpful suggestions to "
   "the user.")

doc.add_heading("D. Risk Scoring & Recommendations", level=2)
qa("How is the area risk score calculated?",
   "It combines four factors: incident volume, average crime severity, the share of incidents "
   "at night, and the recent trend. These add up to a transparent 0–100 score, categorised as "
   "Low, Medium, High or Critical.")
qa("How are patrol recommendations generated?",
   "They are rule-based and evidence-driven. For example, if more than half of incidents occur "
   "at night, the system recommends night patrols and explains exactly why, citing the data.")

doc.add_heading("E. System Design & Technology", level=2)
qa("Explain your system architecture.",
   "It is a three-tier architecture: a Next.js front end (presentation), a FastAPI back end "
   "(application logic and security), and a Python machine-learning plus database layer (data). "
   "The tiers communicate through a secure REST API.")
qa("Why did you choose FastAPI for the backend?",
   "FastAPI is fast, modern, and has built-in data validation and automatic API documentation. "
   "It is ideal for serving machine-learning models in Python.")
qa("Why Next.js for the frontend?",
   "Next.js is a production-grade React framework with great performance, routing and developer "
   "experience, which let me build a professional, responsive dashboard quickly.")
qa("How does authentication work?",
   "On login, the server verifies the credentials and issues a JWT token. The browser sends this "
   "token with every request, and the server validates it before serving protected data. There "
   "are two roles: Admin and Analyst.")
qa("Why SQLite, and can it scale?",
   "SQLite keeps development simple and requires no setup. The code is written so that changing "
   "one configuration value switches the whole system to PostgreSQL for production scaling.")
qa("Why do you keep data in memory instead of always using the database?",
   "Crime analytics is read-heavy and runs many calculations on the same dataset. Keeping the "
   "cleaned data in memory makes the dashboard respond in well under a second. The database "
   "stores metadata and accounts.")
qa("How does the system handle errors and never crash?",
   "There is a global error handler on the back end that converts any unexpected error into a "
   "friendly message, and the front end shows loading skeletons, empty states and notifications "
   "instead of breaking.")
qa("What is Explainable AI and where is it in your project?",
   "Explainable AI means the model's decisions can be understood by humans. In my project, every "
   "prediction comes with feature importance, evaluation metrics, a confusion matrix, and a "
   "plain-language explanation for each hotspot, risk score and recommendation.")

doc.add_heading("F. Practical / Viva", level=2)
qa("Is this real prediction or just statistics?",
   "Both. The clustering and risk scoring are unsupervised and rule-based; the crime-type "
   "classification and the forecasting are genuine supervised and time-series machine-learning "
   "models evaluated on unseen data.")
qa("Could the system be biased?",
   "Yes — any model trained on historical policing data can inherit its biases. That is exactly "
   "why I built it to be explainable and advisory, keeping a human in control rather than making "
   "automatic decisions.")
qa("How is your project different from a normal crime dashboard?",
   "A normal dashboard only visualises past data. Mine adds prediction, forecasting, risk "
   "scoring, explainable AI and automatic adaptation to any dataset, turning analysis into "
   "decision support.")
qa("What was the most challenging part?",
   "Making the system work with any dataset automatically — the intelligent field detection that "
   "identifies columns by analysing their values, not just their names — and keeping every model "
   "explainable.")
qa("What did you learn from this project?",
   "End-to-end applied machine learning, full-stack development with FastAPI and Next.js, data "
   "preprocessing, model evaluation, and the importance of explainability and good software "
   "engineering practices like error handling and clean architecture.")

doc.save(str(OUT))
print(f"Saved: {OUT}")
