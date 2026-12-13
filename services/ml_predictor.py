import os
import re
import json
import joblib
import pandas as pd

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARTIFACT_DIR = os.path.join(BASE_DIR, "ml", "artifacts")

_tfi_model = None
_conv_model = None
_lead_model = None


def _load_models():
    global _tfi_model, _conv_model, _lead_model
    if _tfi_model is None:
        tfi_path = os.path.join(ARTIFACT_DIR, "tfi_model.joblib")
        if not os.path.exists(tfi_path):
            from ml.train_model import train_all
            train_all()
        _tfi_model = joblib.load(tfi_path)
        _conv_model = joblib.load(os.path.join(ARTIFACT_DIR, "conv_model.joblib"))
        _lead_model = joblib.load(os.path.join(ARTIFACT_DIR, "lead_model.joblib"))


def extract_copy_signals(ad_copy: str, explicit_cod=None, explicit_emi=None, explicit_proof=None):
    text = (ad_copy or "").lower()
    words = len(text.split())

    has_cod = 1 if (explicit_cod is True or any(k in text for k in ["cod", "cash on delivery", "pay on delivery"])) else 0
    if explicit_cod is False:
        has_cod = 0

    has_emi = 1 if (explicit_emi is True or any(k in text for k in ["emi", "installment", "monthly plan", "pay later"])) else 0
    if explicit_emi is False:
        has_emi = 0

    has_social_proof = 1 if (explicit_proof is True or any(k in text for k in [
        "review", "rating", "customers", "verified", "warranty", "guarantee", "iso", "certified", "branch", "store", "clients", "trusted"
    ])) else 0
    if explicit_proof is False:
        has_social_proof = 0

    has_clear_pricing = 1 if bool(re.search(r"(₹|rs\.?|inr)\s?\d+", text)) else 0
    has_urgency_spam = 1 if sum(1 for k in [
        "hurry", "last chance", "buy now", "100% free", "limited stock", "act fast", "!!!", "only today", "shocking"
    ] if k in text) >= 2 else 0

    return {
        "has_cod": has_cod,
        "has_emi": has_emi,
        "has_social_proof": has_social_proof,
        "has_clear_pricing": has_clear_pricing,
        "has_urgency_spam": has_urgency_spam,
        "copy_word_count": max(words, 5)
    }


def predict_campaign(payload: dict) -> dict:
    _load_models()
    signals = extract_copy_signals(
        payload.get("ad_copy", ""),
        explicit_cod=payload.get("has_cod"),
        explicit_emi=payload.get("has_emi"),
        explicit_proof=payload.get("has_social_proof")
    )

    row = pd.DataFrame([{
        "industry": payload.get("industry", "D2C Apparel"),
        "target_tier": payload.get("target_tier", "Tier-2 City"),
        "language_style": payload.get("language_style", "Tanglish"),
        "channel": payload.get("channel", "Instagram Reels"),
        "price_inr": float(payload.get("price_inr", 1499)),
        "discount_pct": float(payload.get("discount_pct", 15)),
        "has_cod": signals["has_cod"],
        "has_emi": signals["has_emi"],
        "has_social_proof": signals["has_social_proof"],
        "has_clear_pricing": signals["has_clear_pricing"],
        "has_urgency_spam": signals["has_urgency_spam"],
        "copy_word_count": signals["copy_word_count"],
        "budget_inr": float(payload.get("budget_inr", 30000))
    }])

    tfi_score = float(_tfi_model.predict(row)[0])
    tfi_score = round(max(5.0, min(98.0, tfi_score)), 1)

    conv_rate = float(_conv_model.predict(row)[0])
    conv_rate = round(max(0.4, min(14.5, conv_rate)), 2)

    ctr_est = round(max(0.6, min(9.2, 1.35 + 0.45 * conv_rate - 0.012 * tfi_score)), 2)
    budget = float(payload.get("budget_inr", 30000))
    wasted_ratio = min(0.78, max(0.08, (tfi_score - 12.0) / 100.0))
    ad_spend_at_risk = int(round(budget * wasted_ratio, -2))

    # Simulate "After Self-Healing Fix" using the same ML model
    improved_row = row.copy()
    improved_row["has_cod"] = 1
    improved_row["has_social_proof"] = 1
    improved_row["has_clear_pricing"] = 1
    improved_row["has_urgency_spam"] = 0
    if float(payload.get("price_inr", 1499)) >= 2000:
        improved_row["has_emi"] = 1
    if improved_row["target_tier"].iloc[0] != "Tier-1 Metro" and improved_row["language_style"].iloc[0] == "English":
        improved_row["language_style"] = "Tanglish"

    opt_tfi = round(max(6.0, min(95.0, float(_tfi_model.predict(improved_row)[0]))), 1)
    opt_conv = round(max(conv_rate + 0.6, min(14.8, float(_conv_model.predict(improved_row)[0]))), 2)
    opt_wasted = min(0.75, max(0.06, (opt_tfi - 12.0) / 100.0))
    projected_savings = max(1500, int(round(budget * max(0.05, wasted_ratio - opt_wasted), -2)))

    risk_tier = "High Friction" if tfi_score >= 58 else ("Moderate Friction" if tfi_score >= 34 else "Launch Ready")

    return {
        "trust_friction_index": tfi_score,
        "risk_tier": risk_tier,
        "predicted_conversion_pct": conv_rate,
        "predicted_ctr_pct": ctr_est,
        "ad_spend_at_risk_inr": ad_spend_at_risk,
        "optimized_tfi": opt_tfi,
        "optimized_conversion_pct": opt_conv,
        "projected_budget_saved_inr": projected_savings,
        "detected_signals": signals
    }


def detect_objection_from_chat(chat_text: str) -> str:
    t = (chat_text or "").lower()
    if any(k in t for k in ["cod", "cash on delivery", "prepaid"]):
        return "COD Unavailable"
    if any(k in t for k in ["scam", "fake", "genuine", "trust", "review", "proof", "branch", "bayam", "namb"]):
        return "Trust Deficit"
    if any(k in t for k in ["rate", "price", "cost", "adhigam", "mehenga", "discount", "emi", "budget", "high", "expensive"]):
        return "Price Shock"
    if any(k in t for k in ["reply", "waiting", "late", "days", "varala", "anyone", "delay"]):
        return "Slow Reply"
    if any(k in t for k in ["amazon", "flipkart", "another", "comparing", "competitor", "other"]):
        return "Competitor Check"
    return "No Objection"


def score_lead(payload: dict) -> dict:
    _load_models()
    chat = payload.get("chat_snippet", "")
    objection = payload.get("objection_type") or detect_objection_from_chat(chat)

    row = pd.DataFrame([{
        "source": payload.get("source", "WhatsApp Inquiry"),
        "city_tier": payload.get("city_tier", "Tier-2 City"),
        "objection_type": objection,
        "deal_value_inr": float(payload.get("deal_value_inr", 4800)),
        "response_delay_hrs": float(payload.get("response_delay_hrs", 6.0)),
        "touchpoints": int(payload.get("touchpoints", 2)),
        "vernacular_followup_sent": int(payload.get("vernacular_followup_sent", 0))
    }])

    prob = float(_lead_model.predict_proba(row)[0][1])
    score_pct = round(prob * 100, 1)

    row_opt = row.copy()
    row_opt["vernacular_followup_sent"] = 1
    row_opt["touchpoints"] = min(6, int(payload.get("touchpoints", 2)) + 1)
    prob_opt = round(float(_lead_model.predict_proba(row_opt)[0][1]) * 100, 1)

    priority = "Hot" if score_pct >= 72 else ("Warm" if score_pct >= 45 else "Cold / Ghosted")
    return {
        "detected_objection": objection,
        "recovery_score_pct": score_pct,
        "post_followup_score_pct": max(score_pct, prob_opt),
        "priority": priority,
        "estimated_recoverable_inr": int(round(float(payload.get("deal_value_inr", 4800)) * (max(score_pct, prob_opt) / 100.0)))
    }


def get_model_metrics() -> dict:
    metrics_path = os.path.join(ARTIFACT_DIR, "model_metrics.json")
    if not os.path.exists(metrics_path):
        from ml.train_model import train_all
        return train_all()
    with open(metrics_path) as f:
        return json.load(f)
