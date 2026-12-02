const $ = id => document.getElementById(id);

const HISTORY_STORAGE_KEY = "researchai_sessions_v2";
const ACTIVE_SESSION_STORAGE_KEY = "researchai_active_session_v1";
const CLIENT_ID_STORAGE_KEY = "researchai_client_id";
const THEME_STORAGE_KEY = "researchai_theme";
const MAX_HISTORY_ITEMS = 100;
const INITIAL_HISTORY_LIMIT = 20;
const LOAD_MORE_STEP = 10;

const DEPTH_META = {
  quick: { label: "Quick", hint: "Fast overview · up to 3 web searches" },
  standard: { label: "Standard", hint: "Balanced report · up to 5 web searches" },
  deep: { label: "Deep", hint: "Deep dive · up to 8 web searches" }
};

const RESEARCH_EXAMPLES = [
  "AI market trends and startup ecosystem in India 2025–2026",
  "Top smartphones under ₹50,000 in India with full spec comparison",
  "Current state of solid-state EV batteries and commercialization timeline",
  "Open-weight vs proprietary LLMs for enterprise deployment",
  "Best budget laptops for software engineering and ML students in 2026",
  "India semiconductor mission progress and fabrication plant roadmap",
  "Comparison of PostgreSQL, Neon, Supabase, and Turso for serverless apps",
  "How agentic AI workflows are changing software testing and QA",
  "UPI global expansion and cross-border digital payments adoption",
  "Latest breakthroughs in fusion energy and private reactor startups",
  "Small modular nuclear reactors for AI data center power needs",
  "Edge AI hardware comparison: NVIDIA Jetson vs Apple Silicon vs Qualcomm",
  "RAG vs long-context models vs fine-tuning: cost and accuracy trade-offs",
  "Electric two-wheeler market in India: Ola vs Ather vs TVS vs Bajaj",
  "Quantum computing error correction milestones in 2025–2026",
  "Rise of voice AI agents in customer support and healthcare triage",
  "Best cloud GPU providers price-performance comparison for inference",
  "Impact of EU AI Act on global SaaS and AI product compliance",
  "CRISPR gene editing clinical approvals and pipeline therapies",
  "Humanoid robotics startups: Figure, Tesla Optimus, Unitree, and Agility",
  "FastAPI vs Go vs Rust for high-concurrency microservice APIs",
  "India renewable energy grid storage: pumped hydro vs BESS economics",
  "AI code editors and autonomous coding agents benchmark comparison",
  "SpaceX Starship vs Blue Origin New Glenn payload and launch economics",
  "Private credit vs venture debt trends in emerging startup markets",
  "Zero-trust network architecture best practices for hybrid cloud",
  "mRNA vaccine platforms beyond COVID-19: cancer and RSV trials",
  "Micro-LED vs OLED vs Mini-LED display technology roadmap",
  "Digital public infrastructure in India: ONDC, OCEN, and Aadhaar",
  "How multimodal models process video, audio, and long documents",
  "Carbon capture direct air capture cost per ton trends",
  "Autonomous delivery drones and regulatory approvals worldwide",
  "Best laptops with Snapdragon X Elite vs Apple M4 battery and dev benchmarks",
  "Synthetic data generation for training domain-specific AI models",
  "Post-quantum cryptography migration standards (NIST ML-KEM and ML-DSA)",
  "Global lithium, cobalt, and sodium-ion battery supply chain shifts",
  "AI-driven drug discovery companies and clinical trial outcomes",
  "Serverless containers comparison: Render vs Railway vs Fly.io vs Cloud Run",
  "Vertical SaaS opportunities in Indian logistics and manufacturing",
  "Humanoid and warehouse robotics adoption in e-commerce fulfillment",
  "Vector databases comparison: pgvector vs Qdrant vs Pinecone vs Milvus",
  "Solar perovskite tandem cell efficiency records and durability",
  "Browser automation frameworks comparison: Playwright vs Puppeteer vs Selenium",
  "Real-time fraud detection architectures using streaming ML",
  "Desalination membrane innovations for coastal water scarcity",
  "AI hardware accelerators beyond NVIDIA: AMD MI300, TPU, Groq, Cerebras",
  "Quick commerce unit economics in India: Blinkit, Zepto, and Instamart",
  "Local-first software architecture and CRDT sync engines",
  "Global data center cooling trends: direct-to-chip liquid vs immersion",
  "Humanoid tactile sensors and dexterous robotic manipulation advances",
  "OpenTelemetry adoption for distributed tracing in microservices",
  "GLP-1 weight-loss drugs market growth, generics, and oral formulations",
  "Smart glasses and spatial computing hardware roadmap after Vision Pro",
  "FinOps strategies to cut AWS, GCP, and Azure cloud bills by 30%",
  "Autonomous farming robots and precision agriculture ROI",
  "Passkeys and WebAuthn adoption replacing SMS OTP authentication",
  "India mutual fund SIP inflows and retail investing trends",
  "On-device mobile LLMs performance on flagship Android and iOS chips",
  "Green hydrogen production cost curve and electrolyzer technologies",
  "Supply chain resilience and China+1 manufacturing shift in electronics",
  "WebAssembly (Wasm) on the server: WASI 0.2 ecosystem and use cases",
  "Sleep science wearables accuracy comparison: Oura vs Whoop vs Apple Watch",
  "AI watermark detection and content provenance standards (C2PA)",
  "High-speed rail projects in India and Southeast Asia cost vs timeline",
  "Memory-safe systems programming adoption in Linux and Android",
  "B2B cross-border SaaS pricing and global tax compliance tools",
  "Brain-computer interfaces clinical trials: Neuralink, Synchron, Precision",
  "Low-earth orbit satellite internet: Starlink vs Kuiper vs OneWeb",
  "Prompt injection defenses and LLM security guardrails benchmark",
  "EV charging infrastructure utilization and fast-charging standards",
  "Modern data lakehouse formats: Apache Iceberg vs Delta Lake vs Hudi",
  "EdTech shift toward AI personalized tutors and skill-based hiring",
  "Copper demand forecast for electrification, EVs, and AI data centers",
  "Best ergonomic mechanical keyboards and monitors for long coding hours",
  "Air taxis (eVTOL) FAA certification status: Joby vs Archer",
  "Automated pentesting and AI-assisted vulnerability remediation tools",
  "India cold-chain logistics gaps and agri-tech investment opportunities",
  "Real-world asset tokenization institutional pilots and regulations",
  "Rust in Python tooling ecosystem: uv, ruff, pydantic-core, polars",
  "Global semiconductor packaging: CoWoS, chiplets, and HBM4 bottlenecks",
  "Next-gen Wi-Fi 7 routers and real-world throughput benefits",
  "AI observability and evaluation platforms: LangSmith, Arize, Braintrust",
  "Urban heat island mitigation materials and cool-roof policies",
  "Enterprise ERP modernization trends for mid-market manufacturers",
  "Speech-to-speech real-time translation models latency comparison",
  "Battery recycling economics: hydrometallurgy vs direct recycling",
  "Creator economy monetization shifts in India and Southeast Asia",
  "Kubernetes vs Nomad vs ECS for lean platform engineering teams",
  "Biodegradable bioplastics scalability and packaging regulations",
  "Personal finance automation apps and open-banking APIs",
  "Deep-sea mining environmental risks vs critical mineral supply",
  "Graph databases vs relational databases for fraud and knowledge graphs",
  "Telemedicine and AI diagnostics adoption in tier-2 and tier-3 cities",
  "Geothermal enhanced power systems (EGS) commercial pilots",
  "Mobile gaming market revenue trends in India and global markets",
  "Confidential computing and trusted execution environments for AI",
  "Hydrogen fuel-cell heavy trucking vs battery-electric semis",
  "Developer productivity metrics: DORA vs SPACE frameworks in practice",
  "Smart grid demand-response software and virtual power plants",
  "3D Gaussian Splatting vs NeRF for real-time 3D scene reconstruction",
  "Automated invoice processing and AP/AR fintech tools for SMBs",
  "Lab-grown meat cost parity hurdles and regulatory approvals",
  "Micro-SaaS bootstrapped business models and distribution channels",
  "Ocean plastic cleanup technologies and river interceptor effectiveness",
  "Future of search: AI answer engines vs traditional SEO traffic"
];

const STAGE_ORDER = ["plan", "search", "read", "analyze", "report"];

const startButton = $("startResearch");
const topicInput = $("topic");
const depthInput = $("depth");
const thinkingAccordion = $("thinkingAccordion");
const thinkingToggle = $("thinkingToggle");

let eventSource = null;
let timerInterval = null;
let runStartMs = 0;
let currentSession = null;
let currentJobId = null;
let lastProgress = 0;
let userToggledThinking = false;
let autoClosedThinking = false;
let streamingMarkdown = "";
let streamRenderPending = false;
let lastStreamRenderAt = 0;

const historyState = {
  storage: "local",
  items: [],
  hasMore: false,
  loading: false,
  loadingSessionId: null,
  loadToken: 0,
  scrolledToLoad: false,
  searchQuery: "",
  activeId: null,
  cache: new Map()
};

function sanitizeClientId(raw) {
  return String(raw || "")
    .trim()
    .replace(/[^a-zA-Z0-9_-]/g, "")
    .slice(0, 64);
}

function setClientId(raw) {
  const cleaned = sanitizeClientId(raw);
  if (!cleaned) return "";
  try {
    localStorage.setItem(CLIENT_ID_STORAGE_KEY, cleaned);
  } catch {
    // Ignore storage issues
  }
  return cleaned;
}

function getClientId() {
  try {
    let cid = localStorage.getItem(CLIENT_ID_STORAGE_KEY);
    if (!cid) {
      cid = crypto.randomUUID ? crypto.randomUUID() : `cli_${Date.now()}_${Math.random().toString(36).slice(2, 10)}`;
      localStorage.setItem(CLIENT_ID_STORAGE_KEY, cid);
    }
    return cid;
  } catch {
    return "default";
  }
}

function apiHeaders(extra = {}) {
  return {
    "X-Client-Id": getClientId(),
    ...extra
  };
}

const progressMap = {
  planning: 8,
  thinking: 14,
  plan_complete: 22,
  searching: 32,
  search_complete: 45,
  extracting: 55,
  source_update: 68,
  analyzing: 82,
  analysis_complete: 90,
  reporting: 94,
  completed: 100
};

const stepIcons = {
  thinking: "◈",
  planning: "✦",
  plan_complete: "✓",
  searching: "⌕",
  search_complete: "✓",
  extracting: "↗",
  source_update: "▤",
  analyzing: "◉",
  analysis_complete: "✓",
  reporting: "▣",
  completed: "✓",
  cancelled: "■",
  error: "!"
};

function applyTheme(theme) {
  const next = theme === "light" ? "light" : "dark";
  document.documentElement.setAttribute("data-theme", next);
  try {
    localStorage.setItem(THEME_STORAGE_KEY, next);
  } catch {
    // Ignore storage issues
  }
  const label = $("themeToggleLabel");
  if (label) {
    label.textContent = next === "dark" ? "Light" : "Dark";
  }
  const meta = $("themeColorMeta");
  if (meta) {
    meta.setAttribute("content", next === "dark" ? "#0a0c12" : "#f6f7fb");
  }
  if (window.mermaid) {
    initMermaid(next);
    reRenderMermaidDiagrams();
  }
  reRenderChartBlocks();
}

function initMermaid(themeName) {
  if (!window.mermaid) return;
  const isLight = themeName === "light";
  window.mermaid.initialize({
    startOnLoad: false,
    theme: isLight ? "default" : "dark",
    securityLevel: "strict",
    htmlLabels: false,
    flowchart: {
      htmlLabels: false,
      useMaxWidth: true,
      curve: "basis"
    },
    themeVariables: isLight
      ? {
          primaryColor: "#eef2ff",
          primaryTextColor: "#111827",
          primaryBorderColor: "#6366f1",
          lineColor: "#4f46e5",
          secondaryColor: "#f8fafc",
          tertiaryColor: "#f1f5f9",
          edgeLabelBackground: "#ffffff",
          textColor: "#111827"
        }
      : {
          primaryColor: "#1a1f35",
          primaryTextColor: "#f1f5f9",
          primaryBorderColor: "#6366f1",
          lineColor: "#818cf8",
          secondaryColor: "#141828",
          tertiaryColor: "#111524",
          edgeLabelBackground: "#111524",
          textColor: "#e4e7f2"
        }
  });
}

function toggleTheme() {
  const current = document.documentElement.getAttribute("data-theme") || "dark";
  applyTheme(current === "dark" ? "light" : "dark");
}

function setDepth(depthValue) {
  const depth = DEPTH_META[depthValue] ? depthValue : "standard";
  depthInput.value = depth;
  document.querySelectorAll(".depth-pill").forEach(pill => {
    const active = pill.dataset.depth === depth;
    pill.classList.toggle("active", active);
    pill.setAttribute("aria-pressed", active ? "true" : "false");
  });
  const hint = $("depthHint");
  if (hint) {
    hint.textContent = DEPTH_META[depth].hint;
  }
}

function renderRandomSuggestions(count = 4) {
  const grid = $("suggestionGrid");
  if (!grid) return;
  const pool = [...RESEARCH_EXAMPLES];
  for (let i = pool.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [pool[i], pool[j]] = [pool[j], pool[i]];
  }
  const picked = pool.slice(0, count);
  grid.innerHTML = "";
  picked.forEach(text => {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "suggestion";
    btn.dataset.prompt = text;

    const icon = document.createElement("span");
    icon.className = "suggestion-icon";
    icon.setAttribute("aria-hidden", "true");
    icon.innerHTML = '<svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>';

    const label = document.createElement("span");
    label.className = "suggestion-text";
    label.textContent = text;

    btn.append(icon, label);
    grid.append(btn);
  });
}

function showToast(message) {
  const toast = $("toast");
  toast.textContent = message;
  toast.classList.remove("hidden");
  clearTimeout(showToast._timer);
  showToast._timer = setTimeout(() => {
    toast.classList.add("hidden");
  }, 2600);
}

function getDomain(url) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "";
  }
}

function faviconUrl(domain) {
  if (!domain) return "";
  return `https://www.google.com/s2/favicons?domain=${encodeURIComponent(domain)}&sz=32`;
}

function formatDuration(seconds) {
  const num = Number(seconds) || 0;
  if (num < 60) return `${num.toFixed(num >= 10 ? 0 : 1)}s`;
  const mins = Math.floor(num / 60);
  const secs = Math.round(num % 60);
  return `${mins}m ${secs}s`;
}

function formatShortDate(iso) {
  if (!iso) return "";
  try {
    const dt = new Date(iso);
    if (Number.isNaN(dt.getTime())) return "";
    return dt.toLocaleString(undefined, {
      month: "short",
      day: "numeric",
      hour: "2-digit",
      minute: "2-digit"
    });
  } catch {
    return "";
  }
}

function autoResizeTextarea() {
  topicInput.style.height = "auto";
  topicInput.style.height = `${Math.min(topicInput.scrollHeight, 240)}px`;
}

function setThinkingExpanded(expanded) {
  thinkingAccordion.dataset.expanded = expanded ? "true" : "false";
  thinkingToggle.setAttribute("aria-expanded", expanded ? "true" : "false");
  $("thinkingToggleLabel").textContent = expanded ? "Hide thinking" : "Show thinking";
}

function setProgress(value) {
  lastProgress = Math.max(lastProgress, Math.min(value, 100));
  $("progressBar").style.width = `${lastProgress}%`;
}

function updateStageStepper(activeStage, markAllDone = false) {
  const pills = document.querySelectorAll("#stagePills .stage-pill");
  const activeIdx = STAGE_ORDER.indexOf(activeStage);
  pills.forEach(pill => {
    const idx = STAGE_ORDER.indexOf(pill.dataset.stage);
    pill.classList.remove("active", "done");
    if (markAllDone) {
      pill.classList.add("done");
    } else if (activeIdx !== -1) {
      if (idx < activeIdx) pill.classList.add("done");
      else if (idx === activeIdx) pill.classList.add("active");
    }
  });
}

function startElapsedTimer() {
  stopElapsedTimer();
  runStartMs = Date.now();
  $("thinkingMetrics").textContent = "0s";
  timerInterval = setInterval(() => {
    const secs = Math.floor((Date.now() - runStartMs) / 1000);
    $("thinkingMetrics").textContent = formatDuration(secs);
  }, 500);
}

function stopElapsedTimer(finalSeconds) {
  if (timerInterval) {
    clearInterval(timerInterval);
    timerInterval = null;
  }
  if (typeof finalSeconds === "number") {
    $("thinkingMetrics").textContent = formatDuration(finalSeconds);
  }
}

function setThinkingState(state, headline, subline) {
  const spinner = $("thinkingSpinner");
  const doneIcon = $("thinkingDoneIcon");
  const headlineEl = $("thinkingHeadline");
  const livePill = $("liveIndicator");

  if (state === "running") {
    spinner.classList.remove("hidden");
    doneIcon.classList.add("hidden");
    headlineEl.classList.add("shimmer");
    $("thinkingProgressWrap").classList.remove("hidden");
    livePill.classList.add("busy");
    $("liveStatusText").textContent = "Researching";
  } else {
    spinner.classList.add("hidden");
    doneIcon.classList.remove("hidden");
    headlineEl.classList.remove("shimmer");
    $("thinkingProgressWrap").classList.add("hidden");
    livePill.classList.remove("busy");
    $("liveStatusText").textContent = state === "error" ? "Stopped" : "Ready";
  }

  if (headline) headlineEl.textContent = headline;
  if (subline !== undefined) $("thinkingSubline").textContent = subline;
}

function appendThoughtDelta(thoughtChunk) {
  if (!thoughtChunk) return;
  const box = $("modelThoughtBox");
  const stream = $("modelThoughtStream");
  box.classList.remove("hidden");
  stream.textContent += thoughtChunk;
  stream.scrollTop = stream.scrollHeight;
}

function appendThinkingStep(event) {
  if (event.event === "thought_delta") {
    appendThoughtDelta(event.data?.thought || "");
    return;
  }

  const timeline = $("activityTimeline");
  if (timeline.querySelector(".empty-activity")) {
    timeline.innerHTML = "";
  }

  const step = document.createElement("div");
  const isDone = ["plan_complete", "search_complete", "source_update", "analysis_complete", "completed"].includes(event.event);
  const isError = event.event === "error";
  step.className = `think-step${isDone ? " done" : ""}${isError ? " error" : ""}`;

  const rail = document.createElement("div");
  rail.className = "think-rail";
  const node = document.createElement("div");
  node.className = "think-node";
  node.textContent = stepIcons[event.event] || "•";
  const line = document.createElement("div");
  line.className = "think-line";
  rail.append(node, line);

  const content = document.createElement("div");
  content.className = "think-content";

  const row = document.createElement("div");
  row.className = "think-row";
  const title = document.createElement("span");
  title.className = "think-title";
  title.textContent = event.message || "Agent step";

  const time = document.createElement("span");
  time.className = "think-time";
  if (typeof event.elapsed_seconds === "number") {
    time.textContent = `+${formatDuration(event.elapsed_seconds)}`;
  } else {
    time.textContent = new Date(event.timestamp || Date.now()).toLocaleTimeString();
  }
  row.append(title, time);
  content.append(row);

  const data = event.data || {};

  if (data.query) {
    const qPill = document.createElement("div");
    qPill.className = "think-query-pill";
    qPill.textContent = `Query: ${data.query}`;
    content.append(qPill);
  }

  if (Array.isArray(data.results) && data.results.length > 0) {
    const list = document.createElement("div");
    list.className = "think-found-list";
    data.results.forEach(item => {
      const chip = document.createElement("a");
      chip.className = "think-source-chip";
      chip.href = item.url;
      chip.target = "_blank";
      chip.rel = "noopener noreferrer";
      chip.title = item.title || item.url;

      const domain = item.domain || getDomain(item.url);
      if (domain) {
        const img = document.createElement("img");
        img.src = faviconUrl(domain);
        img.alt = "";
        img.loading = "lazy";
        img.onerror = () => img.remove();
        chip.append(img);
      }
      const label = document.createElement("span");
      label.textContent = domain || item.title || "Source";
      chip.append(label);
      list.append(chip);
    });
    content.append(list);
  } else if (Array.isArray(data.domains) && data.domains.length > 0) {
    const detail = document.createElement("div");
    detail.className = "think-detail";
    detail.textContent = `Reading: ${data.domains.filter(Boolean).join(", ")}`;
    content.append(detail);
  } else if (typeof data.source_count === "number" && event.event === "source_update") {
    const detail = document.createElement("div");
    detail.className = "think-detail";
    detail.textContent = `Verified ${data.source_count} usable source${data.source_count === 1 ? "" : "s"} so far.`;
    content.append(detail);
  }

  if (Array.isArray(data.summary_points) && data.summary_points.length > 0) {
    const ul = document.createElement("ul");
    ul.className = "think-highlights";
    data.summary_points.forEach(point => {
      const li = document.createElement("li");
      li.textContent = point;
      ul.append(li);
    });
    content.append(ul);
  }

  step.append(rail, content);
  timeline.append(step);
}

function displayPlan(data) {
  $("planCard").classList.remove("hidden");
  if (data.objective) {
    $("planObjective").textContent = data.objective;
    $("planObjective").classList.remove("hidden");
  } else {
    $("planObjective").classList.add("hidden");
  }
  const qList = $("researchQuestions");
  qList.innerHTML = "";
  (data.questions || []).forEach(question => {
    const li = document.createElement("li");
    li.textContent = question;
    qList.append(li);
  });
}

function normalizeSourceId(rawId) {
  return String(rawId || "").trim().replace(/^S/i, "");
}

function highlightSource(sourceId) {
  const normalized = normalizeSourceId(sourceId);
  const target = document.querySelector(`.source-item[data-source-id="${CSS.escape(normalized)}"]`);
  if (!target) return;
  document.querySelectorAll(".source-item.highlight").forEach(el => el.classList.remove("highlight"));
  target.classList.add("highlight");
  target.scrollIntoView({ behavior: "smooth", block: "nearest" });
  setTimeout(() => target.classList.remove("highlight"), 2200);
}

let pendingDeleteAction = null;

function openConfirmDeleteModal({ title, message, confirmLabel = "Delete", onConfirm }) {
  const modal = $("confirmDeleteModal");
  if (!modal) return;
  pendingDeleteAction = onConfirm || null;
  $("confirmDeleteTitle").textContent = title || "Delete Research";
  $("confirmDeleteDesc").textContent = message || "Are you sure you want to delete this item? This action cannot be undone.";
  const btn = $("confirmDeleteBtn");
  btn.textContent = confirmLabel;
  btn.disabled = false;
  modal.classList.remove("hidden");
  $("cancelDeleteBtn")?.focus();
}

function closeConfirmDeleteModal() {
  pendingDeleteAction = null;
  $("confirmDeleteModal")?.classList.add("hidden");
}

function sanitizeMermaidSvg(svg) {
  return DOMPurify.sanitize(svg, {
    USE_PROFILES: { svg: true, svgFilters: true, html: true },
    ADD_TAGS: ["foreignObject"],
    ADD_ATTR: ["requiredExtensions", "xmlns", "dominant-baseline", "text-anchor"]
  });
}

async function reRenderMermaidDiagrams() {
  if (!window.mermaid) return;
  const diagrams = document.querySelectorAll(".mermaid-diagram[data-mermaid-source]");
  if (!diagrams.length) return;
  let seq = 0;
  for (const wrap of diagrams) {
    const diagramText = wrap.dataset.mermaidSource;
    if (!diagramText) continue;
    try {
      const id = `mermaid-re-${Date.now()}-${++seq}`;
      const { svg } = await window.mermaid.render(id, diagramText);
      wrap.innerHTML = sanitizeMermaidSvg(svg);
    } catch {
      // Keep existing rendered diagram
    }
  }
}

async function renderMermaidBlocks(container) {
  if (!window.mermaid) return;
  const blocks = container.querySelectorAll("pre > code.language-mermaid");
  if (!blocks.length) return;

  initMermaid(document.documentElement.getAttribute("data-theme") || "dark");

  let seq = 0;
  for (const codeEl of blocks) {
    const pre = codeEl.parentElement;
    const diagramText = (codeEl.textContent || "").trim();
    if (!diagramText || !pre) continue;
    try {
      const id = `mermaid-diag-${Date.now()}-${++seq}`;
      const { svg } = await window.mermaid.render(id, diagramText);
      const wrap = document.createElement("div");
      wrap.className = "mermaid-diagram";
      wrap.dataset.mermaidSource = diagramText;
      wrap.innerHTML = sanitizeMermaidSvg(svg);
      pre.replaceWith(wrap);
    } catch {
      // Keep original code block if Mermaid syntax fails
    }
  }
}

const CHART_PALETTE = [
  "#6366f1",
  "#10b981",
  "#f59e0b",
  "#ec4899",
  "#06b6d4",
  "#8b5cf6",
  "#f97316",
  "#3b82f6"
];

const ALLOWED_CHART_TYPES = new Set(["bar", "line", "pie", "doughnut", "radar"]);

function buildChartJsConfig(spec, isLight) {
  const type = String(spec.type || "bar").toLowerCase().trim();
  const labels = spec.labels.map(l => String(l ?? "").slice(0, 60));
  const isCircular = type === "pie" || type === "doughnut";
  const textColor = isLight ? "#374151" : "#cbd5e1";
  const gridColor = isLight ? "rgba(15, 23, 42, 0.08)" : "rgba(148, 163, 184, 0.14)";

  const datasets = spec.datasets.map((ds, idx) => {
    const baseColor = CHART_PALETTE[idx % CHART_PALETTE.length];
    const data = Array.isArray(ds.data)
      ? ds.data.map(v => {
          const n = Number(v);
          return Number.isFinite(n) ? n : 0;
        })
      : [];
    const bgColors = isCircular
      ? data.map((_, i) => CHART_PALETTE[i % CHART_PALETTE.length])
      : type === "line"
        ? `${baseColor}2b`
        : `${baseColor}cc`;
    const borderColors = isCircular
      ? isLight ? "#ffffff" : "#111524"
      : baseColor;
    return {
      label: String(ds.label || `Series ${idx + 1}`).slice(0, 60),
      data,
      backgroundColor: bgColors,
      borderColor: borderColors,
      borderWidth: isCircular ? 2 : 2,
      borderRadius: type === "bar" ? 6 : 0,
      tension: type === "line" ? 0.32 : 0,
      fill: type === "line"
    };
  });

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: { color: textColor, boxWidth: 12, font: { size: 12 } }
      },
      tooltip: {
        backgroundColor: isLight ? "#111827" : "#0b0e17",
        titleColor: "#f8fafc",
        bodyColor: "#e2e8f0",
        borderColor: "rgba(99, 102, 241, 0.35)",
        borderWidth: 1
      }
    }
  };

  if (type === "radar") {
    options.scales = {
      r: {
        angleLines: { color: gridColor },
        grid: { color: gridColor },
        pointLabels: { color: textColor, font: { size: 11 } },
        ticks: { color: textColor, backdropColor: "transparent" }
      }
    };
  } else if (!isCircular) {
    options.scales = {
      x: {
        ticks: { color: textColor, font: { size: 11 } },
        grid: { color: gridColor }
      },
      y: {
        beginAtZero: true,
        ticks: { color: textColor, font: { size: 11 } },
        grid: { color: gridColor }
      }
    };
  }

  return { type, data: { labels, datasets }, options };
}

function mountChartInstance(wrap, spec) {
  if (!window.Chart) return;
  const canvas = wrap.querySelector("canvas");
  if (!canvas) return;
  if (wrap._chartInstance) {
    wrap._chartInstance.destroy();
    wrap._chartInstance = null;
  }
  const isLight = (document.documentElement.getAttribute("data-theme") || "dark") === "light";
  wrap._chartInstance = new window.Chart(canvas.getContext("2d"), buildChartJsConfig(spec, isLight));
}

function reRenderChartBlocks() {
  if (!window.Chart) return;
  document.querySelectorAll(".chart-card").forEach(wrap => {
    if (wrap._chartSpec) {
      mountChartInstance(wrap, wrap._chartSpec);
    }
  });
}

function renderChartBlocks(container) {
  if (!window.Chart) return;
  const blocks = container.querySelectorAll("pre > code.language-chart, pre > code.language-chartjs");
  if (!blocks.length) return;

  blocks.forEach(codeEl => {
    const pre = codeEl.parentElement;
    const raw = (codeEl.textContent || "").trim();
    if (!raw || !pre) return;
    try {
      const spec = JSON.parse(raw);
      const type = String(spec?.type || "bar").toLowerCase().trim();
      if (
        !spec ||
        !ALLOWED_CHART_TYPES.has(type) ||
        !Array.isArray(spec.labels) ||
        !spec.labels.length ||
        !Array.isArray(spec.datasets) ||
        !spec.datasets.length
      ) {
        return;
      }

      const wrap = document.createElement("div");
      wrap.className = "chart-card";
      wrap._chartSpec = spec;

      if (spec.title) {
        const titleEl = document.createElement("div");
        titleEl.className = "chart-card-title";
        titleEl.textContent = String(spec.title).slice(0, 120);
        wrap.append(titleEl);
      }

      const canvasWrap = document.createElement("div");
      canvasWrap.className = "chart-canvas-wrap";
      const canvas = document.createElement("canvas");
      canvasWrap.append(canvas);
      wrap.append(canvasWrap);

      pre.replaceWith(wrap);
      mountChartInstance(wrap, spec);
    } catch {
      // Keep original block if JSON is invalid
    }
  });
}

function enhanceReportDom(container) {
  container.querySelectorAll("table").forEach(table => {
    if (table.parentElement?.classList.contains("table-wrap")) return;
    const wrap = document.createElement("div");
    wrap.className = "table-wrap";
    table.parentNode.insertBefore(wrap, table);
    wrap.appendChild(table);
  });

  const walker = document.createTreeWalker(container, NodeFilter.SHOW_TEXT);
  const textNodes = [];
  let node;
  while ((node = walker.nextNode())) {
    if (!node.parentElement) continue;
    if (["CODE", "PRE", "A", "BUTTON"].includes(node.parentElement.tagName)) continue;
    if (/\[(?:S?\d+(?:\s*,\s*S?\d+)*)\]/.test(node.nodeValue)) {
      textNodes.push(node);
    }
  }

  textNodes.forEach(textNode => {
    const text = textNode.nodeValue;
    const regex = /\[((?:S?\d+)(?:\s*,\s*S?\d+)*)\]/g;
    let lastIndex = 0;
    let match;
    const frag = document.createDocumentFragment();

    while ((match = regex.exec(text)) !== null) {
      if (match.index > lastIndex) {
        frag.append(document.createTextNode(text.slice(lastIndex, match.index)));
      }
      const ids = match[1].split(",").map(normalizeSourceId).filter(Boolean);
      const sup = document.createElement("sup");
      sup.className = "cite-sup";
      ids.forEach((sid, idx) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "cite-pill";
        btn.textContent = sid;
        btn.title = `View source ${sid}`;
        btn.addEventListener("click", () => highlightSource(sid));
        sup.append(btn);
        if (idx < ids.length - 1) sup.append(document.createTextNode(" "));
      });
      frag.append(sup);
      lastIndex = regex.lastIndex;
    }

    if (lastIndex < text.length) {
      frag.append(document.createTextNode(text.slice(lastIndex)));
    }
    textNode.parentNode.replaceChild(frag, textNode);
  });

  renderMermaidBlocks(container);
  renderChartBlocks(container);
}

function displaySources(sources) {
  const sourceList = $("sourceList");
  sourceList.innerHTML = "";
  $("sourcesCountBadge").textContent = sources.length;

  if (!sources.length) {
    return;
  }

  sources.forEach((source, index) => {
    const sid = normalizeSourceId(source.id) || String(index + 1);
    const domain = source.domain || getDomain(source.url);

    const item = document.createElement("div");
    item.className = "source-item";
    item.dataset.sourceId = sid;

    const top = document.createElement("div");
    top.className = "source-item-top";
    const idTag = document.createElement("span");
    idTag.className = "source-id-tag";
    idTag.textContent = sid;
    top.append(idTag);

    if (domain) {
      const img = document.createElement("img");
      img.className = "source-favicon";
      img.src = faviconUrl(domain);
      img.alt = "";
      img.loading = "lazy";
      img.onerror = () => img.remove();
      const domSpan = document.createElement("span");
      domSpan.className = "source-domain";
      domSpan.textContent = domain;
      top.append(img, domSpan);
    }

    const link = document.createElement("a");
    link.href = source.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    link.textContent = source.title;

    const queryEl = document.createElement("div");
    queryEl.className = "source-query";
    queryEl.textContent = source.query ? `From: ${source.query}` : "Web source";

    item.append(top, link, queryEl);
    sourceList.append(item);
  });
}

function displayReport(markdown, isStreaming = false) {
  const html = marked.parse(markdown || "", { gfm: true, breaks: false });
  const container = $("reportContent");
  container.querySelectorAll(".chart-card").forEach(card => {
    if (card._chartInstance) {
      card._chartInstance.destroy();
      card._chartInstance = null;
    }
  });
  container.innerHTML = DOMPurify.sanitize(html);
  container.classList.toggle("streaming", isStreaming);
  if (!isStreaming) {
    enhanceReportDom(container);
    const shareBtn = $("shareReportBtn");
    if (shareBtn) {
      const canShare = Boolean(currentSession?.reportId || currentSession?.id);
      shareBtn.classList.toggle("hidden", !canShare);
    }
  }
  $("results").classList.remove("hidden");
}

function scheduleStreamReportRender() {
  if (streamRenderPending) return;
  const now = performance.now();
  const wait = Math.max(0, 80 - (now - lastStreamRenderAt));
  streamRenderPending = true;
  setTimeout(() => {
    streamRenderPending = false;
    lastStreamRenderAt = performance.now();
    displayReport(streamingMarkdown, true);
  }, wait);
}

function finishUI() {
  startButton.disabled = false;
  startButton.innerHTML = `<span>Research</span><svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><path d="M5 12h14"/><path d="m12 5 7 7-7 7"/></svg>`;
  const stopBtn = $("stopResearchBtn");
  if (stopBtn) {
    stopBtn.classList.add("hidden");
    stopBtn.disabled = false;
  }
}

function loadLocalHistory() {
  try {
    const raw = localStorage.getItem(HISTORY_STORAGE_KEY);
    return raw ? JSON.parse(raw) : [];
  } catch {
    return [];
  }
}

function saveLocalHistory(session) {
  try {
    const items = loadLocalHistory().filter(item => item.id !== session.id);
    items.unshift(session);
    localStorage.setItem(
      HISTORY_STORAGE_KEY,
      JSON.stringify(items.slice(0, MAX_HISTORY_ITEMS))
    );
  } catch {
    // Ignore storage quota errors
  }
}

function getActiveSessionSnapshot() {
  try {
    const raw = sessionStorage.getItem(ACTIVE_SESSION_STORAGE_KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    return parsed && parsed.id ? parsed : null;
  } catch {
    return null;
  }
}

function setActiveSessionSnapshot(sessionOrNull) {
  try {
    if (!sessionOrNull || !sessionOrNull.id) {
      sessionStorage.removeItem(ACTIVE_SESSION_STORAGE_KEY);
      return;
    }
    sessionStorage.setItem(
      ACTIVE_SESSION_STORAGE_KEY,
      JSON.stringify({
        id: sessionOrNull.id,
        topic: sessionOrNull.topic || "Saved Research",
        depth: sessionOrNull.depth || "standard",
        durationSeconds: sessionOrNull.durationSeconds || 0
      })
    );
  } catch {
    // Ignore storage issues
  }
}

function renderHistoryLoadingSkeleton() {
  const list = $("historyList");
  const clearBtn = $("clearHistoryBtn");
  const loadBtn = $("loadMoreHistoryBtn");
  if (!list) return;
  if (clearBtn) clearBtn.classList.add("hidden");
  if (loadBtn) loadBtn.classList.add("hidden");

  const widths = [
    ["88%", "58%"],
    ["74%", "50%"],
    ["92%", "64%"],
    ["68%", "46%"],
    ["84%", "55%"],
    ["78%", "52%"]
  ];

  list.innerHTML = "";
  const wrap = document.createElement("div");
  wrap.className = "history-skeleton-list";
  wrap.setAttribute("aria-busy", "true");
  wrap.setAttribute("aria-label", "Loading research history");

  widths.forEach(([wTitle, wSub]) => {
    const card = document.createElement("div");
    card.className = "history-skeleton-item";

    const line1 = document.createElement("div");
    line1.className = "skeleton-line";
    line1.style.width = wTitle;

    const line2 = document.createElement("div");
    line2.className = "skeleton-line sub";
    line2.style.width = wSub;

    card.append(line1, line2);
    wrap.append(card);
  });

  list.append(wrap);
}

function updateLoadMoreVisibility() {
  const btn = $("loadMoreHistoryBtn");
  const list = $("historyList");
  if (!btn || !list) return;
  if (!historyState.hasMore) {
    btn.classList.add("hidden");
    return;
  }
  const canScroll = list.scrollHeight > list.clientHeight + 8;
  const nearBottom = list.scrollTop + list.clientHeight >= list.scrollHeight - 48;
  const shouldShow = !canScroll || historyState.scrolledToLoad || nearBottom;
  btn.classList.toggle("hidden", !shouldShow);
}

async function deleteSingleHistoryItem(itemId) {
  historyState.items = historyState.items.filter(item => item.id !== itemId);
  historyState.cache.delete(itemId);
  if (currentSession?.id === itemId || getActiveSessionSnapshot()?.id === itemId) {
    setActiveSessionSnapshot(null);
  }
  const local = loadLocalHistory().filter(item => item.id !== itemId);
  try {
    localStorage.setItem(HISTORY_STORAGE_KEY, JSON.stringify(local));
  } catch {
    // Ignore storage issues
  }
  renderHistorySidebar(historyState.activeId === itemId ? null : historyState.activeId);

  if (historyState.storage === "neon") {
    try {
      await fetch(`/api/history/${encodeURIComponent(itemId)}`, {
        method: "DELETE",
        headers: apiHeaders()
      });
    } catch {
      // Ignore transient network errors
    }
  }
  showToast("Session deleted");
}

function renderHistorySidebar(activeId = historyState.activeId) {
  historyState.activeId = activeId;
  if (historyState.loading && !historyState.items.length) {
    renderHistoryLoadingSkeleton();
    return;
  }
  const list = $("historyList");
  const clearBtn = $("clearHistoryBtn");
  const items = historyState.items;

  list.innerHTML = "";
  if (!items.length) {
    clearBtn.classList.add("hidden");
    const empty = document.createElement("div");
    empty.className = "history-empty";
    empty.textContent = historyState.searchQuery
      ? "No matching research sessions found."
      : "Your completed research sessions will appear here.";
    list.append(empty);
    updateLoadMoreVisibility();
    return;
  }

  clearBtn.classList.remove("hidden");
  items.forEach(item => {
    const wrap = document.createElement("div");
    wrap.className = `history-item-wrap${item.id === activeId ? " active" : ""}`;

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "history-item";

    const titleRow = document.createElement("div");
    titleRow.className = "history-item-row";

    const title = document.createElement("div");
    title.className = "history-item-title";
    title.textContent = item.topic;
    titleRow.append(title);

    if (item.id === historyState.loadingSessionId) {
      const spin = document.createElement("span");
      spin.className = "history-item-spinner";
      spin.setAttribute("aria-hidden", "true");
      titleRow.append(spin);
    }

    const meta = document.createElement("div");
    meta.className = "history-item-meta";
    const datePart = formatShortDate(item.createdAt);
    meta.textContent = `${item.depth} · ${item.sourceCount || 0} sources · ${formatDuration(item.durationSeconds || 0)}${datePart ? ` · ${datePart}` : ""}`;

    btn.append(titleRow, meta);
    btn.addEventListener("click", () => {
      openHistorySession(item);
      closeMobileSidebar();
    });

    const delBtn = document.createElement("button");
    delBtn.type = "button";
    delBtn.className = "history-delete-btn";
    delBtn.title = "Delete session";
    delBtn.setAttribute("aria-label", `Delete ${item.topic}`);
    delBtn.textContent = "×";
    delBtn.addEventListener("click", e => {
      e.stopPropagation();
      openConfirmDeleteModal({
        title: "Delete Research",
        message: `Delete "${item.topic}" from your research history? This action cannot be undone.`,
        confirmLabel: "Delete",
        onConfirm: () => deleteSingleHistoryItem(item.id),
      });
    });

    wrap.append(btn, delBtn);
    list.append(wrap);
  });

  updateLoadMoreVisibility();
}

async function fetchHistoryPage(reset = false) {
  if (historyState.loading) return;
  historyState.loading = true;
  if (reset) {
    historyState.items = [];
    renderHistoryLoadingSkeleton();
  }
  const loadBtn = $("loadMoreHistoryBtn");
  if (loadBtn) {
    loadBtn.disabled = true;
    loadBtn.textContent = "Loading...";
  }

  const limit = reset ? INITIAL_HISTORY_LIMIT : LOAD_MORE_STEP;
  const offset = reset ? 0 : historyState.items.length;
  const qParam = historyState.searchQuery
    ? `&q=${encodeURIComponent(historyState.searchQuery)}`
    : "";

  try {
    const res = await fetch(`/api/history?limit=${limit}&offset=${offset}${qParam}`, {
      headers: apiHeaders()
    });
    if (!res.ok) throw new Error("History fetch failed");
    const data = await res.json();

    if (data.storage === "neon") {
      historyState.storage = "neon";
      if (reset) {
        historyState.items = data.items || [];
        historyState.scrolledToLoad = false;
      } else {
        const seen = new Set(historyState.items.map(i => i.id));
        (data.items || []).forEach(item => {
          if (!seen.has(item.id)) historyState.items.push(item);
        });
      }
      historyState.hasMore = Boolean(data.has_more);
      historyState.loading = false;
      renderHistorySidebar(historyState.activeId);
      return;
    }
  } catch {
    // Fall back gracefully to local browser history
  } finally {
    historyState.loading = false;
    if (loadBtn) {
      loadBtn.disabled = false;
      loadBtn.textContent = `Load ${LOAD_MORE_STEP} more`;
    }
  }

  // Local fallback pagination (20 initially, 10 per Load More, up to 100 max)
  historyState.storage = "local";
  const qLower = historyState.searchQuery.toLowerCase();
  const allLocal = loadLocalHistory()
    .slice(0, MAX_HISTORY_ITEMS)
    .filter(item => !qLower || (item.topic || "").toLowerCase().includes(qLower));
  const nextCount = reset ? INITIAL_HISTORY_LIMIT : historyState.items.length + LOAD_MORE_STEP;
  historyState.items = allLocal.slice(0, nextCount);
  historyState.hasMore = allLocal.length > historyState.items.length;
  allLocal.forEach(item => historyState.cache.set(item.id, item));
  if (reset) historyState.scrolledToLoad = false;
  renderHistorySidebar(historyState.activeId);
}

function showSessionLoadingState(summaryItem) {
  if (eventSource) {
    eventSource.close();
    eventSource = null;
  }
  stopElapsedTimer();
  currentSession = null;

  $("thinkingAccordion").classList.remove("hidden");
  $("hero").classList.add("hidden");
  $("workspace").classList.remove("hidden");
  $("results").classList.add("hidden");
  $("errorBox").classList.add("hidden");
  $("planCard").classList.add("hidden");
  $("modelThoughtBox").classList.add("hidden");
  $("stopResearchBtn").classList.add("hidden");
  $("sessionSkeleton").classList.remove("hidden");

  $("researchTitle").textContent = summaryItem.topic || "Saved Research";
  $("topbarTitle").textContent = summaryItem.topic || "Saved Research";
  $("topbarDepth").textContent = summaryItem.depth || "standard";
  $("topbarDepth").classList.remove("hidden");
  $("userDepthTag").textContent = summaryItem.depth || "standard";

  const statusEl = $("sessionStatus");
  statusEl.textContent = "LOADING";
  statusEl.className = "session-status";

  $("thinkingMetrics").textContent = formatDuration(summaryItem.durationSeconds || 0);
  setThinkingExpanded(false);
  setThinkingState(
    "running",
    "Loading saved research...",
    "Fetching report, thinking trace & sources"
  );
  setProgress(100);
}

async function openHistorySession(summaryItem, options = {}) {
  const { fromRefreshRestore = false } = options;
  if (historyState.cache.has(summaryItem.id)) {
    historyState.loadingSessionId = null;
    $("sessionSkeleton").classList.add("hidden");
    restoreSession(historyState.cache.get(summaryItem.id));
    return;
  }
  if (summaryItem.report) {
    historyState.loadingSessionId = null;
    $("sessionSkeleton").classList.add("hidden");
    historyState.cache.set(summaryItem.id, summaryItem);
    restoreSession(summaryItem);
    return;
  }

  setActiveSessionSnapshot(summaryItem);
  const token = ++historyState.loadToken;
  historyState.loadingSessionId = summaryItem.id;
  renderHistorySidebar(summaryItem.id);
  showSessionLoadingState(summaryItem);

  try {
    const res = await fetch(`/api/history/${encodeURIComponent(summaryItem.id)}`, {
      headers: apiHeaders()
    });
    if (!res.ok) {
      const err = new Error(res.status === 404 ? "Saved session not found" : "Could not load research session");
      err.status = res.status;
      throw err;
    }
    const full = await res.json();
    if (token !== historyState.loadToken) return;
    historyState.loadingSessionId = null;
    historyState.cache.set(full.id, full);
    $("sessionSkeleton").classList.add("hidden");
    restoreSession(full);
  } catch (err) {
    if (token !== historyState.loadToken) return;
    historyState.loadingSessionId = null;
    $("sessionSkeleton").classList.add("hidden");
    if (fromRefreshRestore && err?.status === 404) {
      setActiveSessionSnapshot(null);
      resetToHome();
      return;
    }
    renderHistorySidebar(summaryItem.id);
    const statusEl = $("sessionStatus");
    statusEl.textContent = "LOAD FAILED";
    statusEl.className = "session-status failed";
    setThinkingState("error", "Could not load saved research", err.message || "Request failed");
    $("errorBox").textContent = err.message || "Unable to load saved session.";
    $("errorBox").classList.remove("hidden");
  }
}

function saveSessionToHistory(session) {
  historyState.cache.set(session.id, session);
  const summary = {
    id: session.id,
    topic: session.topic,
    depth: session.depth,
    durationSeconds: session.durationSeconds || 0,
    sourceCount: session.sourceCount || 0,
    queryCount: session.queryCount || 0,
    createdAt: session.createdAt || new Date().toISOString()
  };
  historyState.items = [
    summary,
    ...historyState.items.filter(item => item.id !== session.id)
  ].slice(0, MAX_HISTORY_ITEMS);

  if (!session.persisted) {
    saveLocalHistory(session);
  }
  setActiveSessionSnapshot(session);
  renderHistorySidebar(session.id);
}

function restoreSession(session) {
  if (eventSource) {
    eventSource.close();
    eventSource = null;
  }
  stopElapsedTimer(session.durationSeconds || 0);

  currentSession = session;
  setActiveSessionSnapshot(session);
  $("sessionSkeleton").classList.add("hidden");
  $("thinkingAccordion").classList.remove("hidden");
  $("hero").classList.add("hidden");
  $("workspace").classList.remove("hidden");
  $("errorBox").classList.add("hidden");

  $("researchTitle").textContent = session.topic;
  $("topbarTitle").textContent = session.topic;
  $("topbarDepth").textContent = session.depth;
  $("topbarDepth").classList.remove("hidden");
  $("userDepthTag").textContent = session.depth;

  const statusEl = $("sessionStatus");
  statusEl.textContent = "COMPLETED";
  statusEl.className = "session-status done";

  $("activityTimeline").innerHTML = "";
  $("modelThoughtStream").textContent = "";
  $("modelThoughtBox").classList.add("hidden");
  $("planCard").classList.add("hidden");
  if (session.plan) displayPlan(session.plan);
  (session.events || []).forEach(ev => appendThinkingStep(ev));
  updateStageStepper("report", true);

  setThinkingState(
    "done",
    `Thought for ${formatDuration(session.durationSeconds || 0)} · ${session.queryCount || 0} searches · ${session.sourceCount || 0} sources`,
    "Click to expand reasoning trace, queries & sources"
  );
  setThinkingExpanded(false);

  $("toolbarStats").textContent = `${session.sourceCount || 0} sources · ${formatDuration(session.durationSeconds || 0)}`;
  displaySources(session.sources || []);
  displayReport(session.report || "");
  renderHistorySidebar(session.id);
  finishUI();
}

function handleEvent(event) {
  const type = event.event;
  if (progressMap[type] !== undefined) {
    setProgress(progressMap[type]);
  }

  if (type === "report_delta") {
    const chunk = event.data?.delta || "";
    if (chunk) {
      streamingMarkdown += chunk;
      $("sessionStatus").textContent = "WRITING REPORT";
      setThinkingState("running", "Writing final research report...", "Streaming report");
      scheduleStreamReportRender();
    }
    return;
  }

  if (currentSession) {
    currentSession.events.push(event);
  }
  appendThinkingStep(event);

  const phase = event.data?.phase;
  if (phase && STAGE_ORDER.includes(phase)) {
    updateStageStepper(phase, false);
  }

  if (type === "thought_delta") {
    setThinkingState(
      "running",
      `Thinking · ${event.message || "Reasoning"}`,
      "Streaming model reasoning..."
    );
    return;
  }

  if (type !== "completed" && type !== "error" && type !== "cancelled") {
    const sub = event.data?.query
      ? `Query: ${event.data.query}`
      : event.data?.domains?.length
        ? `Reading ${event.data.domains.slice(0, 3).join(", ")}`
        : event.message;
    setThinkingState("running", `Thinking · ${event.message}`, sub);
  }

  switch (type) {
    case "plan_complete":
      if (currentSession) currentSession.plan = event.data;
      displayPlan(event.data);
      $("sessionStatus").textContent = "PLAN READY";
      break;
    case "searching":
      $("sessionStatus").textContent = "SEARCHING WEB";
      break;
    case "extracting":
      $("sessionStatus").textContent = "READING SOURCES";
      break;
    case "analyzing":
      $("sessionStatus").textContent = "SYNTHESIZING";
      break;
    case "analysis_complete":
      if (!autoClosedThinking) {
        setThinkingExpanded(false);
        autoClosedThinking = true;
      }
      break;
    case "reporting":
      $("sessionStatus").textContent = "WRITING REPORT";
      if (!autoClosedThinking) {
        setThinkingExpanded(false);
        autoClosedThinking = true;
      }
      break;
    case "completed": {
      const data = event.data || {};
      const duration = typeof data.duration_seconds === "number"
        ? data.duration_seconds
        : (Date.now() - runStartMs) / 1000;
      stopElapsedTimer(duration);
      updateStageStepper("report", true);

      const statusEl = $("sessionStatus");
      statusEl.textContent = "COMPLETED";
      statusEl.className = "session-status done";

      const srcCount = data.source_count || 0;
      const qCount = data.completed_queries || 0;

      setThinkingState(
        "done",
        `Thought for ${formatDuration(duration)} · ${qCount} search${qCount === 1 ? "" : "es"} · ${srcCount} source${srcCount === 1 ? "" : "s"}`,
        "Click to expand or collapse reasoning & search log"
      );
      if (!autoClosedThinking || !userToggledThinking) {
        setThinkingExpanded(false);
        autoClosedThinking = true;
      }

      $("toolbarStats").textContent = `${srcCount} sources · ${formatDuration(duration)}`;
      displaySources(data.sources || []);
      displayReport(data.report || streamingMarkdown || "", false);

      if (currentSession) {
        if (data.report_id) currentSession.id = data.report_id;
        currentSession.report = data.report || "";
        currentSession.reportId = data.report_id || null;
        currentSession.persisted = Boolean(data.persisted);
        currentSession.sources = data.sources || [];
        currentSession.sourceCount = srcCount;
        currentSession.queryCount = qCount;
        currentSession.durationSeconds = duration;
        currentSession.createdAt = currentSession.createdAt || new Date().toISOString();
        saveSessionToHistory(currentSession);
      }
      currentJobId = null;
      finishUI();
      break;
    }
    case "cancelled": {
      const duration = (Date.now() - runStartMs) / 1000;
      stopElapsedTimer(duration);
      const statusEl = $("sessionStatus");
      statusEl.textContent = "STOPPED";
      statusEl.className = "session-status failed";
      $("reportContent").classList.remove("streaming");
      setThinkingState(
        "error",
        `Stopped after ${formatDuration(duration)}`,
        "Research was cancelled before completion"
      );
      currentJobId = null;
      finishUI();
      showToast("Research stopped");
      break;
    }
    case "error": {
      const duration = (Date.now() - runStartMs) / 1000;
      stopElapsedTimer(duration);
      const statusEl = $("sessionStatus");
      statusEl.textContent = "FAILED";
      statusEl.className = "session-status failed";
      $("reportContent").classList.remove("streaming");
      setThinkingState(
        "error",
        `Stopped after ${formatDuration(duration)}`,
        "See step details below"
      );
      setThinkingExpanded(true);
      $("errorBox").textContent = event.data?.error || event.message;
      $("errorBox").classList.remove("hidden");
      currentJobId = null;
      finishUI();
      break;
    }
  }
}

function getSearchFilters() {
  const timeRange = $("timeRange")?.value || "any";
  const parseList = val =>
    (val || "")
      .split(",")
      .map(s => s.trim())
      .filter(Boolean);
  return {
    time_range: timeRange === "any" ? null : timeRange,
    include_domains: parseList($("includeDomains")?.value),
    exclude_domains: parseList($("excludeDomains")?.value)
  };
}

function updateFilterIndicator() {
  const f = getSearchFilters();
  const hasFilters = Boolean(f.time_range || f.include_domains.length || f.exclude_domains.length);
  $("filterCountDot")?.classList.toggle("hidden", !hasFilters);
}

async function stopActiveResearch() {
  if (!currentJobId) return;
  const stopBtn = $("stopResearchBtn");
  if (stopBtn) stopBtn.disabled = true;
  try {
    await fetch(`/api/research/${currentJobId}/cancel`, { method: "POST" });
  } catch {
    showToast("Could not reach server to cancel");
  }
}

async function startResearch(overrideTopic = null) {
  const topic = (overrideTopic !== null ? overrideTopic : topicInput.value).trim();
  const depth = depthInput.value || "standard";

  if (topic.length < 5) {
    showToast("Please enter a research topic of at least 5 characters.");
    topicInput.focus();
    return;
  }

  if (eventSource) {
    eventSource.close();
    eventSource = null;
  }

  userToggledThinking = false;
  autoClosedThinking = false;
  historyState.loadingSessionId = null;
  historyState.loadToken++;
  streamingMarkdown = "";
  currentJobId = null;
  setActiveSessionSnapshot(null);
  currentSession = {
    id: crypto.randomUUID ? crypto.randomUUID() : String(Date.now()),
    topic,
    depth,
    plan: null,
    events: [],
    sources: [],
    report: "",
    reportId: null,
    sourceCount: 0,
    queryCount: 0,
    durationSeconds: 0
  };

  startButton.disabled = true;
  startButton.textContent = "Starting...";

  $("thinkingAccordion").classList.remove("hidden");
  $("hero").classList.add("hidden");
  $("workspace").classList.remove("hidden");
  $("results").classList.add("hidden");
  $("sessionSkeleton").classList.add("hidden");
  $("planCard").classList.add("hidden");
  $("modelThoughtBox").classList.add("hidden");
  $("modelThoughtStream").textContent = "";
  $("reportContent").innerHTML = "";
  $("reportContent").classList.remove("streaming");
  $("errorBox").classList.add("hidden");
  $("stopResearchBtn").classList.remove("hidden");
  $("stopResearchBtn").disabled = false;

  $("activityTimeline").innerHTML = '<div class="empty-activity">Starting live reasoning trace...</div>';
  $("sourceList").innerHTML = "";
  $("researchQuestions").innerHTML = "";

  $("researchTitle").textContent = topic;
  $("topbarTitle").textContent = topic;
  $("topbarDepth").textContent = depth;
  $("topbarDepth").classList.remove("hidden");
  $("userDepthTag").textContent = depth;

  const statusEl = $("sessionStatus");
  statusEl.textContent = "INITIALIZING";
  statusEl.className = "session-status";

  lastProgress = 0;
  setProgress(3);
  updateStageStepper("plan", false);
  setThinkingExpanded(true);
  setThinkingState("running", "Thinking & planning research...", "Initializing research session");
  startElapsedTimer();
  renderHistorySidebar(null);

  try {
    const filters = getSearchFilters();
    const response = await fetch("/api/research", {
      method: "POST",
      headers: apiHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify({
        topic,
        depth,
        time_range: filters.time_range,
        include_domains: filters.include_domains,
        exclude_domains: filters.exclude_domains
      })
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.detail || "Could not start research");

    currentJobId = result.job_id;
    eventSource = new EventSource(`/api/research/${result.job_id}/events`);

    eventSource.onmessage = message => {
      const event = JSON.parse(message.data);
      if (event.event === "stream_end") {
        eventSource.close();
        eventSource = null;
        if (startButton.disabled) finishUI();
        return;
      }
      handleEvent(event);
    };

    eventSource.onerror = () => {
      if (eventSource && eventSource.readyState === EventSource.CLOSED && startButton.disabled) {
        stopElapsedTimer();
        setThinkingState("error", "Connection interrupted", "Unable to reach research stream");
        $("errorBox").textContent = "Connection to the research server was interrupted. Please try again.";
        $("errorBox").classList.remove("hidden");
        const st = $("sessionStatus");
        st.textContent = "CONNECTION LOST";
        st.className = "session-status failed";
        finishUI();
      }
    };
  } catch (error) {
    stopElapsedTimer();
    setThinkingState("error", "Could not start research", error.message);
    $("errorBox").textContent = error.message;
    $("errorBox").classList.remove("hidden");
    finishUI();
  }
}

async function exportReport(format) {
  if (!currentSession || !currentSession.report) {
    showToast("No completed report available to export yet.");
    return;
  }

  if (format === "print") {
    closeExportMenu();
    window.print();
    return;
  }

  closeExportMenu();
  const exportBtn = $("exportMenuBtn");
  const exportText = $("exportBtnText");
  const prevText = exportText.textContent;
  exportBtn.disabled = true;
  exportText.textContent = `Exporting ${format.toUpperCase()}...`;

  try {
    const response = await fetch("/api/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        title: currentSession.topic || "Research Report",
        markdown: currentSession.report,
        format,
        sources: currentSession.sources || []
      })
    });

    if (!response.ok) {
      const err = await response.json().catch(() => ({}));
      throw new Error(err.detail || "Export failed");
    }

    const blob = await response.blob();
    const disposition = response.headers.get("Content-Disposition") || "";
    const match = disposition.match(/filename="([^"]+)"/);
    const filename = match ? match[1] : `research-report.${format}`;

    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = filename;
    document.body.appendChild(link);
    link.click();
    link.remove();
    URL.revokeObjectURL(url);
    showToast(`Exported ${filename}`);
  } catch (err) {
    showToast(err.message || "Could not export report");
  } finally {
    exportBtn.disabled = false;
    exportText.textContent = prevText;
  }
}

function closeExportMenu() {
  $("exportMenu").classList.add("hidden");
  $("exportMenuBtn").setAttribute("aria-expanded", "false");
}

function openMobileSidebar() {
  $("sidebar").classList.add("open");
  $("sidebarBackdrop").classList.remove("hidden");
}

function closeMobileSidebar() {
  $("sidebar").classList.remove("open");
  $("sidebarBackdrop").classList.add("hidden");
}

function openSyncModal() {
  $("syncKeyInput").value = getClientId();
  const mergeBox = $("mergeSyncHistoryCheckbox");
  if (mergeBox) mergeBox.checked = true;
  $("syncModal").classList.remove("hidden");
  $("syncKeyInput").focus();
}

function closeSyncModal() {
  $("syncModal").classList.add("hidden");
}

function openSyncInfoModal() {
  $("syncInfoModal")?.classList.remove("hidden");
  $("ackSyncInfoBtn")?.focus();
}

function closeSyncInfoModal() {
  $("syncInfoModal")?.classList.add("hidden");
}

async function loadSharedReport(reportId) {
  showSessionLoadingState({
    id: reportId,
    topic: "Loading shared research...",
    depth: "standard",
    durationSeconds: 0
  });
  try {
    const res = await fetch(`/api/public/reports/${encodeURIComponent(reportId)}`);
    if (!res.ok) throw new Error("Shared report not found or expired");
    const data = await res.json();
    $("sessionSkeleton").classList.add("hidden");
    restoreSession({
      id: data.id,
      reportId: data.id,
      topic: data.topic || "Shared Research Report",
      depth: data.depth || "standard",
      durationSeconds: data.durationSeconds || 0,
      sourceCount: data.sourceCount || (data.sources || []).length,
      queryCount: data.queryCount || 0,
      sources: data.sources || [],
      report: data.report || "",
      events: [],
      plan: null
    });
    const statusEl = $("sessionStatus");
    statusEl.textContent = "SHARED REPORT";
    statusEl.className = "session-status done";
    $("thinkingAccordion").classList.add("hidden");
  } catch (err) {
    $("sessionSkeleton").classList.add("hidden");
    const statusEl = $("sessionStatus");
    statusEl.textContent = "NOT FOUND";
    statusEl.className = "session-status failed";
    $("thinkingAccordion").classList.add("hidden");
    $("errorBox").textContent = err.message || "Could not load shared report";
    $("errorBox").classList.remove("hidden");
  }
}

function resetToHome() {
  if (eventSource) {
    eventSource.close();
    eventSource = null;
  }
  stopElapsedTimer();
  historyState.loadingSessionId = null;
  historyState.loadToken++;
  currentSession = null;
  setActiveSessionSnapshot(null);
  if (window.location.pathname.startsWith("/report/")) {
    window.history.replaceState({}, "", "/");
  }
  $("thinkingAccordion").classList.remove("hidden");
  $("sessionSkeleton").classList.add("hidden");
  $("workspace").classList.add("hidden");
  $("hero").classList.remove("hidden");
  $("results").classList.add("hidden");
  $("errorBox").classList.add("hidden");
  $("topbarTitle").textContent = "New Research";
  $("topbarDepth").classList.add("hidden");
  $("liveIndicator").classList.remove("busy");
  $("liveStatusText").textContent = "Ready";
  topicInput.value = "";
  autoResizeTextarea();
  finishUI();
  renderHistorySidebar(null);
  renderRandomSuggestions();
  topicInput.focus();
  closeMobileSidebar();
}

// Event Wiring
$("themeToggle").addEventListener("click", toggleTheme);
$("stopResearchBtn").addEventListener("click", stopActiveResearch);

$("filterToggleBtn").addEventListener("click", () => {
  const drawer = $("filterDrawer");
  const isHidden = drawer.classList.toggle("hidden");
  $("filterToggleBtn").setAttribute("aria-expanded", String(!isHidden));
});

["timeRange", "includeDomains", "excludeDomains"].forEach(id => {
  $(id)?.addEventListener("change", updateFilterIndicator);
  $(id)?.addEventListener("input", updateFilterIndicator);
});

thinkingToggle.addEventListener("click", () => {
  userToggledThinking = true;
  const isExpanded = thinkingAccordion.dataset.expanded === "true";
  setThinkingExpanded(!isExpanded);
});

startButton.addEventListener("click", () => startResearch());

topicInput.addEventListener("input", autoResizeTextarea);
topicInput.addEventListener("keydown", e => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    startResearch();
  }
});

// Delegated depth pill handling
document.addEventListener("click", e => {
  const pill = e.target.closest(".depth-pill");
  if (!pill || !pill.dataset.depth) return;
  setDepth(pill.dataset.depth);
});

const mainScroll = $("mainScroll");
const scrollTopBtn = $("scrollTopBtn");
mainScroll.addEventListener("scroll", () => {
  scrollTopBtn.classList.toggle("hidden", mainScroll.scrollTop < 220);
});
scrollTopBtn.addEventListener("click", () => {
  mainScroll.scrollTo({ top: 0, behavior: "smooth" });
});

// Delegated suggestion click handling
$("suggestionGrid")?.addEventListener("click", e => {
  const button = e.target.closest(".suggestion");
  if (!button) return;
  topicInput.value = (button.dataset.prompt || button.textContent || "").trim();
  autoResizeTextarea();
  topicInput.focus();
});

$("shuffleSuggestionsBtn")?.addEventListener("click", () => {
  renderRandomSuggestions();
});

$("newResearch").addEventListener("click", resetToHome);

$("historyList").addEventListener("scroll", () => {
  const list = $("historyList");
  if (list.scrollTop > 12 || list.scrollTop + list.clientHeight >= list.scrollHeight - 48) {
    historyState.scrolledToLoad = true;
    updateLoadMoreVisibility();
  }
});

$("loadMoreHistoryBtn").addEventListener("click", () => {
  fetchHistoryPage(false);
});

$("clearHistoryBtn").addEventListener("click", () => {
  if (!historyState.items.length) {
    showToast("History is already empty");
    return;
  }
  openConfirmDeleteModal({
    title: "Clear All History",
    message: "Delete all saved research sessions from this device and your synced history? This cannot be undone.",
    confirmLabel: "Clear All",
    onConfirm: async () => {
      localStorage.removeItem(HISTORY_STORAGE_KEY);
      setActiveSessionSnapshot(null);
      historyState.items = [];
      historyState.hasMore = false;
      historyState.cache.clear();
      historyState.scrolledToLoad = false;
      renderHistorySidebar(null);
      try {
        await fetch("/api/history", { method: "DELETE", headers: apiHeaders() });
      } catch {
        // Ignore if offline or DB not configured
      }
      showToast("History cleared");
    },
  });
});

$("closeConfirmDeleteBtn")?.addEventListener("click", closeConfirmDeleteModal);
$("cancelDeleteBtn")?.addEventListener("click", closeConfirmDeleteModal);
$("confirmDeleteModal")?.addEventListener("click", e => {
  if (e.target.id === "confirmDeleteModal") closeConfirmDeleteModal();
});
$("confirmDeleteBtn")?.addEventListener("click", async () => {
  const action = pendingDeleteAction;
  const btn = $("confirmDeleteBtn");
  if (!action) {
    closeConfirmDeleteModal();
    return;
  }
  btn.disabled = true;
  try {
    await action();
  } finally {
    closeConfirmDeleteModal();
  }
});
document.addEventListener("keydown", e => {
  if (e.key !== "Escape") return;
  if (!$("confirmDeleteModal")?.classList.contains("hidden")) {
    closeConfirmDeleteModal();
  } else if (!$("syncInfoModal")?.classList.contains("hidden")) {
    closeSyncInfoModal();
  } else if (!$("syncModal")?.classList.contains("hidden")) {
    closeSyncModal();
  }
});

let historySearchTimer = null;
$("historySearchInput")?.addEventListener("input", e => {
  historyState.searchQuery = e.target.value.trim();
  clearTimeout(historySearchTimer);
  historySearchTimer = setTimeout(() => {
    fetchHistoryPage(true);
  }, 240);
});

$("syncKeyBtn")?.addEventListener("click", openSyncModal);
$("closeSyncModalBtn")?.addEventListener("click", closeSyncModal);
$("syncModal")?.addEventListener("click", e => {
  if (e.target.id === "syncModal") closeSyncModal();
});
$("syncInfoBtn")?.addEventListener("click", openSyncInfoModal);
$("closeSyncInfoModalBtn")?.addEventListener("click", closeSyncInfoModal);
$("ackSyncInfoBtn")?.addEventListener("click", closeSyncInfoModal);
$("syncInfoModal")?.addEventListener("click", e => {
  if (e.target.id === "syncInfoModal") closeSyncInfoModal();
});
$("copySyncKeyBtn")?.addEventListener("click", async () => {
  const val = $("syncKeyInput").value.trim();
  if (!val) return;
  try {
    await navigator.clipboard.writeText(val);
    showToast("Sync Key copied");
  } catch {
    showToast("Could not copy Sync Key");
  }
});
$("resetSyncKeyBtn")?.addEventListener("click", () => {
  const fresh = crypto.randomUUID ? crypto.randomUUID() : `sync_${Date.now()}`;
  $("syncKeyInput").value = fresh;
});
$("saveSyncKeyBtn")?.addEventListener("click", async () => {
  const nextKey = sanitizeClientId($("syncKeyInput").value);
  if (!nextKey) {
    showToast("Enter a valid Sync Key (letters, numbers, - or _)");
    return;
  }

  const previousKey = getClientId();
  const shouldMerge = $("mergeSyncHistoryCheckbox")?.checked ?? true;
  const saveBtn = $("saveSyncKeyBtn");
  const localSessions = loadLocalHistory();

  if (saveBtn) {
    saveBtn.disabled = true;
    saveBtn.textContent = "Applying...";
  }

  let mergedSummary = null;
  if (shouldMerge && (previousKey !== nextKey || localSessions.length > 0)) {
    try {
      const res = await fetch("/api/history/merge", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-Client-Id": nextKey
        },
        body: JSON.stringify({
          source_client_id: previousKey,
          local_sessions: localSessions
        })
      });
      if (res.ok) {
        mergedSummary = await res.json();
      }
    } catch {
      // Fallback gracefully to local browser storage if offline
    }
  }

  if (!shouldMerge) {
    if (previousKey !== nextKey) {
      setActiveSessionSnapshot(null);
    }
    try {
      localStorage.removeItem(HISTORY_STORAGE_KEY);
    } catch {
      // Ignore storage issues
    }
  }

  setClientId(nextKey);
  historyState.cache.clear();
  historyState.items = [];
  historyState.scrolledToLoad = false;

  if (saveBtn) {
    saveBtn.disabled = false;
    saveBtn.textContent = "Apply Sync Key";
  }

  closeSyncModal();
  await fetchHistoryPage(true);

  if (shouldMerge && (previousKey !== nextKey || (mergedSummary?.merged_from_local || 0) > 0)) {
    showToast("Sync Key applied — histories merged");
  } else {
    showToast("Sync Key applied — loading history");
  }
});

$("mobileMenuBtn").addEventListener("click", openMobileSidebar);
$("sidebarBackdrop").addEventListener("click", closeMobileSidebar);

$("shareReportBtn")?.addEventListener("click", async () => {
  const rid = currentSession?.reportId || currentSession?.id;
  if (!rid) {
    showToast("No saved report ID available to share");
    return;
  }
  const shareUrl = `${window.location.origin}/report/${encodeURIComponent(rid)}`;
  try {
    await navigator.clipboard.writeText(shareUrl);
    showToast("Shareable report link copied!");
  } catch {
    showToast(shareUrl);
  }
});

$("copyPromptBtn")?.addEventListener("click", async () => {
  const promptText = ($("researchTitle")?.textContent || currentSession?.topic || "").trim();
  if (!promptText) return;
  const btn = $("copyPromptBtn");
  try {
    await navigator.clipboard.writeText(promptText);
    btn?.classList.add("copied");
    showToast("Prompt copied to clipboard");
    setTimeout(() => btn?.classList.remove("copied"), 1500);
  } catch {
    showToast("Clipboard permission denied");
  }
});

$("copyMarkdownBtn").addEventListener("click", async () => {
  if (!currentSession?.report) return;
  try {
    await navigator.clipboard.writeText(currentSession.report);
    const label = $("copyMarkdownBtn").querySelector("span");
    label.textContent = "Copied!";
    showToast("Markdown copied to clipboard");
    setTimeout(() => {
      label.textContent = "Copy";
    }, 1800);
  } catch {
    showToast("Clipboard permission denied");
  }
});

$("exportMenuBtn").addEventListener("click", e => {
  e.stopPropagation();
  const menu = $("exportMenu");
  const open = menu.classList.toggle("hidden");
  $("exportMenuBtn").setAttribute("aria-expanded", String(!open));
});

document.addEventListener("click", e => {
  if (!e.target.closest("#exportDropdown")) {
    closeExportMenu();
  }
});

document.querySelectorAll(".export-option").forEach(btn => {
  btn.addEventListener("click", () => exportReport(btn.dataset.format));
});

// Initialize
applyTheme(document.documentElement.getAttribute("data-theme") || "dark");
setDepth(depthInput.value || "standard");
renderRandomSuggestions();
fetchHistoryPage(true);
autoResizeTextarea();

const sharedMatch = window.location.pathname.match(/^\/report\/([0-9a-fA-F-]{36})\/?$/);
if (sharedMatch) {
  loadSharedReport(sharedMatch[1]);
} else {
  const savedActive = getActiveSessionSnapshot();
  if (savedActive?.id) {
    const localMatch = loadLocalHistory().find(item => item.id === savedActive.id);
    if (localMatch && localMatch.report) {
      historyState.cache.set(localMatch.id, localMatch);
      restoreSession(localMatch);
    } else {
      openHistorySession(savedActive, { fromRefreshRestore: true });
    }
  }
}
