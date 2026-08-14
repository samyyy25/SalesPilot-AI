// ============================================================
// Field Console — demo frontend. Plain JS, no build step, so
// `uvicorn app.main:app --reload` is the only command needed.
// ============================================================
const API = "";
let TOKEN = localStorage.getItem("asp_token") || null;
let SESSION_ID = localStorage.getItem("asp_session") || null;

function authHeaders() {
  return TOKEN ? { Authorization: `Bearer ${TOKEN}` } : {};
}

async function api(path, opts = {}) {
  const res = await fetch(API + path, {
    ...opts,
    headers: { "Content-Type": "application/json", ...authHeaders(), ...(opts.headers || {}) },
  });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`${res.status}: ${body}`);
  }
  return res.json();
}

// --- Quick start: silently create/login a demo account + session ---
async function quickStart() {
  const statusChip = document.getElementById("statusChip");
  try {
    if (!SESSION_ID) {
      SESSION_ID = "demo-" + Math.random().toString(36).slice(2, 10);
      localStorage.setItem("asp_session", SESSION_ID);
    }
    if (!TOKEN) {
      const email = "demo." + SESSION_ID + "@example.com";
      const data = await api("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({ email, password: "demo-password-123", full_name: "Demo Owner" }),
      });
      TOKEN = data.access_token;
      localStorage.setItem("asp_token", TOKEN);
    }
    statusChip.textContent = "online · session " + SESSION_ID;
    statusChip.classList.add("online");
    startOnboarding();
    loadLeads();
  } catch (e) {
    statusChip.textContent = "offline — check server";
    console.error(e);
  }
}

// --- Tabs ---
document.querySelectorAll(".tab-btn").forEach((btn) => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab-btn").forEach((b) => b.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((p) => p.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("panel-" + btn.dataset.tab).classList.add("active");
    if (btn.dataset.tab === "crm") loadCrmBoard();
    if (btn.dataset.tab === "analytics") loadAnalytics();
    if (btn.dataset.tab === "voice" || btn.dataset.tab === "whatsapp") loadLeadSelectors();
    if (btn.dataset.tab === "outreach") loadOutreach();
  });
});

// --- 1. Onboarding chat ---
function appendChat(container, role, text) {
  const div = document.createElement("div");
  div.className = "chat-msg " + role;
  div.innerHTML = `<span class="bubble">${text}</span>`;
  container.appendChild(div);
  container.scrollTop = container.scrollHeight;
}

function startOnboarding() {
  const win = document.getElementById("chatWindow");
  win.innerHTML = "";
  appendChat(win, "assistant", "Hi! I'm your AI sales employee. Let's start simple — what's your company called, and what do you sell?");
}

async function sendOnboardingMessage() {
  const input = document.getElementById("chatInput");
  const text = input.value.trim();
  if (!text) return;
  const win = document.getElementById("chatWindow");
  appendChat(win, "user", text);
  input.value = "";
  try {
    const data = await api("/api/onboarding/chat", {
      method: "POST",
      body: JSON.stringify({ session_id: SESSION_ID, message: text }),
    });
    appendChat(win, "assistant", data.reply);
    if (data.onboarding_complete && data.company_profile) {
      renderProfile(data.company_profile);
    }
  } catch (e) {
    appendChat(win, "assistant", "(connection error — is the server running?)");
  }
}

function renderProfile(profile) {
  const card = document.getElementById("profileCard");
  const grid = document.getElementById("profileGrid");
  card.style.display = "block";
  grid.innerHTML = "";
  const fields = [
    ["Company", profile.company_name], ["Industries", (profile.industries || []).join(", ")],
    ["Target audience", profile.target_audience], ["Pricing", profile.pricing],
    ["Products", (profile.products || []).join(", ")], ["Services", (profile.services || []).join(", ")],
    ["Differentiators", profile.differentiators], ["Location", profile.location],
  ];
  fields.forEach(([label, value]) => {
    const f = document.createElement("div");
    f.className = "field";
    f.innerHTML = `<b>${label}</b>${value || "—"}`;
    grid.appendChild(f);
  });
}

document.getElementById("chatSendBtn").addEventListener("click", sendOnboardingMessage);
document.getElementById("chatInput").addEventListener("keydown", (e) => { if (e.key === "Enter") sendOnboardingMessage(); });

// --- 2. Leads ---
async function loadLeads() {
  try {
    const data = await api(`/api/leads/${SESSION_ID}`);
    renderLeadsTable(data.qualified_leads.length ? data.qualified_leads : data.lead_list);
  } catch (e) { /* no leads yet */ }
}

function renderLeadsTable(leads) {
  const wrap = document.getElementById("leadsTableWrap");
  if (!leads || !leads.length) {
    wrap.innerHTML = '<div class="empty-state">No leads yet — generate demo leads or upload a CSV.</div>';
    return;
  }
  const hasScore = leads[0].lead_score !== undefined;
  let rows = leads.map((l) => `
    <tr>
      <td>${l.name || "—"}</td>
      <td>${l.company_name || "—"}</td>
      <td>${l.industry || "—"}</td>
      <td>${l.city || "—"}</td>
      ${hasScore ? `<td>${l.lead_score}</td><td><span class="priority-tag priority-${l.priority}">${l.priority}</span></td>` : ""}
    </tr>`).join("");
  wrap.innerHTML = `<table><thead><tr>
      <th>Name</th><th>Company</th><th>Industry</th><th>City</th>
      ${hasScore ? "<th>Score</th><th>Priority</th>" : ""}
    </tr></thead><tbody>${rows}</tbody></table>`;
}

document.getElementById("demoLeadsBtn").addEventListener("click", async () => {
  const data = await api("/api/leads/import", {
    method: "POST",
    body: JSON.stringify({ session_id: SESSION_ID, leads: [], generate_demo: true }),
  });
  renderLeadsTable(data.lead_list);
});

document.getElementById("csvBtnLabel").addEventListener("click", () => document.getElementById("csvFile").click());
document.getElementById("csvFile").addEventListener("change", async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const form = new FormData();
  form.append("session_id", SESSION_ID);
  form.append("file", file);
  const res = await fetch("/api/leads/upload-csv", { method: "POST", headers: authHeaders(), body: form });
  const data = await res.json();
  renderLeadsTable(data.lead_list);
});

// --- 3. Pipeline ---
document.getElementById("runPipelineBtn").addEventListener("click", async () => {
  const status = document.getElementById("pipelineStatus");
  status.textContent = "Running: lead_qualification → research → sales_pitch → crm → analytics …";
  try {
    const data = await api("/api/pipeline/run", { method: "POST", body: JSON.stringify({ session_id: SESSION_ID }) });
    status.textContent = `Done. ${data.qualified_leads.length} leads qualified and scored.`;
    renderLeadsTable(data.qualified_leads);
  } catch (e) {
    status.textContent = "Pipeline failed — check server logs.";
  }
});

// --- 4. Outreach ---
async function loadOutreach() {
  const wrap = document.getElementById("outreachWrap");
  try {
    const data = await api(`/api/leads/${SESSION_ID}`);
    const leads = data.qualified_leads;
    if (!leads.length) { wrap.innerHTML = '<div class="empty-state">Run the pipeline first.</div>'; return; }
    const pipeline = await api("/api/pipeline/run", { method: "POST", body: JSON.stringify({ session_id: SESSION_ID }) });
    wrap.innerHTML = "";
    leads.forEach((lead) => {
      const material = pipeline.sales_material[lead.id] || {};
      const div = document.createElement("div");
      div.innerHTML = `<h3 style="font-family:var(--font-mono); font-size:13px;">${lead.name} — ${lead.company_name}</h3>` +
        Object.entries(material).map(([type, text]) =>
          `<div style="margin-bottom:10px;"><b style="font-family:var(--font-mono); font-size:11px; text-transform:uppercase;">${type.replace('_',' ')}</b><pre class="material">${text}</pre></div>`
        ).join("");
      wrap.appendChild(div);
    });
  } catch (e) {
    wrap.innerHTML = '<div class="empty-state">Run the pipeline first.</div>';
  }
}

// --- Shared lead selectors for voice + whatsapp ---
async function loadLeadSelectors() {
  const data = await api(`/api/leads/${SESSION_ID}`);
  const leads = data.qualified_leads.length ? data.qualified_leads : data.lead_list;
  [document.getElementById("voiceLeadSelect"), document.getElementById("waLeadSelect")].forEach((sel) => {
    sel.innerHTML = leads.map((l) => `<option value="${l.id}">${l.name} — ${l.company_name}</option>`).join("");
  });
}

// --- 5. Voice ---
document.getElementById("voiceSendBtn").addEventListener("click", async () => {
  const input = document.getElementById("voiceInput");
  const text = input.value.trim();
  if (!text) return;
  const leadId = document.getElementById("voiceLeadSelect").value;
  const win = document.getElementById("voiceWindow");
  appendChat(win, "user", text);
  input.value = "";
  const data = await api("/api/voice/turn", {
    method: "POST",
    body: JSON.stringify({ session_id: SESSION_ID, lead_id: leadId, message: text }),
  });
  appendChat(win, "assistant", data.agent_reply);
});

document.getElementById("endCallBtn").addEventListener("click", async () => {
  const leadId = document.getElementById("voiceLeadSelect").value;
  if (!leadId) return;
  const data = await api(`/api/voice/end/${SESSION_ID}/${leadId}`, { method: "POST" });
  document.getElementById("callSummary").textContent = "Summary: " + data.call_summary;
});

// --- 6. WhatsApp ---
document.getElementById("waSendBtn").addEventListener("click", async () => {
  const leadId = document.getElementById("waLeadSelect").value;
  const messageType = document.getElementById("waMessageType").value;
  if (!leadId) return;
  const data = await api("/api/whatsapp/send", {
    method: "POST",
    body: JSON.stringify({ session_id: SESSION_ID, lead_id: leadId, message_type: messageType }),
  });
  renderWaHistory(data.whatsapp_history);
});

function renderWaHistory(history) {
  const wrap = document.getElementById("waHistory");
  wrap.innerHTML = history.slice().reverse().map((h) =>
    `<div class="chat-msg assistant"><span class="bubble">${h.body}</span></div>`
  ).join("");
}

// --- 7. CRM board ---
const STAGE_LABELS = { new_lead: "New Lead", qualified: "Qualified", contacted: "Contacted", interested: "Interested",
  meeting_booked: "Meeting Booked", proposal_sent: "Proposal Sent", won: "Won", lost: "Lost" };
const STAGE_ORDER = Object.keys(STAGE_LABELS);

async function loadCrmBoard() {
  const [crmData, leadsData] = await Promise.all([
    api(`/api/crm/${SESSION_ID}`),
    api(`/api/leads/${SESSION_ID}`),
  ]);
  const leadsById = {};
  (leadsData.qualified_leads.length ? leadsData.qualified_leads : leadsData.lead_list).forEach((l) => (leadsById[l.id] = l));

  const board = document.getElementById("pipelineBoard");
  board.innerHTML = STAGE_ORDER.map((stage) => {
    const cards = Object.entries(crmData.crm_state)
      .filter(([, v]) => v.stage === stage)
      .map(([leadId]) => {
        const lead = leadsById[leadId];
        if (!lead) return "";
        const nextStage = STAGE_ORDER[Math.min(STAGE_ORDER.indexOf(stage) + 1, STAGE_ORDER.length - 1)];
        return `<div class="pipeline-card">${lead.name}<br><small>${lead.company_name}</small>
          <div style="margin-top:6px;"><button class="secondary" style="font-size:9px; padding:3px 6px;"
            onclick="moveCrmStage('${leadId}','${nextStage}')">Advance →</button></div></div>`;
      }).join("");
    return `<div class="pipeline-col"><h3>${STAGE_LABELS[stage]}</h3>${cards}</div>`;
  }).join("");
}

async function moveCrmStage(leadId, stage) {
  await api("/api/crm/update", { method: "POST", body: JSON.stringify({ session_id: SESSION_ID, lead_id: leadId, stage }) });
  loadCrmBoard();
}
window.moveCrmStage = moveCrmStage;

// --- 8. Analytics ---
async function loadAnalytics() {
  const data = await api(`/api/analytics/${SESSION_ID}`);
  const grid = document.getElementById("metricsGrid");
  const tiles = [
    ["Total leads", data.total_leads], ["Qualified", data.qualified_leads],
    ["Calls", data.calls_made], ["Emails / assets", data.emails_sent],
    ["WhatsApp sent", data.whatsapp_messages_sent], ["Meetings booked", data.meetings_booked],
    ["Deals won", data.deals_won], ["Conversion rate", data.conversion_rate + "%"],
  ];
  grid.innerHTML = tiles.map(([label, value]) =>
    `<div class="metric-tile"><div class="value">${value}</div><div class="label">${label}</div></div>`
  ).join("");
  document.getElementById("analyticsSummary").textContent = data.summary || "";
}
document.getElementById("refreshAnalyticsBtn").addEventListener("click", loadAnalytics);

// --- Boot ---
quickStart();
