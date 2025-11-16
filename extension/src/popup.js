const tabs = document.querySelectorAll(".tab");
const panels = document.querySelectorAll(".tab-panel");
const scanButton = document.getElementById("scan-now");
const reportForm = document.getElementById("report-form");
const reportStatus = document.getElementById("report-status");
const reportUrlInput = document.getElementById("report-url");
const reportDescriptionInput = document.getElementById("report-description");
let isScanning = false;

if (scanButton) {
  scanButton.style.display = "none";
  scanButton.addEventListener("click", handleManualScan);
}

if (reportForm) {
  reportForm.addEventListener("submit", submitReport);
}

for (const tab of tabs) {
  tab.addEventListener("click", () => switchTab(tab.dataset.tab));
}

function switchTab(name) {
  tabs.forEach((tab) => tab.classList.toggle("active", tab.dataset.tab === name));
  panels.forEach((panel) => panel.classList.toggle("active", panel.id === name));
  if (name === "home") loadHome();
  if (name === "alerts") loadAlerts();
  if (name === "dashboard") loadDashboard();
  if (name === "report") loadReport();
}

async function getActiveTab() {
  const queryOptions = { active: true, currentWindow: true };
  const [tab] = await chrome.tabs.query(queryOptions);
  return tab;
}

async function loadHome() {
  const verdictElement = document.getElementById("home-verdict");
  const urlElement = document.getElementById("home-url");
  const reasonsElement = document.getElementById("home-reasons");
  verdictElement.textContent = "Checking...";
  verdictElement.className = "verdict";
  reasonsElement.innerHTML = "";

  const tab = await getActiveTab();
  if (!tab) {
    verdictElement.textContent = "No active tab";
    toggleScanButton(false);
    return;
  }

  toggleScanButton(false);

  chrome.runtime.sendMessage({ type: "GET_SCAN_RESULT", tabId: tab.id }, (result) => {
    if (!result) {
      verdictElement.textContent = "No scan yet";
      urlElement.textContent = tab.url || "";
      toggleScanButton(true);
      triggerScan(tab, { silent: true });
      return;
    }
    verdictElement.textContent = result.verdict.toUpperCase();
    verdictElement.classList.add(result.verdict);
    urlElement.textContent = result.url;
    reasonsElement.innerHTML = "";
    result.reasons.forEach((reason) => {
      const item = document.createElement("li");
      item.textContent = reason;
      reasonsElement.appendChild(item);
    });
    toggleScanButton(false);
  });
}

function loadAlerts() {
  const list = document.getElementById("alerts-list");
  list.innerHTML = "";
  chrome.runtime.sendMessage({ type: "GET_ALERTS" }, (alerts) => {
    if (!alerts || alerts.length === 0) {
      const empty = document.createElement("li");
      empty.textContent = "No alerts yet";
      list.appendChild(empty);
      return;
    }
    alerts.forEach((alert) => {
      const item = document.createElement("li");
      item.className = "alert-item";
      const url = document.createElement("p");
      url.className = "url";
      url.textContent = alert.url;
      const reasonList = document.createElement("ul");
      alert.reasons.slice(0, 3).forEach((reason) => {
        const li = document.createElement("li");
        li.textContent = reason;
        reasonList.appendChild(li);
      });
      const ts = document.createElement("p");
      ts.className = "timestamp";
      ts.textContent = new Date(alert.timestamp).toLocaleString();
      item.appendChild(url);
      item.appendChild(reasonList);
      item.appendChild(ts);
      list.appendChild(item);
    });
  });

  renderTrending();
}

function loadDashboard() {
  chrome.runtime.sendMessage({ type: "GET_DASHBOARD" }, (stats) => {
    document.getElementById("stat-safe").textContent = stats?.safe ?? 0;
    document.getElementById("stat-caution").textContent = stats?.caution ?? 0;
    document.getElementById("stat-danger").textContent = stats?.danger ?? 0;
  });
}

async function handleManualScan() {
  if (isScanning) return;
  const tab = await getActiveTab();
  if (!tab || !tab.url || !tab.url.startsWith("http")) {
    alert("Active tab is not scannable.");
    return;
  }
  triggerScan(tab, { silent: false });
}

function triggerScan(tab, { silent } = { silent: false }) {
  if (!tab || !tab.url || !tab.url.startsWith("http")) {
    if (!silent) {
      alert("Active tab is not scannable.");
    }
    return;
  }
  if (isScanning) return;
  isScanning = true;
  setScanButtonState("Scanning...", true);
  chrome.runtime.sendMessage({ type: "RUN_SCAN", tabId: tab.id, url: tab.url }, (response) => {
    isScanning = false;
    setScanButtonState("Scan current tab", false);
    if (!response || response.ok !== true) {
      if (!silent) {
        alert("Scan failed. Please try again.");
      }
      return;
    }
    loadHome();
    loadAlerts();
    loadDashboard();
  });
}

function toggleScanButton(show) {
  if (!scanButton) return;
  scanButton.style.display = show ? "inline-flex" : "none";
}

function setScanButtonState(label, disabled) {
  if (!scanButton) return;
  scanButton.textContent = label;
  scanButton.disabled = disabled;
}

switchTab("home");
loadAlerts();
loadDashboard();

async function loadReport() {
  const tab = await getActiveTab();
  if (tab && reportUrlInput) {
    reportUrlInput.value = tab.url || "";
  }
  if (reportDescriptionInput) {
    reportDescriptionInput.value = "";
  }
  if (reportStatus) {
    reportStatus.textContent = "";
  }
}

async function submitReport(event) {
  if (!reportForm) return;
  event.preventDefault();
  const tab = await getActiveTab();
  const formData = new FormData(reportForm);
  const payload = {
    url: formData.get("url") || (tab?.url ?? ""),
    description: formData.get("description") || "",
    reporter_email: formData.get("email") || null,
    evidence_url: formData.get("evidence") || null,
    tags: (formData.get("tags") || "")
      .split(",")
      .map((tag) => tag.trim())
      .filter(Boolean),
  };
  if (!payload.url || !payload.description) {
    if (reportStatus) {
      reportStatus.textContent = "URL and description are required.";
    }
    return;
  }
  setReportFormState(true, "Submitting...");
  try {
    const apiBaseUrl = await getApiBaseUrl();
    const response = await fetch(`${apiBaseUrl}/reports`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    if (reportStatus) {
      reportStatus.textContent = "Thank you! Moderation will review shortly.";
    }
    reportForm.reset();
    if (tab?.url) {
      reportUrlInput.value = tab.url;
    }
  } catch (error) {
    console.error("report submit failed", error);
    if (reportStatus) {
      reportStatus.textContent = "Couldn't submit report. Please try again.";
    }
  } finally {
    setReportFormState(false, "Submit Report");
  }
}

function setReportFormState(disabled, label) {
  if (!reportForm) return;
  const submitBtn = reportForm.querySelector(".submit-btn");
  if (submitBtn) {
    submitBtn.disabled = disabled;
    submitBtn.textContent = label;
  }
}

async function renderTrending() {
  const list = document.getElementById("trending-list");
  if (!list) return;
  list.innerHTML = "Loading...";
  chrome.runtime.sendMessage({ type: "GET_TRENDING" }, (items) => {
    if (!items || !items.length) {
      list.innerHTML = "<li>No community alerts yet.</li>";
      return;
    }
    list.innerHTML = "";
    items.forEach((item) => {
      const li = document.createElement("li");
      li.className = "trending-item";
      const tags = item.tags?.length ? ` — Tags: ${item.tags.join(", ")}` : "";
      li.innerHTML = `<strong>${item.domain}</strong> (${item.report_count}) ${tags}`;
      list.appendChild(li);
    });
  });
}

function getApiBaseUrl() {
  return new Promise((resolve) => {
    chrome.storage.sync.get(["apiBaseUrl"], (config) => {
      resolve(config["apiBaseUrl"] || "http://localhost:8000");
    });
  });
}
