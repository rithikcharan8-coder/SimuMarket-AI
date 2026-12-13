import os
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.preprocessing import OneHotEncoder
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    roc_auc_score, r2_score, mean_absolute_error
)

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
ARTIFACT_DIR = os.path.join(BASE_DIR, "ml", "artifacts")
os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(ARTIFACT_DIR, exist_ok=True)


def generate_datasets():
    camp_path = os.path.join(DATA_DIR, "bharat_campaign_dataset.csv")
    leads_path = os.path.join(DATA_DIR, "bharat_leads_dataset.csv")
    if os.path.exists(camp_path) and os.path.exists(leads_path):
        return

    np.random.seed(42)

    # Dataset A: 1,500 Indian SMB Ad Campaigns
    n_camp = 1500
    industries = ["D2C Apparel", "EdTech & Coaching", "Local Clinic", "Real Estate", "Electronics & Gadgets", "Home Food & Organic"]
    cities_tier = ["Tier-1 Metro", "Tier-2 City", "Tier-3 Town"]
    languages = ["English", "Tanglish", "Hinglish", "Regional Native"]
    channels = ["Instagram Reels", "WhatsApp Broadcast", "Meta Feed Ad", "Google Search"]

    camp_df = pd.DataFrame({
        "campaign_id": [f"CMP-{1000+i}" for i in range(n_camp)],
        "industry": np.random.choice(industries, n_camp, p=[0.22, 0.20, 0.14, 0.14, 0.16, 0.14]),
        "target_tier": np.random.choice(cities_tier, n_camp, p=[0.25, 0.45, 0.30]),
        "language_style": np.random.choice(languages, n_camp, p=[0.35, 0.25, 0.25, 0.15]),
        "channel": np.random.choice(channels, n_camp, p=[0.35, 0.30, 0.20, 0.15]),
        "price_inr": np.random.choice([299, 499, 999, 1499, 2499, 4999, 9999, 24999], n_camp, p=[0.12, 0.18, 0.22, 0.16, 0.12, 0.10, 0.06, 0.04]),
        "discount_pct": np.random.choice([0, 10, 15, 20, 30, 50, 70], n_camp, p=[0.15, 0.20, 0.20, 0.20, 0.12, 0.08, 0.05]),
        "has_cod": np.random.binomial(1, 0.58, n_camp),
        "has_emi": np.random.binomial(1, 0.32, n_camp),
        "has_social_proof": np.random.binomial(1, 0.52, n_camp),
        "has_clear_pricing": np.random.binomial(1, 0.65, n_camp),
        "has_urgency_spam": np.random.binomial(1, 0.28, n_camp),
        "copy_word_count": np.random.randint(15, 160, n_camp),
        "budget_inr": np.random.choice([5000, 15000, 30000, 50000, 100000, 250000], n_camp)
    })

    tfi = (
        45.0
        - 16.0 * camp_df["has_cod"] * np.where(camp_df["target_tier"] != "Tier-1 Metro", 1.25, 0.7)
        - 14.0 * camp_df["has_social_proof"]
        - 11.0 * camp_df["has_clear_pricing"]
        - 7.0 * camp_df["has_emi"] * np.where(camp_df["price_inr"] >= 2499, 1.3, 0.3)
        + 18.0 * camp_df["has_urgency_spam"]
        + np.where(camp_df["discount_pct"] >= 50, 14.0, -3.0 * (camp_df["discount_pct"] / 20.0))
        + np.where((camp_df["target_tier"] != "Tier-1 Metro") & (camp_df["language_style"] == "English"), 9.5, -5.0)
        + np.where(camp_df["copy_word_count"] > 110, 6.5, 0.0)
        + np.random.normal(0, 4.2, n_camp)
    )
    camp_df["trust_friction_index"] = np.clip(tfi, 5, 98).round(1)

    conv = (
        8.2
        - 0.082 * camp_df["trust_friction_index"]
        + 0.9 * camp_df["has_social_proof"]
        + 0.8 * camp_df["has_cod"]
        + np.where(camp_df["channel"] == "WhatsApp Broadcast", 1.1, 0.0)
        - 0.00005 * camp_df["price_inr"]
        + np.random.normal(0, 0.45, n_camp)
    )
    camp_df["conversion_rate_pct"] = np.clip(conv, 0.3, 14.5).round(2)

    ctr = (
        1.2
        + 0.48 * camp_df["conversion_rate_pct"]
        - 0.015 * camp_df["trust_friction_index"]
        + np.where(camp_df["channel"] == "Instagram Reels", 0.8, 0.0)
        + np.random.normal(0, 0.35, n_camp)
    )
    camp_df["ctr_pct"] = np.clip(ctr, 0.4, 9.5).round(2)
    camp_df.to_csv(camp_path, index=False)

    # Dataset B: 1,200 Indian SMB Leads
    n_leads = 1200
    sources = ["Instagram DM", "WhatsApp Inquiry", "Website Form", "Meta Lead Ad", "Referral"]
    objections = ["Price Shock", "Trust Deficit", "COD Unavailable", "Slow Reply", "Competitor Check", "No Objection"]
    sample_snippets = {
        "Price Shock": ["Bro rate konjam adhigama irukku, discount unda?", "Price too high for this, any EMI option?", "Sir budget 2000 dhaan, konjam kammi pannunga"],
        "Trust Deficit": ["Online payment panna bayama irukku, genuine company ah?", "Do you have real customer reviews or Salem branch?", "Scam illa nu epdi namburadhu? Proof anuppunga"],
        "COD Unavailable": ["Cash on delivery irundha ipove order podren", "Prepaid panna mudiyadhu bro, COD irukka?", "COD available ah? Illana vendam"],
        "Slow Reply": ["Hello? Morning message pannen innum reply varala", "Details ketten 2 days aachu, still waiting", "Anyone there? Need urgent quote"],
        "Competitor Check": ["Checking another clinic in Coimbatore also, will let you know", "Amazon la idhe item kammi rate ku irukku", "Comparing two agencies, sending proposal to my partner"],
        "No Objection": ["Looks good! Share payment link or demo slot", "Interested sir, evening 6 PM call pannunga", "Super design, 50 pieces wholesale rate anuppunga"]
    }

    obj_col = np.random.choice(objections, n_leads, p=[0.24, 0.22, 0.16, 0.15, 0.13, 0.10])
    snippets_col = [np.random.choice(sample_snippets[o]) for o in obj_col]

    leads_df = pd.DataFrame({
        "lead_id": [f"LD-{2000+i}" for i in range(n_leads)],
        "source": np.random.choice(sources, n_leads, p=[0.28, 0.32, 0.15, 0.15, 0.10]),
        "city_tier": np.random.choice(cities_tier, n_leads, p=[0.25, 0.48, 0.27]),
        "deal_value_inr": np.random.choice([1200, 2500, 4800, 8500, 15000, 32000, 65000], n_leads, p=[0.18, 0.22, 0.20, 0.15, 0.12, 0.08, 0.05]),
        "response_delay_hrs": np.round(np.random.exponential(scale=8.5, size=n_leads), 1),
        "touchpoints": np.random.randint(1, 7, n_leads),
        "vernacular_followup_sent": np.random.binomial(1, 0.48, n_leads),
        "objection_type": obj_col,
        "chat_snippet": snippets_col
    })

    logit = (
        0.35
        - 0.11 * np.minimum(leads_df["response_delay_hrs"], 36)
        + 0.42 * leads_df["touchpoints"]
        + 1.35 * leads_df["vernacular_followup_sent"]
        + np.where(leads_df["objection_type"] == "No Objection", 1.8, 0.0)
        - np.where(leads_df["objection_type"] == "Trust Deficit", 0.9, 0.0)
        - np.where(leads_df["objection_type"] == "COD Unavailable", 0.65, 0.0)
        - np.where(leads_df["source"] == "Referral", -0.9, 0.0)
        + np.random.normal(0, 0.55, n_leads)
    )
    prob = 1 / (1 + np.exp(-logit))
    leads_df["converted"] = (prob >= 0.5).astype(int)
    leads_df.to_csv(leads_path, index=False)


def train_all():
    generate_datasets()

    # Model 1: Campaign Pre-Launch TFI & Conversion Rate Predictor
    camp_df = pd.read_csv(os.path.join(DATA_DIR, "bharat_campaign_dataset.csv"))
    camp_cat = ["industry", "target_tier", "language_style", "channel"]
    camp_num = [
        "price_inr", "discount_pct", "has_cod", "has_emi",
        "has_social_proof", "has_clear_pricing", "has_urgency_spam",
        "copy_word_count", "budget_inr"
    ]
    X_c = camp_df[camp_cat + camp_num]
    y_tfi = camp_df["trust_friction_index"]
    y_conv = camp_df["conversion_rate_pct"]

    pre_c = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), camp_cat),
        ("num", "passthrough", camp_num)
    ])

    X_tr, X_te, y_tfi_tr, y_tfi_te, y_conv_tr, y_conv_te = train_test_split(
        X_c, y_tfi, y_conv, test_size=0.2, random_state=42
    )

    tfi_model = Pipeline([
        ("prep", pre_c),
        ("reg", GradientBoostingRegressor(n_estimators=160, max_depth=4, learning_rate=0.07, random_state=42))
    ])
    tfi_model.fit(X_tr, y_tfi_tr)
    tfi_preds = tfi_model.predict(X_te)

    conv_model = Pipeline([
        ("prep", pre_c),
        ("reg", GradientBoostingRegressor(n_estimators=160, max_depth=4, learning_rate=0.07, random_state=42))
    ])
    conv_model.fit(X_tr, y_conv_tr)
    conv_preds = conv_model.predict(X_te)

    # Model 2: AI Lead Conversion & Recovery Classifier
    leads_df = pd.read_csv(os.path.join(DATA_DIR, "bharat_leads_dataset.csv"))
    lead_cat = ["source", "city_tier", "objection_type"]
    lead_num = ["deal_value_inr", "response_delay_hrs", "touchpoints", "vernacular_followup_sent"]
    X_l = leads_df[lead_cat + lead_num]
    y_l = leads_df["converted"]

    pre_l = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore"), lead_cat),
        ("num", "passthrough", lead_num)
    ])

    Xl_tr, Xl_te, yl_tr, yl_te = train_test_split(
        X_l, y_l, test_size=0.2, random_state=42, stratify=y_l
    )

    lead_model = Pipeline([
        ("prep", pre_l),
        ("clf", RandomForestClassifier(n_estimators=200, max_depth=10, random_state=42, class_weight="balanced"))
    ])
    lead_model.fit(Xl_tr, yl_tr)
    yl_pred = lead_model.predict(Xl_te)
    yl_prob = lead_model.predict_proba(Xl_te)[:, 1]

    joblib.dump(tfi_model, os.path.join(ARTIFACT_DIR, "tfi_model.joblib"))
    joblib.dump(conv_model, os.path.join(ARTIFACT_DIR, "conv_model.joblib"))
    joblib.dump(lead_model, os.path.join(ARTIFACT_DIR, "lead_model.joblib"))

    feat_names = tfi_model.named_steps["prep"].get_feature_names_out()
    tfi_imp = tfi_model.named_steps["reg"].feature_importances_
    top_tfi = sorted(
        [(str(n).replace("num__", "").replace("cat__", ""), round(float(v), 4)) for n, v in zip(feat_names, tfi_imp)],
        key=lambda x: x[1], reverse=True
    )[:8]

    lead_feat_names = lead_model.named_steps["prep"].get_feature_names_out()
    lead_imp = lead_model.named_steps["clf"].feature_importances_
    top_lead = sorted(
        [(str(n).replace("num__", "").replace("cat__", ""), round(float(v), 4)) for n, v in zip(lead_feat_names, lead_imp)],
        key=lambda x: x[1], reverse=True
    )[:8]

    metrics = {
        "campaign_dataset_rows": int(len(camp_df)),
        "leads_dataset_rows": int(len(leads_df)),
        "tfi_regressor": {
            "algorithm": "GradientBoostingRegressor",
            "r2_score": round(float(r2_score(y_tfi_te, tfi_preds)), 4),
            "mae": round(float(mean_absolute_error(y_tfi_te, tfi_preds)), 2)
        },
        "conversion_regressor": {
            "algorithm": "GradientBoostingRegressor",
            "r2_score": round(float(r2_score(y_conv_te, conv_preds)), 4),
            "mae_pct": round(float(mean_absolute_error(y_conv_te, conv_preds)), 2)
        },
        "lead_classifier": {
            "algorithm": "RandomForestClassifier",
            "accuracy": round(float(accuracy_score(yl_te, yl_pred)), 4),
            "precision": round(float(precision_score(yl_te, yl_pred)), 4),
            "recall": round(float(recall_score(yl_te, yl_pred)), 4),
            "f1_score": round(float(f1_score(yl_te, yl_pred)), 4),
            "roc_auc": round(float(roc_auc_score(yl_te, yl_prob)), 4)
        },
        "top_tfi_features": top_tfi,
        "top_lead_features": top_lead
    }

    with open(os.path.join(ARTIFACT_DIR, "model_metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

    print("Training complete:", json.dumps(metrics, indent=2))
    return metrics


if __name__ == "__main__":
    train_all()
