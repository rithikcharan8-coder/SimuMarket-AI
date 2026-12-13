import os
from flask import Flask, render_template, request, jsonify
try:
    from dotenv import load_dotenv
except ImportError:
    def load_dotenv():
        pass

from services.ml_predictor import predict_campaign, score_lead, get_model_metrics
from services.swarm_engine import run_swarm_simulation, generate_followup_kit, generate_content_calendar
from services.storage import init_db, save_simulation, list_leads, add_lead, mark_lead_recovered, get_dashboard_summary

load_dotenv()

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 6 * 1024 * 1024  # 6 MB upload cap for ad posters
init_db()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/analytics", methods=["GET"])
def api_analytics():
    summary = get_dashboard_summary()
    metrics = get_model_metrics()
    return jsonify({"summary": summary, "ml_metrics": metrics})


@app.route("/api/simulate", methods=["POST"])
def api_simulate():
    if request.content_type and "multipart/form-data" in request.content_type:
        form = request.form
        payload = {
            "title": form.get("title", "Pre-Launch Campaign"),
            "industry": form.get("industry", "D2C Apparel"),
            "target_tier": form.get("target_tier", "Tier-2 City"),
            "language_style": form.get("language_style", "Tanglish"),
            "channel": form.get("channel", "Instagram Reels"),
            "price_inr": float(form.get("price_inr", 1499)),
            "discount_pct": float(form.get("discount_pct", 20)),
            "budget_inr": float(form.get("budget_inr", 35000)),
            "ad_copy": form.get("ad_copy", ""),
            "has_cod": form.get("has_cod") == "true",
            "has_emi": form.get("has_emi") == "true",
            "has_social_proof": form.get("has_social_proof") == "true",
        }
        poster = request.files.get("poster")
        poster_bytes = poster.read() if poster and poster.filename else None
        poster_mime = poster.mimetype if poster and poster.filename else "image/png"
    else:
        payload = request.get_json(force=True)
        poster_bytes = None
        poster_mime = "image/png"

    ml_res = predict_campaign(payload)
    swarm_res = run_swarm_simulation(payload, ml_res, poster_bytes=poster_bytes, poster_mime=poster_mime)

    save_simulation({
        **payload,
        "tfi_before": ml_res["trust_friction_index"],
        "tfi_after": ml_res["optimized_tfi"],
        "conv_before": ml_res["predicted_conversion_pct"],
        "conv_after": ml_res["optimized_conversion_pct"],
        "saved_inr": ml_res["projected_budget_saved_inr"]
    })

    return jsonify({"ml_prediction": ml_res, "swarm": swarm_res})


@app.route("/api/ab-battle", methods=["POST"])
def api_ab_battle():
    data = request.get_json(force=True)
    camp_a = data.get("campaign_a", {})
    camp_b = data.get("campaign_b", {})

    res_a = predict_campaign(camp_a)
    res_b = predict_campaign(camp_b)

    score_a = round((100 - res_a["trust_friction_index"]) * 0.55 + res_a["predicted_conversion_pct"] * 4.5, 1)
    score_b = round((100 - res_b["trust_friction_index"]) * 0.55 + res_b["predicted_conversion_pct"] * 4.5, 1)

    winner = "Campaign A" if score_a >= score_b else "Campaign B"
    savings_diff = abs(res_a["ad_spend_at_risk_inr"] - res_b["ad_spend_at_risk_inr"])

    return jsonify({
        "winner": winner,
        "score_a": score_a,
        "score_b": score_b,
        "result_a": res_a,
        "result_b": res_b,
        "extra_ad_spend_saved_inr": savings_diff,
        "verdict_note": f"{winner} lowers Bharat Trust-Friction Index by {abs(round(res_a['trust_friction_index'] - res_b['trust_friction_index'], 1))} pts and protects ₹{savings_diff:,} in ad spend."
    })


@app.route("/api/leads", methods=["GET"])
def api_get_leads():
    return jsonify({"leads": list_leads()})


@app.route("/api/score-lead", methods=["POST"])
def api_score_lead():
    data = request.get_json(force=True)
    scored = score_lead(data)
    followup = generate_followup_kit(
        lead_name=data.get("name", "Customer"),
        objection=scored["detected_objection"],
        deal_value=data.get("deal_value_inr", 4800),
        language=data.get("language", "Tanglish"),
        phone=data.get("phone", "919876543210")
    )
    if data.get("save", True) and data.get("name"):
        lead_id = add_lead({
            "name": data["name"],
            "phone": data.get("phone", "919876543210"),
            "source": data.get("source", "WhatsApp Inquiry"),
            "city_tier": data.get("city_tier", "Tier-2 City"),
            "deal_value_inr": data.get("deal_value_inr", 4800),
            "response_delay_hrs": data.get("response_delay_hrs", 6.0),
            "touchpoints": data.get("touchpoints", 2),
            "chat_snippet": data.get("chat_snippet", ""),
            "objection_type": scored["detected_objection"],
            "recovery_score": scored["recovery_score_pct"],
            "priority": scored["priority"]
        })
        scored["lead_id"] = lead_id

    return jsonify({"scoring": scored, "followup": followup})


@app.route("/api/leads/<int:lead_id>/followup", methods=["POST"])
def api_lead_followup(lead_id):
    data = request.get_json(force=True)
    kit = generate_followup_kit(
        lead_name=data.get("name", "Customer"),
        objection=data.get("objection_type", "Trust Deficit"),
        deal_value=data.get("deal_value_inr", 4800),
        language=data.get("language", "Tanglish"),
        phone=data.get("phone", "919876543210")
    )
    mark_lead_recovered(lead_id)
    return jsonify({"followup": kit, "status": "Follow-Up Sent"})


@app.route("/api/content-plan", methods=["POST"])
def api_content_plan():
    data = request.get_json(force=True)
    plan = generate_content_calendar(
        industry=data.get("industry", "D2C Apparel"),
        top_objection=data.get("top_objection", "Trust Deficit"),
        language=data.get("language", "Tanglish")
    )
    return jsonify({"calendar": plan})


if __name__ == "__main__":
    port = int(os.getenv("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=True)
