const state = {
  blocks: [],
  selectedIndex: -1,
  sessions: loadSessions(),
};

const SAMPLE_TEXT = `### app.py
\`\`\`python
from flask import Flask
app = Flask(__name__)

@app.route('/')
def home():
    return "Hello"
\`\`\`

### requirements.txt
\`\`\`txt
flask
\`\`\`
`;

const el = {
  pasteArea: document.getElementById("pasteArea"),
  parseBtn: document.getElementById("parseBtn"),
  downloadBtn: document.getElementById("downloadBtn"),
  importSampleBtn: document.getElementById("importSampleBtn"),
  searchInput: document.getElementById("searchInput"),
  riskFilter: document.getElementById("riskFilter"),
  blocksList: document.getElementById("blocksList"),
  resultsEmpty: document.getElementById("resultsEmpty"),
  toggleAllBtn: document.getElementById("toggleAllBtn"),
  status: document.getElementById("status"),
  fileInput: document.getElementById("fileInput"),
  dropzone: document.getElementById("dropzone"),
  previewMeta: document.getElementById("previewMeta"),
  previewCode: document.getElementById("previewCode"),
  sessionList: document.getElementById("sessionList"),
  treeView: document.getElementById("treeView"),
  frameworkBadge: document.getElementById("frameworkBadge"),
  langBadge: document.getElementById("langBadge"),
  qualityBadge: document.getElementById("qualityBadge"),
  statBlocks: document.getElementById("statBlocks"),
  statIncluded: document.getElementById("statIncluded"),
  statSecrets: document.getElementById("statSecrets"),
  statLines: document.getElementById("statLines"),
  launchWorkspace: document.getElementById("launchWorkspace"),
  heroStart: document.getElementById("heroStart"),
  heroSample: document.getElementById("heroSample"),
  onboardingModal: document.getElementById("onboardingModal"),
  onboardDone: document.getElementById("onboardDone"),
  onboardSample: document.getElementById("onboardSample"),
  themeToggle: document.getElementById("themeToggle"),
};

wireEvents();
renderSessions();
updateInsights();
updateStats();
initOnboarding();

function wireEvents() {
  el.parseBtn.addEventListener("click", parseChat);
  el.downloadBtn.addEventListener("click", downloadZip);
  el.importSampleBtn.addEventListener("click", importSample);
  el.heroSample.addEventListener("click", importSample);
  el.heroStart.addEventListener("click", () => jumpToWorkspace(true));
  el.launchWorkspace.addEventListener("click", () => jumpToWorkspace(true));

  el.searchInput.addEventListener("input", renderBlocks);
  el.riskFilter.addEventListener("change", renderBlocks);
  el.toggleAllBtn.addEventListener("click", toggleAll);

  el.dropzone.addEventListener("click", () => el.fileInput.click());
  el.fileInput.addEventListener("change", () => {
    if (el.fileInput.files[0]) readFile(el.fileInput.files[0]);
  });

  ["dragenter", "dragover"].forEach((evt) => {
    el.dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      el.dropzone.classList.add("over");
    });
  });
  ["dragleave", "drop"].forEach((evt) => {
    el.dropzone.addEventListener(evt, (e) => {
      e.preventDefault();
      el.dropzone.classList.remove("over");
    });
  });
  el.dropzone.addEventListener("drop", (e) => {
    const file = e.dataTransfer.files[0];
    if (file) readFile(file);
  });

  document.addEventListener("keydown", (e) => {
    if (e.key === "/") {
      e.preventDefault();
      el.searchInput.focus();
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "enter") {
      e.preventDefault();
      parseChat();
    }
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "d") {
      e.preventDefault();
      if (!el.downloadBtn.disabled) downloadZip();
    }
  });

  el.onboardDone.addEventListener("click", () => {
    localStorage.setItem("ultra_onboarded", "1");
    el.onboardingModal.close();
    jumpToWorkspace(false);
  });
  el.onboardSample.addEventListener("click", () => {
    importSample();
    localStorage.setItem("ultra_onboarded", "1");
    el.onboardingModal.close();
    jumpToWorkspace(true);
  });

  document.querySelectorAll(".side-link").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".side-link").forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      const panel = btn.dataset.panel;
      const target = document.getElementById(`panel-${panel}`);
      if (target) target.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  });

  el.themeToggle.addEventListener("click", toggleTheme);
}

function toggleTheme() {
  const root = document.documentElement;
  const light = root.getAttribute("data-theme") === "light";
  root.setAttribute("data-theme", light ? "dark" : "light");
  el.themeToggle.textContent = light ? "Light" : "Dark";
}

function initOnboarding() {
  const done = localStorage.getItem("ultra_onboarded") === "1";
  if (!done) {
    setTimeout(() => el.onboardingModal.showModal(), 500);
  }
}

function jumpToWorkspace(focusInput) {
  document.getElementById("workspace").scrollIntoView({ behavior: "smooth", block: "start" });
  if (focusInput) setTimeout(() => el.pasteArea.focus(), 420);
}

function importSample() {
  el.pasteArea.value = SAMPLE_TEXT;
  setStatus("Sample chat loaded. Press Analyze Chat.", "info");
}

function readFile(file) {
  const reader = new FileReader();
  reader.onload = (evt) => {
    el.pasteArea.value = evt.target.result || "";
    setStatus(`Loaded ${file.name} (${Math.round(file.size / 1024)} KB)`, "success");
  };
  reader.readAsText(file);
}

async function parseChat() {
  const text = el.pasteArea.value.trim();
  if (!text) {
    setStatus("Paste chat text or upload a file first.", "warn");
    return;
  }

  try {
    setStatus("Parsing conversation...", "info");
    el.parseBtn.disabled = true;

    const response = await fetch("/api/parse", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        text,
        skip_commands: document.getElementById("optSkipCmds").checked,
        skip_tree: document.getElementById("optSkipTree").checked,
        scan_secrets: document.getElementById("optScanSecrets").checked,
      }),
    });

    const data = await response.json();
    if (!response.ok || data.error) {
      throw new Error(data.error || "Parse failed");
    }

    state.blocks = (data.blocks || []).map((b) => ({ ...b, expanded: false, included: b.included !== false }));
    state.selectedIndex = state.blocks.length ? 0 : -1;
    saveSessionSnapshot(state.blocks);

    renderBlocks();
    renderSessions();
    updateInsights();
    updateStats();
    updatePreview();

    el.downloadBtn.disabled = !state.blocks.some((b) => !b.skip && b.included);
    setStatus(`Detected ${state.blocks.length} block(s).`, "success");
    jumpToWorkspace(false);
  } catch (err) {
    setStatus(err.message || "Unexpected error", "error");
  } finally {
    el.parseBtn.disabled = false;
  }
}

function renderBlocks() {
  const query = el.searchInput.value.trim().toLowerCase();
  const filter = el.riskFilter.value;

  const filtered = state.blocks
    .map((block, index) => ({ block, index }))
    .filter(({ block }) => {
      const searchable = `${block.filename} ${block.lang}`.toLowerCase();
      if (query && !searchable.includes(query)) return false;
      if (filter === "secrets" && !block.secrets) return false;
      if (filter === "included" && (block.skip || !block.included)) return false;
      return true;
    });

  el.blocksList.innerHTML = "";
  el.resultsEmpty.style.display = filtered.length ? "none" : "block";

  filtered.forEach(({ block, index }) => {
    const card = document.createElement("article");
    card.className = "block-card";
    card.draggable = true;
    card.dataset.index = String(index);

    card.addEventListener("dragstart", () => card.classList.add("dragging"));
    card.addEventListener("dragend", () => card.classList.remove("dragging"));
    card.addEventListener("dragover", (e) => e.preventDefault());
    card.addEventListener("drop", () => reorderBlocks(Number(card.dataset.index), index));

    const syntaxStatus = inferSyntaxStatus(block);
    const risk = block.secrets ? "secret" : "clean";

    card.innerHTML = `
      <div class="block-head">
        <div class="drag-handle" title="Drag to reorder">⋮⋮</div>
        <input class="filename-input" value="${escapeHtml(block.filename)}" ${block.skip ? "disabled" : ""} />
        <div class="badges">
          <span class="badge">${escapeHtml(block.lang || "txt")}</span>
          <span class="badge">${escapeHtml(block.method)}</span>
          <span class="badge">${block.lines} lines</span>
          <span class="badge">${syntaxStatus}</span>
          ${block.secrets ? '<span class="badge secret">risk</span>' : ""}
        </div>
        <div class="block-actions">
          <button class="icon-btn ${block.included && !block.skip ? "active" : ""}" title="Include/Exclude">✓</button>
          <button class="icon-btn ${block.expanded ? "active" : ""}" title="Expand">{ }</button>
        </div>
      </div>
      <pre class="block-code ${block.expanded ? "open" : ""}">${escapeHtml(block.code)}</pre>
    `;

    const [filenameInput] = card.getElementsByClassName("filename-input");
    const actionButtons = card.getElementsByClassName("icon-btn");

    filenameInput.addEventListener("input", (e) => {
      state.blocks[index].filename = e.target.value;
      updateInsights();
      updatePreview();
    });

    actionButtons[0].addEventListener("click", () => {
      if (state.blocks[index].skip) return;
      state.blocks[index].included = !state.blocks[index].included;
      renderBlocks();
      updateStats();
      el.downloadBtn.disabled = !state.blocks.some((b) => !b.skip && b.included);
    });

    actionButtons[1].addEventListener("click", () => {
      state.blocks[index].expanded = !state.blocks[index].expanded;
      renderBlocks();
    });

    card.addEventListener("click", () => {
      state.selectedIndex = index;
      updatePreview();
    });

    el.blocksList.appendChild(card);
  });
}

function reorderBlocks(from, to) {
  if (from === to || from < 0 || to < 0) return;
  const moved = state.blocks.splice(from, 1)[0];
  state.blocks.splice(to, 0, moved);
  renderBlocks();
  updateInsights();
  updateStats();
}

function toggleAll() {
  const anyIncluded = state.blocks.some((b) => !b.skip && b.included);
  state.blocks = state.blocks.map((b) => (b.skip ? b : { ...b, included: !anyIncluded }));
  renderBlocks();
  updateStats();
  el.downloadBtn.disabled = !state.blocks.some((b) => !b.skip && b.included);
}

async function downloadZip() {
  const blocks = state.blocks.filter((b) => !b.skip && b.included);
  if (!blocks.length) {
    setStatus("No files selected for export.", "warn");
    return;
  }

  try {
    setStatus("Building ZIP package...", "info");
    el.downloadBtn.disabled = true;

    const response = await fetch("/api/download", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        blocks,
        options: {
          init_py: document.getElementById("optInitPy").checked,
          validate: document.getElementById("optValidate").checked,
          detect: document.getElementById("optDetect").checked,
          gen_readme: document.getElementById("optGenReadme").checked,
        },
      }),
    });

    if (!response.ok) throw new Error("Download failed");

    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "ultraextractor_project.zip";
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);

    burstConfetti();
    setStatus("ZIP downloaded successfully.", "success");
  } catch (err) {
    setStatus(err.message || "Failed to download ZIP", "error");
  } finally {
    el.downloadBtn.disabled = !state.blocks.some((b) => !b.skip && b.included);
  }
}

function updatePreview() {
  if (state.selectedIndex < 0 || !state.blocks[state.selectedIndex]) {
    el.previewMeta.textContent = "Select a block to inspect code.";
    el.previewCode.textContent = "// no selection";
    return;
  }

  const block = state.blocks[state.selectedIndex];
  el.previewMeta.textContent = `${block.filename} · ${block.lang || "txt"} · ${block.lines} lines · ${block.method}`;
  el.previewCode.textContent = block.code;
}

function updateStats() {
  const blocks = state.blocks.length;
  const included = state.blocks.filter((b) => !b.skip && b.included).length;
  const secrets = state.blocks.filter((b) => b.secrets).length;
  const lines = state.blocks.reduce((acc, b) => acc + (b.lines || 0), 0);

  el.statBlocks.textContent = String(blocks);
  el.statIncluded.textContent = String(included);
  el.statSecrets.textContent = String(secrets);
  el.statLines.textContent = String(lines);
}

function updateInsights() {
  const files = state.blocks.filter((b) => !b.skip);
  const framework = detectFramework(files);
  const lang = mostCommonLanguage(files);
  const quality = scoreQuality(files);

  el.frameworkBadge.textContent = framework;
  el.langBadge.textContent = lang;
  el.qualityBadge.textContent = quality;
  el.treeView.textContent = buildTree(files.map((b) => b.filename));
}

function detectFramework(files) {
  const names = files.map((f) => f.filename.toLowerCase());
  if (names.some((n) => n.endsWith("manage.py"))) return "Django";
  if (names.some((n) => n.endsWith("next.config.js"))) return "Next.js";
  if (names.some((n) => n.includes("app.py"))) return "Flask/FastAPI";
  if (names.some((n) => n.endsWith("package.json"))) return "Node.js";
  if (names.some((n) => n.endsWith("cargo.toml"))) return "Rust Cargo";
  return "Unknown";
}

function mostCommonLanguage(files) {
  if (!files.length) return "N/A";
  const map = {};
  files.forEach((f) => {
    const key = (f.lang || "txt").toLowerCase();
    map[key] = (map[key] || 0) + 1;
  });
  return Object.entries(map).sort((a, b) => b[1] - a[1])[0][0];
}

function scoreQuality(files) {
  if (!files.length) return "Pending";
  const fallback = files.filter((f) => f.method === "fallback").length;
  const risks = files.filter((f) => f.secrets).length;
  if (!fallback && !risks) return "Excellent";
  if (fallback < files.length * 0.25 && risks < 2) return "Good";
  return "Review Needed";
}

function buildTree(paths) {
  if (!paths.length) return "No files to show.";
  return paths.slice(0, 80).map((p) => `• ${p}`).join("\n");
}

function renderSessions() {
  el.sessionList.innerHTML = "";
  if (!state.sessions.length) {
    el.sessionList.innerHTML = '<div class="session-item">No saved sessions yet.</div>';
    return;
  }

  state.sessions.slice(0, 6).forEach((session) => {
    const node = document.createElement("article");
    node.className = "session-item";
    node.innerHTML = `<strong>${session.count} files</strong><p>${new Date(session.ts).toLocaleString()}</p>`;
    node.addEventListener("click", () => {
      state.blocks = session.blocks.map((b) => ({ ...b }));
      state.selectedIndex = state.blocks.length ? 0 : -1;
      renderBlocks();
      updateStats();
      updateInsights();
      updatePreview();
      el.downloadBtn.disabled = !state.blocks.some((b) => !b.skip && b.included);
      setStatus("Session restored.", "success");
    });
    el.sessionList.appendChild(node);
  });
}

function saveSessionSnapshot(blocks) {
  const record = {
    ts: Date.now(),
    count: blocks.filter((b) => !b.skip).length,
    blocks: blocks.slice(0, 250),
  };
  state.sessions = [record, ...state.sessions].slice(0, 10);
  localStorage.setItem("ultra_sessions", JSON.stringify(state.sessions));
}

function loadSessions() {
  try {
    const raw = localStorage.getItem("ultra_sessions");
    return raw ? JSON.parse(raw) : [];
  } catch (_e) {
    return [];
  }
}

function burstConfetti() {
  const root = document.getElementById("confettiRoot");
  const colors = ["#6b8cff", "#6af0d2", "#f4b860", "#ff758d", "#9f7cff"];
  for (let i = 0; i < 75; i += 1) {
    const node = document.createElement("span");
    node.className = "confetti";
    node.style.left = `${Math.random() * 100}%`;
    node.style.background = colors[Math.floor(Math.random() * colors.length)];
    node.style.animationDelay = `${Math.random() * 180}ms`;
    root.appendChild(node);
    setTimeout(() => node.remove(), 1200);
  }
}

function inferSyntaxStatus(block) {
  const lang = (block.lang || "").toLowerCase();
  if (!lang) return "unknown";
  if (["python", "py", "javascript", "js", "typescript", "ts", "json", "html"].includes(lang)) {
    return "ready";
  }
  return "basic";
}

function setStatus(message, type) {
  const color = {
    success: "#8ef0c8",
    warn: "#f4c57d",
    error: "#ffa0b0",
    info: "#a9b9dc",
  }[type || "info"];
  el.status.innerHTML = `<span style="color:${color}">${escapeHtml(message)}</span>`;
}

function escapeHtml(text) {
  return String(text || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/\"/g, "&quot;")
    .replace(/'/g, "&#039;");
}
