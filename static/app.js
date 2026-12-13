let tfiChart = null;
let objChart = null;
let featChart = null;

function formatINR(n) {
  return "₹" + Number(n || 0).toLocaleString("en-IN");
}

function switchTab(name) {
  document.querySelectorAll(".tab-panel").forEach(p => p.classList.add("hidden"));
  document.querySelectorAll(".tab-btn").forEach(b => b.classList.remove("active"));
  document.getElementById("tab-" + name).classList.remove("hidden");
  document.querySelector(`[data-tab="${name}"]`).classList.add("active");
  if (name === "dashboard" || name === "ml") loadAnalytics();
  if (name === "leads") loadLeads();
  if (name === "planner") loadContentPlan();
}

async function loadAnalytics() {
  const res = await fetch("/api/analytics");
  const data = await res.json();
  const s = data.summary;
  const m = data.ml_metrics;

  document.getElementById("kpi-saved").textContent = formatINR(s.total_ad_spend_saved_inr);
  document.getElementById("kpi-tfi-drop").textContent = `-${s.avg_tfi_reduction} pts`;
  document.getElementById("kpi-stuck").textContent = formatINR(s.stuck_pipeline_inr);
  document.getElementById("kpi-recoverable").textContent = formatINR(s.recoverable_pipeline_inr);

  // Recent simulations table
  const tbody = document.getElementById("recent-sims-body");
  tbody.innerHTML = s.recent_simulations.map(sim => `
    <tr>
      <td class="py-2.5 pr-4 font-medium text-white">${sim.title}</td>
      <td class="py-2.5 pr-4 text-slate-400">${sim.industry} · ${sim.target_tier}</td>
      <td class="py-2.5 pr-4"><span class="text-rose-400">${sim.tfi_before}</span> → <span class="text-emerald-400 font-semibold">${sim.tfi_after}</span></td>
      <td class="py-2.5 pr-4 text-teal-400 font-semibold">${sim.conv_before}% → ${sim.conv_after}%</td>
      <td class="py-2.5 text-emerald-400 font-bold">${formatINR(sim.saved_inr)}</td>
    </tr>
  `).join("");

  // TFI History Chart
  const labels = s.recent_simulations.slice(0, 6).reverse().map(x => x.title.slice(0, 18));
  const beforeData = s.recent_simulations.slice(0, 6).reverse().map(x => x.tfi_before);
  const afterData = s.recent_simulations.slice(0, 6).reverse().map(x => x.tfi_after);

  if (tfiChart) tfiChart.destroy();
  tfiChart = new Chart(document.getElementById("tfiHistoryChart"), {
    type: "bar",
    data: {
      labels,
      datasets: [
        { label: "TFI Before Fix", data: beforeData, backgroundColor: "#F43F5E", borderRadius: 6 },
        { label: "TFI After Self-Heal", data: afterData, backgroundColor: "#10B981", borderRadius: 6 }
      ]
    },
    options: { plugins: { legend: { labels: { color: "#CBD5E1" } } }, scales: { x: { ticks: { color: "#94A3B8" } }, y: { ticks: { color: "#94A3B8" } } } }
  });

  // Objection Chart
  const objKeys = Object.keys(s.objection_breakdown);
  const objVals = Object.values(s.objection_breakdown);
  if (objChart) objChart.destroy();
  objChart = new Chart(document.getElementById("objectionChart"), {
    type: "doughnut",
    data: {
      labels: objKeys,
      datasets: [{ data: objVals, backgroundColor: ["#F43F5E", "#F59E0B", "#3B82F6", "#14B8A6", "#8B5CF6", "#10B981"], borderWidth: 0 }]
    },
    options: { plugins: { legend: { position: "bottom", labels: { color: "#CBD5E1", boxWidth: 10 } } } }
  });

  // ML Cards
  document.getElementById("ml-cards").innerHTML = `
    <div class="glass rounded-2xl p-5">
      <div class="text-xs text-slate-400 uppercase">TFI Predictor (${m.tfi_regressor.algorithm})</div>
      <div class="text-2xl font-extrabold text-blue-400 mt-1">R² = ${m.tfi_regressor.r2_score}</div>
      <div class="text-xs text-slate-400 mt-1">MAE: ${m.tfi_regressor.mae} pts · ${m.campaign_dataset_rows} campaigns</div>
    </div>
    <div class="glass rounded-2xl p-5">
      <div class="text-xs text-slate-400 uppercase">Conversion Forecaster</div>
      <div class="text-2xl font-extrabold text-teal-400 mt-1">R² = ${m.conversion_regressor.r2_score}</div>
      <div class="text-xs text-slate-400 mt-1">MAE: ±${m.conversion_regressor.mae_pct}% conversion rate</div>
    </div>
    <div class="glass rounded-2xl p-5">
      <div class="text-xs text-slate-400 uppercase">Lead Scorer (${m.lead_classifier.algorithm})</div>
      <div class="text-2xl font-extrabold text-emerald-400 mt-1">${(m.lead_classifier.accuracy*100).toFixed(1)}% Acc</div>
      <div class="text-xs text-slate-400 mt-1">F1: ${(m.lead_classifier.f1_score*100).toFixed(1)}% · ROC-AUC: ${(m.lead_classifier.roc_auc*100).toFixed(1)}%</div>
    </div>
  `;

  if (featChart) featChart.destroy();
  featChart = new Chart(document.getElementById("mlFeatureChart"), {
    type: "bar",
    data: {
      labels: m.top_tfi_features.map(x => x[0].replaceAll("_", " ")),
      datasets: [{ label: "Importance (%)", data: m.top_tfi_features.map(x => +(x[1]*100).toFixed(1)), backgroundColor: "#0D9488", borderRadius: 6 }]
    },
    options: { indexAxis: "y", plugins: { legend: { display: false } }, scales: { x: { ticks: { color: "#94A3B8" } }, y: { ticks: { color: "#CBD5E1" } } } }
  });
}

document.getElementById("sim-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const btn = document.getElementById("sim-submit-btn");
  btn.textContent = "Simulating 6 Bharat Buyer Twins...";
  btn.disabled = true;

  const fd = new FormData(e.target);
  fd.set("has_cod", e.target.has_cod.checked ? "true" : "false");
  fd.set("has_emi", e.target.has_emi.checked ? "true" : "false");
  fd.set("has_social_proof", e.target.has_social_proof.checked ? "true" : "false");

  const res = await fetch("/api/simulate", { method: "POST", body: fd });
  const data = await res.json();
  const ml = data.ml_prediction;
  const sw = data.swarm;

  document.getElementById("sim-empty").classList.add("hidden");
  document.getElementById("sim-results").classList.remove("hidden");

  document.getElementById("res-tfi").textContent = `${ml.trust_friction_index}/100`;
  document.getElementById("res-risk").textContent = ml.risk_tier;
  document.getElementById("res-conv").textContent = `${ml.predicted_conversion_pct}%`;
  document.getElementById("res-ctr").textContent = `Est. CTR: ${ml.predicted_ctr_pct}%`;
  document.getElementById("res-at-risk").textContent = formatINR(ml.ad_spend_at_risk_inr);
  document.getElementById("res-opt-conv").textContent = `${ml.optimized_conversion_pct}%`;
  document.getElementById("res-saved").textContent = `Saves ${formatINR(ml.projected_budget_saved_inr)}`;
  document.getElementById("res-ai-mode").textContent = sw.ai_mode;
  document.getElementById("res-rewritten").textContent = sw.rewritten_campaign;

  const posterBox = document.getElementById("res-poster-box");
  if (sw.poster_critique) {
    posterBox.classList.remove("hidden");
    posterBox.innerHTML = `<div class="font-bold mb-1">Multimodal Poster Critique (Visual Trust: ${sw.poster_critique.visual_trust_score}/100)</div>` +
      sw.poster_critique.findings.map(f => `<div>• ${f}</div>`).join("");
  } else {
    posterBox.classList.add("hidden");
  }

  document.getElementById("persona-grid").innerHTML = sw.persona_reactions.map(p => {
    const badge = p.sentiment === "positive" ? "badge-hot" : (p.sentiment === "warning" ? "badge-warm" : "badge-cold");
    return `
      <div class="bg-slate-900/90 border border-slate-800 rounded-xl p-3.5 space-y-2">
        <div class="flex items-center justify-between gap-2">
          <div class="flex items-center gap-2">
            <div class="w-8 h-8 rounded-full bg-slate-800 flex items-center justify-center text-xs font-bold text-teal-300">${p.avatar}</div>
            <div>
              <div class="text-xs font-bold text-white">${p.name}</div>
              <div class="text-[10px] text-slate-400">${p.role} · ${p.city}</div>
            </div>
          </div>
          <span class="px-2 py-0.5 rounded-full text-[10px] font-semibold ${badge}">${p.verdict}</span>
        </div>
        <p class="text-xs text-slate-200 italic">"${p.reaction}"</p>
        <div class="text-[11px] text-teal-400">Fix: ${p.fix_tip}</div>
      </div>
    `;
  }).join("");

  btn.textContent = "Run 6-Persona Bharat Swarm Simulation";
  btn.disabled = false;
});

async function runABBattle() {
  const payload = {
    campaign_a: {
      industry: "D2C Apparel", target_tier: "Tier-2 City", language_style: "English", channel: "Instagram Reels",
      price_inr: 1499, discount_pct: 70, budget_inr: 50000,
      ad_copy: document.getElementById("ab-copy-a").value,
      has_cod: document.getElementById("ab-cod-a").checked,
      has_social_proof: document.getElementById("ab-proof-a").checked
    },
    campaign_b: {
      industry: "D2C Apparel", target_tier: "Tier-2 City", language_style: "Tanglish", channel: "Instagram Reels",
      price_inr: 1499, discount_pct: 15, budget_inr: 50000,
      ad_copy: document.getElementById("ab-copy-b").value,
      has_cod: document.getElementById("ab-cod-b").checked,
      has_social_proof: document.getElementById("ab-proof-b").checked
    }
  };
  const res = await fetch("/api/ab-battle", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(payload) });
  const d = await res.json();
  document.getElementById("ab-result").classList.remove("hidden");
  document.getElementById("ab-winner").textContent = `${d.winner} Wins!`;
  document.getElementById("ab-verdict").textContent = d.verdict_note;
  document.getElementById("ab-card-a").innerHTML = `
    <div class="font-bold text-blue-400 mb-2">Campaign A (Power Score: ${d.score_a})</div>
    <div>TFI Friction: <strong>${d.result_a.trust_friction_index}/100</strong></div>
    <div>Predicted Conversion: <strong>${d.result_a.predicted_conversion_pct}%</strong></div>
    <div>Ad Spend at Risk: <strong class="text-rose-400">${formatINR(d.result_a.ad_spend_at_risk_inr)}</strong></div>
  `;
  document.getElementById("ab-card-b").innerHTML = `
    <div class="font-bold text-teal-400 mb-2">Campaign B (Power Score: ${d.score_b})</div>
    <div>TFI Friction: <strong>${d.result_b.trust_friction_index}/100</strong></div>
    <div>Predicted Conversion: <strong>${d.result_b.predicted_conversion_pct}%</strong></div>
    <div>Ad Spend at Risk: <strong class="text-emerald-400">${formatINR(d.result_b.ad_spend_at_risk_inr)}</strong></div>
  `;
}

async function loadLeads() {
  const res = await fetch("/api/leads");
  const d = await res.json();
  document.getElementById("leads-table-body").innerHTML = d.leads.map(l => {
    const cls = l.priority === "Hot" ? "badge-hot" : (l.priority === "Warm" ? "badge-warm" : "badge-cold");
    return `
      <tr>
        <td class="py-2.5 pr-3"><div class="font-semibold text-white">${l.name}</div><div class="text-[10px] text-slate-400">${l.source} · ${l.city_tier}</div></td>
        <td class="py-2.5 pr-3 text-amber-300">${l.objection_type}</td>
        <td class="py-2.5 pr-3 font-semibold">${formatINR(l.deal_value_inr)}</td>
        <td class="py-2.5 pr-3"><span class="px-2 py-0.5 rounded-full text-[10px] font-semibold ${cls}">${l.recovery_score}% (${l.priority})</span></td>
        <td class="py-2.5"><button onclick='triggerFollowup(${JSON.stringify(l)})' class="px-2.5 py-1 rounded-lg bg-teal-600/80 hover:bg-teal-500 text-white text-[11px]">Draft Reply</button></td>
      </tr>
    `;
  }).join("");
}

async function triggerFollowup(lead) {
  const res = await fetch(`/api/leads/${lead.id}/followup`, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ ...lead, language: "Tanglish" })
  });
  const d = await res.json();
  const box = document.getElementById("lead-kit-box");
  box.classList.remove("hidden");
  document.getElementById("kit-obj").textContent = d.followup.objection;
  document.getElementById("kit-score").textContent = `Recovery Ready`;
  document.getElementById("kit-msg").textContent = d.followup.whatsapp_message;
  document.getElementById("kit-wa").href = d.followup.whatsapp_link;
}

document.getElementById("lead-form").addEventListener("submit", async (e) => {
  e.preventDefault();
  const fd = new FormData(e.target);
  const body = Object.fromEntries(fd.entries());
  const res = await fetch("/api/score-lead", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  const d = await res.json();
  const box = document.getElementById("lead-kit-box");
  box.classList.remove("hidden");
  document.getElementById("kit-obj").textContent = d.scoring.detected_objection;
  document.getElementById("kit-score").textContent = `ML Score: ${d.scoring.recovery_score_pct}% → ${d.scoring.post_followup_score_pct}%`;
  document.getElementById("kit-msg").textContent = d.followup.whatsapp_message;
  document.getElementById("kit-wa").href = d.followup.whatsapp_link;
  loadLeads();
});

async function loadContentPlan() {
  const res = await fetch("/api/content-plan", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      industry: document.getElementById("plan-industry").value,
      top_objection: document.getElementById("plan-obj").value,
      language: "Tanglish"
    })
  });
  const d = await res.json();
  document.getElementById("calendar-grid").innerHTML = d.calendar.map(c => `
    <div class="glass rounded-2xl p-4 space-y-2">
      <div class="flex items-center justify-between">
        <span class="text-xs font-bold text-blue-400">${c.day}</span>
        <span class="text-[11px] px-2 py-0.5 rounded-full bg-slate-800 text-teal-300">${c.channel}</span>
      </div>
      <div class="text-sm font-semibold text-white">${c.goal}</div>
      <p class="text-xs text-slate-300 leading-relaxed">${c.hook}</p>
      <div class="text-[11px] text-emerald-400 font-medium pt-1">CTA: ${c.cta}</div>
    </div>
  `).join("");
}

loadAnalytics();
