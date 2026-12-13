# SimuMarket AI — Pre-Launch Campaign War-Room & Bharat Growth Engine

Problem Statement 02: AI-Powered Business Growth & Marketing Automation Platform
SimuMarket AI helps Indian SMBs, D2C brands, clinics, and coaching centers stress-test their marketing campaigns, pricing, and posters before spending ad budget by simulating reactions across 6 Regional Indian Buyer Twins (Tier-1, Tier-2, and Tier-3 personas). It combines trained Scikit-Learn ML models with Google Gemini Multimodal AI to quantify buyer friction via a custom Bharat Trust-Friction Index (TFI), run pre-launch A/B Campaign Battles, score ghosted leads, and generate vernacular (Tanglish / Hinglish / English) follow-ups and 7-day content calendars.


Key Features
Pre-Launch Campaign War-Room (6 Bharat Buyer Twins): Simulates authentic Indian buyer psychology (COD demand, scam skepticism, EMI need, regional clarity) on ad copy and uploaded poster images.
Bharat Trust-Friction Index (TFI) & Conversion Forecaster: Trained GradientBoostingRegressor models predicting campaign friction (0–100), conversion rate (%), and ad spend at risk (₹).
Self-Healing Campaign Rewriter: Automatically fixes top persona objections and recalculates the Before-vs-After conversion lift and ₹ budget saved.
A/B Battle Mode: Head-to-head comparison of two ad drafts to pick the higher-ROI creative before launch.
Intelligent Lead Scoring & Vernacular Follow-Up Studio: Trained RandomForestClassifier (92.5% test accuracy, 0.955 ROC-AUC) that detects hidden objections from messy Tanglish/Hinglish/English chats and generates 1-click WhatsApp (wa.me) and Email recovery kits.
Objection-Driven 7-Day Social Media Content Planner: Auto-generates a 7-day Reel/WhatsApp/Carousel schedule targeting the top customer objection.
Executive Analytics & ML Transparency Dashboard: Live KPI tracking, saved ad spend (₹), and feature importance visualizations.
---

## Project Structure

```text
SimuMarket-AI/
├── app.py                        # Main Flask REST API & web server
├── requirements.txt              # Python dependencies
├── .env.example                  # Environment variable template
├── ml/
│   ├── train_model.py            # Auto-generates datasets & trains ML models
│   └── artifacts/                # Model metrics & serialized .joblib artifacts
├── services/
│   ├── ml_predictor.py           # Scikit-learn inference & objection detector
│   ├── swarm_engine.py           # Gemini Multimodal swarm + vernacular follow-up engine
│   └── storage.py                # SQLite persistence layer (with optional Supabase sync)
├── templates/index.html          # Tailwind CSS + Chart.js SaaS frontend
└── static/app.js                 # Interactive frontend logic

Quick Start (How to Run Locally)
​1. Clone the repository

git clone [https://github.com/rithikcharan8-coder/SimuMarket-AI.git](https://github.com/rithikcharan8-coder/SimuMarket-AI.git)
cd SimuMarket-AI

2. Install dependencies
bash
pip install -r requirements.txt

3. Configure environment variables
bash
cp .env.example .env
# Open .env and add your GEMINI_API_KEY (optional: app includes a full hybrid fallback if run offline)

4. Generate Datasets & Train ML Models
python ml/train_model.py

5. Launch the application
   python app. py

ML Model Benchmarks (Held-Out 20% Test Split)
ModelAlgorithmDataset SizeKey Metrics
Bharat TFI PredictorGradientBoostingRegressor1,500 campaignsR² = 0.909, MAE = 3.75 pts
Conversion ForecasterGradientBoostingRegressor1,500 campaignsR² = 0.896, MAE = 0.46%
Lead Recovery ScorerRandomForestClassifier1,200 leadsAccuracy = 92.5%, F1 = 95.5%, ROC-AUC = 0.955


