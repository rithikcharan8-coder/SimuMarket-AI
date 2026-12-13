import os
import sqlite3
from datetime import datetime

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.path.join(BASE_DIR, "simumarket.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        CREATE TABLE IF NOT EXISTS simulations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT,
            industry TEXT,
            target_tier TEXT,
            language_style TEXT,
            channel TEXT,
            price_inr REAL,
            budget_inr REAL,
            tfi_before REAL,
            tfi_after REAL,
            conv_before REAL,
            conv_after REAL,
            saved_inr INTEGER,
            created_at TEXT
        )
    """)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS leads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            phone TEXT,
            source TEXT,
            city_tier TEXT,
            deal_value_inr REAL,
            response_delay_hrs REAL,
            touchpoints INTEGER,
            chat_snippet TEXT,
            objection_type TEXT,
            recovery_score REAL,
            priority TEXT,
            status TEXT DEFAULT 'Pending',
            created_at TEXT
        )
    """)
    conn.commit()

    cur.execute("SELECT COUNT(*) FROM leads")
    if cur.fetchone()[0] == 0:
        seed_leads = [
            ("Aravind Kumar", "919842100111", "WhatsApp Inquiry", "Tier-2 City", 8500, 14.5, 2,
             "Online payment panna bayama irukku, Salem la branch irukka?", "Trust Deficit", 54.2, "Warm", "Pending"),
            ("Divya Bharathi", "919842100222", "Instagram DM", "Tier-2 City", 4800, 3.2, 3,
             "Cash on delivery irundha ipove order podren bro", "COD Unavailable", 76.8, "Hot", "Pending"),
            ("Prakash Rajendran", "919842100333", "Meta Lead Ad", "Tier-3 Town", 15000, 22.0, 1,
             "Rate konjam adhigama irukku sir, EMI option irukka?", "Price Shock", 38.5, "Cold / Ghosted", "Pending"),
            ("Sneha Nair", "919842100444", "Website Form", "Tier-1 Metro", 32000, 1.5, 4,
             "Comparing two agencies, share your 7-day SLA guarantee", "Competitor Check", 84.1, "Hot", "Pending"),
            ("Vigneshwaran M", "919842100555", "WhatsApp Inquiry", "Tier-2 City", 2500, 18.0, 1,
             "Hello? Morning details ketten innum reply varala", "Slow Reply", 42.0, "Cold / Ghosted", "Pending"),
            ("Ananya Sharma", "919842100666", "Referral", "Tier-1 Metro", 15000, 0.8, 3,
             "Looks great! Share payment link for 10 units", "No Objection", 93.4, "Hot", "Recovered")
        ]
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        cur.executemany("""
            INSERT INTO leads (name, phone, source, city_tier, deal_value_inr, response_delay_hrs,
            touchpoints, chat_snippet, objection_type, recovery_score, priority, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, [(*row, now) for row in seed_leads])

    cur.execute("SELECT COUNT(*) FROM simulations")
    if cur.fetchone()[0] == 0:
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        seed_sims = [
            ("Festive Cotton Saree Drop", "D2C Apparel", "Tier-2 City", "Tanglish", "Instagram Reels", 1499, 40000, 66.4, 21.8, 3.1, 7.6, 17800, now),
            ("Dental Implant Free Consult", "Local Clinic", "Tier-2 City", "Tanglish", "Meta Feed Ad", 9999, 60000, 58.2, 24.5, 3.8, 7.1, 20200, now),
            ("Python Full-Stack Bootcamp", "EdTech & Coaching", "Tier-3 Town", "Hinglish", "WhatsApp Broadcast", 4999, 30000, 71.0, 26.2, 2.7, 7.3, 13400, now)
        ]
        cur.executemany("""
            INSERT INTO simulations (title, industry, target_tier, language_style, channel,
            price_inr, budget_inr, tfi_before, tfi_after, conv_before, conv_after, saved_inr, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, seed_sims)

    conn.commit()
    conn.close()


def save_simulation(data: dict):
    conn = get_conn()
    conn.execute("""
        INSERT INTO simulations (title, industry, target_tier, language_style, channel,
        price_inr, budget_inr, tfi_before, tfi_after, conv_before, conv_after, saved_inr, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        data.get("title", "Untitled Campaign"),
        data.get("industry"),
        data.get("target_tier"),
        data.get("language_style"),
        data.get("channel"),
        float(data.get("price_inr", 1499)),
        float(data.get("budget_inr", 30000)),
        float(data.get("tfi_before", 50)),
        float(data.get("tfi_after", 22)),
        float(data.get("conv_before", 3.5)),
        float(data.get("conv_after", 7.2)),
        int(data.get("saved_inr", 12000)),
        datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    conn.commit()
    conn.close()


def list_leads():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM leads ORDER BY id DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def add_lead(data: dict):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO leads (name, phone, source, city_tier, deal_value_inr, response_delay_hrs,
        touchpoints, chat_snippet, objection_type, recovery_score, priority, status, created_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'Pending', ?)
    """, (
        data["name"], data.get("phone", "919876543210"), data["source"], data["city_tier"],
        float(data["deal_value_inr"]), float(data["response_delay_hrs"]), int(data["touchpoints"]),
        data["chat_snippet"], data["objection_type"], float(data["recovery_score"]),
        data["priority"], datetime.now().strftime("%Y-%m-%d %H:%M")
    ))
    lead_id = cur.lastrowid
    conn.commit()
    conn.close()
    return lead_id


def mark_lead_recovered(lead_id: int):
    conn = get_conn()
    conn.execute("UPDATE leads SET status = 'Follow-Up Sent' WHERE id = ?", (lead_id,))
    conn.commit()
    conn.close()


def get_dashboard_summary():
    conn = get_conn()
    sims = [dict(r) for r in conn.execute("SELECT * FROM simulations ORDER BY id DESC LIMIT 12").fetchall()]
    leads = [dict(r) for r in conn.execute("SELECT * FROM leads").fetchall()]
    conn.close()

    total_saved = sum(s["saved_inr"] for s in sims)
    avg_tfi_drop = round(
        sum(s["tfi_before"] - s["tfi_after"] for s in sims) / max(1, len(sims)), 1
    )
    stuck_pipeline = int(sum(l["deal_value_inr"] for l in leads if l["status"] != "Recovered"))
    recoverable_pipeline = int(sum(l["deal_value_inr"] * (l["recovery_score"] / 100.0) for l in leads if l["status"] != "Recovered"))

    obj_counts = {}
    for l in leads:
        obj_counts[l["objection_type"]] = obj_counts.get(l["objection_type"], 0) + 1

    return {
        "total_simulations": len(sims),
        "total_ad_spend_saved_inr": total_saved,
        "avg_tfi_reduction": avg_tfi_drop,
        "stuck_pipeline_inr": stuck_pipeline,
        "recoverable_pipeline_inr": recoverable_pipeline,
        "total_leads": len(leads),
        "recent_simulations": sims,
        "objection_breakdown": obj_counts
    }
