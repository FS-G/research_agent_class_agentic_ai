const API_BASE = window.API_BASE || "";

const timeline = document.getElementById("timeline");
const reportEl = document.getElementById("report");
const statusPill = document.getElementById("status-pill");
const runBtn = document.getElementById("run");
const queryEl = document.getElementById("query");

const money = new Intl.NumberFormat("en-PK", {
  maximumFractionDigits: 0,
});

const setStatus = (label, cls) => {
  statusPill.textContent = label;
  statusPill.className = `pill ${cls}`;
};

const fmtNumber = (value) => money.format(Math.round((value ?? 0) * 100) / 100);
const fmtPct = (value) => `${(((value ?? 0) * 100)).toFixed(1)}%`;

const kvBlock = (pairs) => {
  const cells = pairs
    .filter(([, value]) => value !== null && value !== undefined)
    .map(([label, value]) => `<div><span>${label}</span><b>${value}</b></div>`)
    .join("");
  return cells && `<div class="kv">${cells}</div>`;
};

const chips = (items) =>
  (items || []).map((item) => `<span class="chip">${item}</span>`).join("");

const sourcesBlock = (sources) => {
  const list = chips((sources || []).slice(0, 8));
  return list && `<div class="chips">${list}</div>`;
};

const detailBlock = (title, body) =>
  body && `<details><summary>${title}</summary>${body}</details>`;

const payloadRenderers = {
  research: (p) =>
    [
      `<p class="event-reason">${p.summary || ""}</p>`,
      sourcesBlock(p.sources),
      detailBlock(
        "View extracted assumptions",
        `<pre>${JSON.stringify(p.assumptions || {}, null, 2)}</pre>`
      ),
    ]
      .filter(Boolean)
      .join(""),
  analyst: (p) =>
    kvBlock([
      ["NPV (PKR)", fmtNumber(p.npv)],
      ["IRR", p.irr === null ? null : fmtPct(p.irr)],
      ["Payback (yrs)", p.payback_years],
      ["CO\u2082 offset (t)", fmtNumber(p.co2_offset_tons)],
      ["Annual savings", fmtNumber(p.finance?.annual_savings_pkr)],
    ]) +
    detailBlock(
      "View risk matrix",
      `<pre>${JSON.stringify(p.risks || [], null, 2)}</pre>`
    ),
  critic: (p) => {
    const score = `<div class="kv"><div><span>Evidence score</span><b>${(
      p.score ?? 0
    ).toFixed(2)}</b></div></div>`;
    const missing = chips(p.missing_facts);
    return score + (missing && `<div class="chips">${missing}</div>`);
  },
  default: () => "",
};

const handoffBlock = (target) =>
  target && target !== "end"
    ? `<div class="handoff">handoff &rarr; ${target}</div>`
    : "";

const addEvent = (event) => {
  const renderer = payloadRenderers[event.type] || payloadRenderers.default;
  const time = new Date(event.timestamp || Date.now()).toLocaleTimeString();
  const running = event.phase === "running";
  const icon = running ? '<span class="spinner"></span> ' : "";
  const card = document.createElement("div");
  card.className = `event ${running ? "event-running" : ""}`;
  card.dataset.node = event.type;
  card.innerHTML = [
    `<div class="event-head">`,
    `<span class="event-title">${icon}${event.label || event.type}</span>`,
    `<span class="event-time">${time}</span>`,
    `</div>`,
    event.reason ? `<p class="event-reason">${event.reason}</p>` : "",
    renderer(event.payload || {}),
    handoffBlock(event.handoff_to),
  ].join("");
  timeline.appendChild(card);
  timeline.scrollTop = timeline.scrollHeight;
};

const renderReport = (markdown) => {
  reportEl.classList.remove("report-empty");
  reportEl.innerHTML = window.marked.parse(markdown);
};

const addError = (event) => {
  setStatus("failed", "failed");
  reportEl.classList.add("report-empty");
  reportEl.textContent = "No report — the run failed. See the error on the left.";
  const time = new Date(event.timestamp || Date.now()).toLocaleTimeString();
  const detail = event.payload?.detail
    ? `<details><summary>Stack trace</summary><pre>${event.payload.detail}</pre></details>`
    : "";
  const card = document.createElement("div");
  card.className = "event";
  card.dataset.node = "error";
  card.innerHTML = [
    `<div class="event-head">`,
    `<span class="event-title">${event.label || "Error"}</span>`,
    `<span class="event-time">${time}</span>`,
    `</div>`,
    `<p class="event-reason">${event.reason || "The agent run failed."}</p>`,
    detail,
  ].join("");
  timeline.appendChild(card);
  timeline.scrollTop = timeline.scrollHeight;
};

const eventHandlers = {
  start: () => setStatus("running", "running"),
  done: () => setStatus("done", "done"),
  error: (event) => addError(event),
};

const handleEvent = (event) => {
  (eventHandlers[event.type] || (() => addEvent(event)))();
  event.report && renderReport(event.report);
};

const parseChunk = (buffer) => {
  const parts = buffer.split("\n\n");
  const rest = parts.pop();
  parts
    .map((block) => block.replace(/^data: /, "").trim())
    .filter(Boolean)
    .map((json) => JSON.parse(json))
    .forEach(handleEvent);
  return rest;
};

const streamResponse = async (response) => {
  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  let chunk = await reader.read();
  while (!chunk.done) {
    buffer = parseChunk(buffer + decoder.decode(chunk.value, { stream: true }));
    chunk = await reader.read();
  }
};

const analyze = async () => {
  timeline.innerHTML = "";
  reportEl.classList.add("report-empty");
  reportEl.textContent = "Agents are working...";
  runBtn.disabled = true;
  setStatus("running", "running");

  const response = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query: queryEl.value }),
  }).catch((err) => ({ ok: false, error: err }));

  const ok = Boolean(response.ok && response.body);
  const fail = () =>
    addError({
      label: "Request failed",
      reason: `Could not reach the backend at ${API_BASE}. Is it running? (${
        response.error?.message || response.status
      })`,
    });
  await { true: () => streamResponse(response), false: fail }[ok]();

  statusPill.textContent === "running" && setStatus("done", "done");
  runBtn.disabled = false;
};

runBtn.addEventListener("click", analyze);
