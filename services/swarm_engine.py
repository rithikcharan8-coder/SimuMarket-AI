import os
import json
import urllib.parse

try:
    import google.generativeai as genai
except ImportError:
    genai = None


BHARAT_PERSONAS = [
    {
        "id": "p1",
        "name": "Karthik Subramanian",
        "role": "Textile Shop Owner",
        "city": "Salem (Tier-2)",
        "tag": "Trust-First SMB",
        "avatar": "KS"
    },
    {
        "id": "p2",
        "name": "Priya Dharshini",
        "role": "Final-Year College Student",
        "city": "Madurai (Tier-2)",
        "tag": "Budget & Proof Hunter",
        "avatar": "PD"
    },
    {
        "id": "p3",
        "name": "Ramesh Krishnan",
        "role": "IT Lead Engineer",
        "city": "Chennai (Tier-1)",
        "tag": "Ad-Skeptical Techie",
        "avatar": "RK"
    },
    {
        "id": "p4",
        "name": "Lakshmi Narayanan",
        "role": "Homemaker & Family Decision Maker",
        "city": "Coimbatore (Tier-2)",
        "tag": "COD & Return Focused",
        "avatar": "LN"
    },
    {
        "id": "p5",
        "name": "Arjun Verma",
        "role": "Gen-Z Creator & Impulse Buyer",
        "city": "Bengaluru (Tier-1)",
        "tag": "Visual Hook Driven",
        "avatar": "AV"
    },
    {
        "id": "p6",
        "name": "Suresh Gounder",
        "role": "Wholesale Distributor",
        "city": "Erode (Tier-3)",
        "tag": "Margin & Clarity Focused",
        "avatar": "SG"
    }
]


def _get_gemini_model():
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key or genai is None:
        return None
    genai.configure(api_key=api_key)
    return genai.GenerativeModel("gemini-2.5-flash")


def _fallback_swarm(payload: dict, ml_res: dict, has_poster: bool) -> dict:
    sig = ml_res["detected_signals"]
    price = int(float(payload.get("price_inr", 1499)))
    industry = payload.get("industry", "D2C Apparel")
    lang = payload.get("language_style", "Tanglish")
    channel = payload.get("channel", "Instagram Reels")
    discount = int(float(payload.get("discount_pct", 15)))

    reactions = []
    # Persona 1: Salem Shop Owner
    if not sig["has_social_proof"]:
        reactions.append({
            **BHARAT_PERSONAS[0],
            "verdict": "Reject",
            "sentiment": "negative",
            "reaction": "Bro address, GST, illa real buyer reviews edhuvume illa. Online-la kaasu anuppa bayama irukku.",
            "fix_tip": "Add verified customer count + local Tamil Nadu/India delivery proof."
        })
    else:
        reactions.append({
            **BHARAT_PERSONAS[0],
            "verdict": "Interested",
            "sentiment": "positive",
            "reaction": "Reviews and trust badge paathadhum konjam confidence varudhu. WhatsApp la direct order podalama?",
            "fix_tip": "Pin a 1-tap WhatsApp inquiry CTA for faster conversion."
        })

    # Persona 2: Madurai Student
    if price >= 1500 and not sig["has_emi"]:
        reactions.append({
            **BHARAT_PERSONAS[1],
            "verdict": "Hesitant",
            "sentiment": "warning",
            "reaction": f"₹{price:,} student budget ku konjam heavy-aa irukku. UPI split / No-Cost EMI irundha try pannuven.",
            "fix_tip": "Highlight split-pay / starter combo option to lower entry barrier."
        })
    else:
        reactions.append({
            **BHARAT_PERSONAS[1],
            "verdict": "Buy",
            "sentiment": "positive",
            "reaction": f"₹{price:,} range okay-dhaan! Friends kitta share panni combo vaanga nalla irukku.",
            "fix_tip": "Add a referral bonus hook for student micro-virality."
        })

    # Persona 3: Chennai Techie
    if sig["has_urgency_spam"] or discount >= 50:
        reactions.append({
            **BHARAT_PERSONAS[2],
            "verdict": "Reject",
            "sentiment": "negative",
            "reaction": f"{discount}% off + 'Hurry/Last Chance' spam madhiri irukku. Instant scroll-past for me.",
            "fix_tip": "Remove fake urgency; state one concrete product differentiator."
        })
    else:
        reactions.append({
            **BHARAT_PERSONAS[2],
            "verdict": "Interested",
            "sentiment": "positive",
            "reaction": "Clean pitch without clickbait. Show exact specs or 7-day easy replacement policy to close.",
            "fix_tip": "Include transparent return window right below the price."
        })

    # Persona 4: Coimbatore Homemaker
    if not sig["has_cod"]:
        reactions.append({
            **BHARAT_PERSONAS[3],
            "verdict": "Reject",
            "sentiment": "negative",
            "reaction": "Cash on Delivery (COD) illama first time online order poda maaten. Item vandha apram dhaan pay pannuven.",
            "fix_tip": "Enable COD (even with small ₹49 verification) to cut Tier-2 drop-offs by ~24%."
        })
    else:
        reactions.append({
            **BHARAT_PERSONAS[3],
            "verdict": "Buy",
            "sentiment": "positive",
            "reaction": "COD option irukkuradhala risk illa. Family ku kaatti evening order podren.",
            "fix_tip": "Mention open-box delivery or easy WhatsApp exchange."
        })

    # Persona 5: Bengaluru Gen-Z
    if sig["copy_word_count"] > 75:
        reactions.append({
            **BHARAT_PERSONAS[4],
            "verdict": "Hesitant",
            "sentiment": "warning",
            "reaction": f"Too much text for {channel}! First 3 seconds hook miss aagudhu, crisp-aa podunga.",
            "fix_tip": "Cut ad copy under 35 words with a bold first-line hook."
        })
    else:
        reactions.append({
            **BHARAT_PERSONAS[4],
            "verdict": "Buy",
            "sentiment": "positive",
            "reaction": "Short and punchy hook! Aesthetic visual irundha instant save + DM pannuven.",
            "fix_tip": "Pair with a 10-second real customer unboxing reel."
        })

    # Persona 6: Erode Wholesale Dealer
    if not sig["has_clear_pricing"]:
        reactions.append({
            **BHARAT_PERSONAS[5],
            "verdict": "Reject",
            "sentiment": "negative",
            "reaction": "Rate clear-aa podama 'DM for price' nu potta time waste. Exact ₹ price sollunga.",
            "fix_tip": "Display exact starting ₹ price upfront to eliminate price-friction."
        })
    else:
        reactions.append({
            **BHARAT_PERSONAS[5],
            "verdict": "Interested",
            "sentiment": "positive",
            "reaction": f"₹{price:,} transparent-aa irukku. Bulk / repeat buyer rate irundha WhatsApp anuppunga.",
            "fix_tip": "Add a dedicated WhatsApp quick-quote line for repeat/bulk buyers."
        })

    emi_line = " | Easy UPI / EMI available" if price >= 2000 else ""
    if lang == "Tanglish":
        rewritten = (
            f"Over 1,200+ verified Tamil Nadu & India buyers trust our {industry} collection! "
            f"Transparent price: ₹{price:,} ({discount}% launch benefit){emi_line}. "
            f"Cash on Delivery (COD) + 7-Day Easy Replacement available. "
            f"Doubt irukka? Direct WhatsApp-la real product video paathuttu order podunga!"
        )
    elif lang == "Hinglish":
        rewritten = (
            f"1,200+ verified Indian customers ki first choice ({industry})! "
            f"Clear price: ₹{price:,} ({discount}% offer){emi_line}. "
            f"Cash on Delivery (COD) + 7-Day Easy Return guarantee ke saath. "
            f"Order se pehle WhatsApp par real product video dekhein!"
        )
    else:
        rewritten = (
            f"Trusted by 1,200+ verified Indian buyers across {industry}. "
            f"Transparent pricing at ₹{price:,} ({discount}% benefit){emi_line} with Cash on Delivery (COD) "
            f"and a 7-Day hassle-free replacement policy. Tap WhatsApp to preview a real product video before ordering."
        )

    poster_critique = None
    if has_poster:
        poster_critique = {
            "visual_trust_score": max(45, int(100 - ml_res["trust_friction_index"] * 0.7)),
            "findings": [
                "Ensure the exact ₹ price badge has high contrast in the top-right quadrant for mobile thumbs.",
                "Add a small 'COD Available + 7-Day Return' trust strip at the bottom of the creative.",
                "Keep headline under 6 words so Tier-2/3 Instagram Reels viewers read it within 2 seconds."
            ]
        }

    return {
        "ai_mode": "Bharat Hybrid Local Engine (Add GEMINI_API_KEY in .env for Live Gemini 2.5 Flash)",
        "persona_reactions": reactions,
        "top_friction_blockers": [
            r["fix_tip"] for r in reactions if r["verdict"] in ("Reject", "Hesitant")
        ][:3] or ["Add video testimonials to scale conversion beyond 8%."],
        "rewritten_campaign": rewritten,
        "poster_critique": poster_critique
    }


def run_swarm_simulation(payload: dict, ml_res: dict, poster_bytes=None, poster_mime="image/png") -> dict:
    model = _get_gemini_model()
    if model is None:
        return _fallback_swarm(payload, ml_res, has_poster=bool(poster_bytes))

    try:
        prompt = f"""
You are SimuMarket AI, simulating 6 distinct Indian regional buyers reacting to a pre-launch SMB marketing campaign.
Campaign details:
- Industry: {payload.get('industry')}
- Target City Tier: {payload.get('target_tier')}
- Language Style: {payload.get('language_style')}
- Channel: {payload.get('channel')}
- Price: ₹{payload.get('price_inr')} (Discount: {payload.get('discount_pct')}%)
- Ad Copy: {payload.get('ad_copy')}
- ML Trust-Friction Index (TFI): {ml_res['trust_friction_index']}/100 ({ml_res['risk_tier']})

Personas (use exact id, name, role, city, tag, avatar):
{json.dumps(BHARAT_PERSONAS)}

Return STRICT valid JSON only (no markdown fences) with this exact schema:
{{
  "persona_reactions": [
    {{"id":"p1","name":"...","role":"...","city":"...","tag":"...","avatar":"KS","verdict":"Buy|Interested|Hesitant|Reject","sentiment":"positive|warning|negative","reaction":"authentic 1-2 sentence Indian buyer reaction in requested language style","fix_tip":"1 short actionable fix"}}
  ],
  "top_friction_blockers": ["blocker 1", "blocker 2", "blocker 3"],
  "rewritten_campaign": "Self-healed high-trust ad copy fixing all persona objections in the requested language style with ₹ price, COD/social proof",
  "poster_critique": {{"visual_trust_score": 78, "findings": ["tip 1", "tip 2", "tip 3"]}}
}}
If no poster image is attached, set "poster_critique" to null.
"""
        parts = [prompt]
        if poster_bytes:
            parts.append({"mime_type": poster_mime, "data": poster_bytes})

        resp = model.generate_content(parts)
        raw = resp.text.strip()
        if raw.startswith("```"):
            raw = raw.split("```")[1]
            if raw.startswith("json"):
                raw = raw[4:]
        parsed = json.loads(raw.strip())
        parsed["ai_mode"] = "Live Google Gemini 2.5 Flash (Multimodal Swarm)"
        return parsed
    except Exception:
        fallback = _fallback_swarm(payload, ml_res, has_poster=bool(poster_bytes))
        fallback["ai_mode"] = "Bharat Hybrid Fallback (Gemini API quota/network fallback)"
        return fallback


def generate_followup_kit(lead_name: str, objection: str, deal_value: float, language: str = "Tanglish", phone: str = "919876543210") -> dict:
    name = lead_name or "Sir/Ma'am"
    val = int(float(deal_value or 4800))

    templates = {
        "Tanglish": {
            "Price Shock": f"Vanakkam {name}! Neenga ketta ₹{val:,} package-ku ungalukkaga special split-payment / 10% loyalty benefit open pannirukkom. Indha week lock panna zero extra charges. Shall I share the quick breakdown?",
            "Trust Deficit": f"Vanakkam {name}! Online order-la doubt irukkuradhu normal dhaan. Ungalukku real customer unboxing video + verified Google reviews + direct store contact anuppurren. Paathuttu decide pannunga!",
            "COD Unavailable": f"Vanakkam {name}! Good news — unga pincode-ku Cash on Delivery (COD) option enable pannitom. Product kaiyil vandha apram pay pannalam. Order confirm pannalama?",
            "Slow Reply": f"Sorry for the delay {name}! Unga inquiry miss aagiduchu, priority-la eduthurukkom. Fast-track delivery + small courtesy discount add pannirukkom. Ippo details anuppattuma?",
            "Competitor Check": f"Vanakkam {name}! Compare panradhu romba smart. Namma kitta 7-day no-questions replacement + direct WhatsApp support irukku — adhu dhaan 1,200+ buyers choose panra reason. 2-min quick demo paarkalama?",
            "No Objection": f"Vanakkam {name}! Unga slot / order ready-aa irukku (₹{val:,}). Indha link-la 1 tap panni confirm pannidalam — today dispatch panniduvom!"
        },
        "Hinglish": {
            "Price Shock": f"Namaste {name}! Aapke ₹{val:,} quote ke liye humne easy split-payment aur 10% priority benefit unlock kiya hai. Detail bhejoon?",
            "Trust Deficit": f"Namaste {name}! Aapka doubt bilkul valid hai. Main aapko real customer reviews aur live product video bhej raha hoon — check karke hi decide kijiye.",
            "COD Unavailable": f"Namaste {name}! Good news — aapke pincode par ab Cash on Delivery (COD) available hai. Delivery ke time pay kijiye. Confirm karein?",
            "Slow Reply": f"Delay ke liye sorry {name}! Aapki request priority par hai with express dispatch. Abhi details share karoon?",
            "Competitor Check": f"Namaste {name}! Compare karna bilkul sahi hai — hamare saath aapko 7-day easy replacement aur direct WhatsApp support milta hai. 2 min call karein?",
            "No Objection": f"Namaste {name}! Aapka ₹{val:,} order ready hai. Confirm karte hi aaj dispatch ho jayega!"
        },
        "English": {
            "Price Shock": f"Hi {name}, to make the ₹{val:,} plan easier, we have unlocked a flexible split-payment option + 10% early confirmation benefit valid this week. Would you like the breakdown?",
            "Trust Deficit": f"Hi {name}, completely understand wanting proof before ordering. Sharing verified customer reviews and a real dispatch video so you can decide with 100% confidence.",
            "COD Unavailable": f"Hi {name}, great news — Cash on Delivery (COD) is now enabled for your location. Pay only when your order arrives. Shall we lock your dispatch?",
            "Slow Reply": f"Hi {name}, apologies for the delayed response! We have prioritized your inquiry with complimentary express dispatch. Sharing the requested details right now.",
            "Competitor Check": f"Hi {name}, happy to help you compare! Unlike standard sellers, we include a 7-day hassle-free replacement and direct WhatsApp support. Want a quick 2-minute walkthrough?",
            "No Objection": f"Hi {name}, your ₹{val:,} order is ready for confirmation. Reply YES and we will prioritize dispatch today!"
        }
    }

    lang_map = templates.get(language, templates["Tanglish"])
    whatsapp_msg = lang_map.get(objection, lang_map["Trust Deficit"])
    email_subject = f"Quick update on your inquiry ({objection} resolved) — Special Support"
    clean_phone = "".join(ch for ch in str(phone) if ch.isdigit()) or "919876543210"
    wa_url = f"https://wa.me/{clean_phone}?text={urllib.parse.quote(whatsapp_msg)}"

    return {
        "language": language,
        "objection": objection,
        "whatsapp_message": whatsapp_msg,
        "email_subject": email_subject,
        "email_body": f"Hello {name},\n\n{whatsapp_msg}\n\nWarm regards,\nGrowth Team (Powered by SimuMarket AI)",
        "whatsapp_link": wa_url
    }


def generate_content_calendar(industry: str, top_objection: str, language: str = "Tanglish") -> list:
    days = [
        {
            "day": "Day 1 (Mon)",
            "channel": "Instagram Reel",
            "goal": f"Bust '{top_objection}' Early",
            "hook": f"Why 7 out of 10 {industry} buyers hesitate online — and our 100% transparent answer.",
            "cta": "Comment 'PROOF' for real customer video"
        },
        {
            "day": "Day 2 (Tue)",
            "channel": "WhatsApp Broadcast",
            "goal": "Social Proof & Trust Builder",
            "hook": f"Real dispatch clips from Salem, Coimbatore & Chennai buyers this week ({language} tone).",
            "cta": "Reply 'COD' to check pincode delivery"
        },
        {
            "day": "Day 3 (Wed)",
            "channel": "Instagram Carousel",
            "goal": "Transparent ₹ Pricing Breakdown",
            "hook": "No hidden costs, no 'DM for price' games — exact value breakdown in 4 slides.",
            "cta": "Save post & tap WhatsApp link in bio"
        },
        {
            "day": "Day 4 (Thu)",
            "channel": "YouTube Shorts / Reel",
            "goal": "Behind-the-Scenes Quality Check",
            "hook": "15-second packaging & quality inspection before your parcel leaves our desk.",
            "cta": "DM 'SAMPLE' for live walkthrough"
        },
        {
            "day": "Day 5 (Fri)",
            "channel": "WhatsApp Status + Poll",
            "goal": "Interactive Objection Capture",
            "hook": "Which option matters most to you: Cash on Delivery, Easy EMI, or Same-Day Dispatch?",
            "cta": "Vote to unlock weekend priority benefit"
        },
        {
            "day": "Day 6 (Sat)",
            "channel": "Meta Feed Ad",
            "goal": "Self-Healed High-Trust Offer",
            "hook": "Zero-risk weekend bundle with 7-day replacement guarantee & verified ratings.",
            "cta": "Order via WhatsApp in 30 seconds"
        },
        {
            "day": "Day 7 (Sun)",
            "channel": "Email + WhatsApp Follow-Up",
            "goal": "Ghosted Lead Recovery Push",
            "hook": "Weekly wrap-up + personalized objection-buster for warm inquiries.",
            "cta": "Book 2-min callback or confirm COD"
        }
    ]
    return days
