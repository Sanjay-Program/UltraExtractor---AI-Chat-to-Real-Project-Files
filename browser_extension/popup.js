const LOCAL_SERVER = "http://localhost:5050";

const ui = {
  status: document.getElementById("status"),
  blockCount: document.getElementById("blockCount"),
  charCount: document.getElementById("charCount"),
  readyState: document.getElementById("readyState"),
  serverDot: document.getElementById("serverDot"),
  serverLabel: document.getElementById("serverLabel"),
  platformChip: document.getElementById("platformChip"),
  btnExtract: document.getElementById("btnExtract"),
  btnSendUI: document.getElementById("btnSendUI"),
  btnCopy: document.getElementById("btnCopy"),
  btnDownload: document.getElementById("btnDownload"),
};

let extractedMarkdown = "";
let extractedBlocks = 0;

boot();

function boot() {
  checkServer();
  runExtraction();

  ui.btnExtract.addEventListener("click", runExtraction);
  ui.btnSendUI.addEventListener("click", sendToWebUI);
  ui.btnCopy.addEventListener("click", copyMarkdown);
  ui.btnDownload.addEventListener("click", downloadText);
}

async function runExtraction() {
  setStatus("Analyzing active page...");
  const [tab] = await chrome.tabs.query({ active: true, currentWindow: true });
  if (!tab) {
    setStatus("No active tab found.");
    return;
  }

  try {
    await chrome.scripting.executeScript({ target: { tabId: tab.id }, files: ["content.js"] });
  } catch (_e) {
    // Ignore if already injected
  }

  chrome.tabs.sendMessage(tab.id, { action: "ping" }, (pingResp) => {
    if (chrome.runtime.lastError || !pingResp?.ok) {
      ui.platformChip.textContent = "Unsupported";
      setStatus("This page is not a supported AI chat.");
      applyReadyState(false);
      return;
    }

    const platform = normalizeHost(pingResp.site || "unknown");
    ui.platformChip.textContent = platform;

    chrome.tabs.sendMessage(tab.id, { action: "extract" }, (result) => {
      if (chrome.runtime.lastError || result?.error) {
        setStatus(result?.error || "Extraction failed.");
        applyReadyState(false);
        return;
      }

      extractedBlocks = result.blocks || 0;
      extractedMarkdown = result.markdown || "";

      ui.blockCount.textContent = String(extractedBlocks);
      ui.charCount.textContent = String(extractedMarkdown.length);
      applyReadyState(extractedBlocks > 0);

      if (!extractedBlocks) {
        setStatus("No code blocks detected yet. Scroll or open full thread.");
      } else {
        setStatus(`Ready: ${extractedBlocks} block(s) captured.`);
      }
    });
  });
}

async function checkServer() {
  try {
    const r = await fetch(LOCAL_SERVER, { signal: AbortSignal.timeout(1500) });
    if (r.ok) {
      ui.serverDot.classList.add("ok");
      ui.serverLabel.textContent = "Web UI online at localhost:5050";
    }
  } catch (_e) {
    ui.serverDot.classList.remove("ok");
    ui.serverLabel.textContent = "Web UI offline (localhost:5050)";
  }
}

async function sendToWebUI() {
  if (!extractedMarkdown) return;
  await chrome.storage.session.set({ pendingChat: extractedMarkdown });
  chrome.tabs.create({ url: `${LOCAL_SERVER}?fromExtension=1` });
  window.close();
}

async function copyMarkdown() {
  if (!extractedMarkdown) return;
  try {
    await navigator.clipboard.writeText(extractedMarkdown);
    setStatus("Markdown copied to clipboard.");
  } catch (_e) {
    setStatus("Clipboard copy failed.");
  }
}

function downloadText() {
  if (!extractedMarkdown) return;
  const blob = new Blob([extractedMarkdown], { type: "text/plain" });
  const url = URL.createObjectURL(blob);
  const ts = new Date().toISOString().replace(/[:.]/g, "-").slice(0, 19);
  chrome.downloads.download({ url, filename: `ultraextractor_${ts}.txt`, saveAs: false });
  setStatus("Downloaded chat export.");
  setTimeout(() => URL.revokeObjectURL(url), 1500);
}

function applyReadyState(ready) {
  ui.readyState.textContent = ready ? "Yes" : "No";
  ui.btnSendUI.disabled = !ready;
  ui.btnCopy.disabled = !ready;
  ui.btnDownload.disabled = !ready;
}

function setStatus(text) {
  ui.status.textContent = text;
}

function normalizeHost(host) {
  if (host.includes("chatgpt")) return "ChatGPT";
  if (host.includes("claude")) return "Claude";
  if (host.includes("deepseek")) return "DeepSeek";
  if (host.includes("gemini")) return "Gemini";
  if (host.includes("aistudio")) return "AI Studio";
  return host;
}
