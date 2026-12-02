const SAMPLES = {
  bug: "Urgent bug after v2.4 release: Safari 18 users cannot finish checkout because the Pay button freezes on click. Priya will inspect payment webhook logs today, and Marcus should prepare a rollback if no fix is ready by 3 PM.",
  meeting: "Weekly product sync with Maya and Leo: Beta customers are very happy with the CSV export speed, though several requested dark mode and Slack alerts before launch. Leo will draft the Slack webhook spec by Friday, and Maya will schedule user interviews next week.",
  support: "Hi support, we are trying to upgrade our Northstar Labs workspace to the Pro plan, but our corporate Visa card keeps failing with error 402. Could someone from billing review our account before renewal tomorrow?",
  feature: "Customer feedback: Teams love the dashboard charts, but managers want an automated Monday morning PDF digest emailed to stakeholders so nobody has to log in manually each week."
};

const textInput = document.getElementById("textInput");
const timeoutInput = document.getElementById("timeoutInput");
const analyzeBtn = document.getElementById("analyzeBtn");
const timeoutBtn = document.getElementById("timeoutBtn");
const copyBtn = document.getElementById("copyBtn");
const statusBanner = document.getElementById("statusBanner");
const jsonOutput = document.getElementById("jsonOutput");
const healthDot = document.getElementById("healthDot");
const healthText = document.getElementById("healthText");

const tabJson = document.getElementById("tabJson");
const tabPreview = document.getElementById("tabPreview");
const jsonPanel = document.getElementById("jsonPanel");
const previewPanel = document.getElementById("previewPanel");
const structuredPreview = document.getElementById("structuredPreview");

let latestJsonText = "";

function switchTab(mode) {
  const showJson = mode === "json";
  tabJson.classList.toggle("active", showJson);
  tabPreview.classList.toggle("active", !showJson);
  tabJson.setAttribute("aria-selected", String(showJson));
  tabPreview.setAttribute("aria-selected", String(!showJson));
  jsonPanel.classList.toggle("hidden", !showJson);
  previewPanel.classList.toggle("hidden", showJson);
}

tabJson.addEventListener("click", () => switchTab("json"));
tabPreview.addEventListener("click", () => switchTab("preview"));

document.querySelectorAll("[data-sample]").forEach((btn) => {
  btn.addEventListener("click", () => {
    textInput.value = SAMPLES[btn.dataset.sample] || "";
    textInput.focus();
  });
});

async function loadHealth() {
  try {
    const res = await fetch("/health");
    const data = await res.json();
    if (data.timeout_seconds) {
      timeoutInput.value = data.timeout_seconds;
    }
    if (data.configured) {
      healthDot.className = "dot ok";
      healthText.textContent = `Ready · ${data.model}`;
    } else {
      healthDot.className = "dot warn";
      healthText.textContent = `GROQ_API_KEY missing · ${data.model}`;
    }
  } catch {
    healthDot.className = "dot err";
    healthText.textContent = "Server unreachable";
  }
}

function renderPreview(data) {
  structuredPreview.className = "preview-card";
  structuredPreview.innerHTML = "";

  const head = document.createElement("div");
  head.className = "preview-head";

  const title = document.createElement("h3");
  title.textContent = data.title || "Untitled";

  const badges = document.createElement("div");
  badges.className = "preview-badges";

  const catBadge = document.createElement("span");
  catBadge.className = "badge";
  catBadge.textContent = data.category;

  const sentBadge = document.createElement("span");
  sentBadge.className = "badge";
  sentBadge.textContent = data.sentiment;

  badges.append(catBadge, sentBadge);
  head.append(title, badges);

  const summary = document.createElement("p");
  summary.className = "preview-summary";
  summary.textContent = data.summary || "";

  const pointsBlock = document.createElement("div");
  pointsBlock.className = "preview-block";
  const pointsHeading = document.createElement("h4");
  pointsHeading.textContent = "Key Points";
  const pointsList = document.createElement("ul");
  const points = data.key_points && data.key_points.length ? data.key_points : ["No key points extracted."];
  points.forEach((p) => {
    const li = document.createElement("li");
    li.textContent = p;
    pointsList.appendChild(li);
  });
  pointsBlock.append(pointsHeading, pointsList);

  const actionsBlock = document.createElement("div");
  actionsBlock.className = "preview-block";
  const actionsHeading = document.createElement("h4");
  actionsHeading.textContent = "Action Items";
  const actionsList = document.createElement("ul");
  if (data.action_items && data.action_items.length) {
    data.action_items.forEach((item) => {
      const li = document.createElement("li");
      li.textContent = `[${item.priority}] ${item.task} — Owner: ${item.owner}`;
      actionsList.appendChild(li);
    });
  } else {
    const li = document.createElement("li");
    li.textContent = "No action items found.";
    actionsList.appendChild(li);
  }
  actionsBlock.append(actionsHeading, actionsList);

  structuredPreview.append(head, summary, pointsBlock, actionsBlock);
}

function resetPreview() {
  structuredPreview.className = "preview-empty";
  structuredPreview.textContent =
    "Run an analysis to inspect the formatted summary, key points, and action items.";
}

async function analyze(overrideTimeout = null) {
  const text = textInput.value.trim();
  if (!text) {
    statusBanner.className = "banner err";
    statusBanner.textContent = "Please enter some text or click a sample button first.";
    return;
  }

  const timeoutVal = overrideTimeout ?? Number(timeoutInput.value);
  analyzeBtn.disabled = true;
  timeoutBtn.disabled = true;
  copyBtn.disabled = true;
  statusBanner.className = "banner hidden";
  jsonOutput.textContent = "Calling LLM and validating structured JSON...";
  resetPreview();

  try {
    const res = await fetch("/analyze", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text,
        timeout_seconds: Number.isFinite(timeoutVal) && timeoutVal > 0 ? timeoutVal : null
      })
    });

    const body = await res.json();
    latestJsonText = JSON.stringify(body, null, 2);
    jsonOutput.textContent = latestJsonText;
    copyBtn.disabled = false;

    if (res.ok && body.status === "ok") {
      statusBanner.className = "banner ok";
      statusBanner.textContent = `Success (HTTP ${res.status}) · Structured JSON extracted via ${body.model}`;
      if (body.data) {
        renderPreview(body.data);
      }
    } else {
      statusBanner.className = "banner err";
      statusBanner.textContent = `HTTP ${res.status} (${body.error || "error"}): ${body.message || "Request failed politely."}`;
      switchTab("json");
    }
  } catch (err) {
    statusBanner.className = "banner err";
    statusBanner.textContent = "Could not reach the backend server. Make sure FastAPI is running.";
    jsonOutput.textContent = JSON.stringify({ error: String(err) }, null, 2);
    switchTab("json");
  } finally {
    analyzeBtn.disabled = false;
    timeoutBtn.disabled = false;
  }
}

copyBtn.addEventListener("click", async () => {
  if (!latestJsonText) return;
  try {
    await navigator.clipboard.writeText(latestJsonText);
    const oldText = copyBtn.textContent;
    copyBtn.textContent = "Copied!";
    setTimeout(() => {
      copyBtn.textContent = oldText;
    }, 1400);
  } catch {
    // Ignore clipboard permission errors
  }
});

analyzeBtn.addEventListener("click", () => analyze());
timeoutBtn.addEventListener("click", () => analyze(0.001));

loadHealth();
