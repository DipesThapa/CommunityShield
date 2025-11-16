const DEFAULT_API_BASE_URL = "http://localhost:8000";
const STORAGE_SCAN_RESULTS = "scanResults";
const STORAGE_ALERTS = "alerts";
const STORAGE_API_BASE = "apiBaseUrl";
const STORAGE_TRENDING = "trendingAlerts";
const STORAGE_PAGE_FEATURES = "pageFeatures";
const TRENDING_REFRESH_INTERVAL = 30 * 60 * 1000; // 30 minutes

chrome.runtime.onInstalled.addListener(() => {
  chrome.action.setBadgeText({ text: "" });
  chrome.action.setBadgeBackgroundColor({ color: "#2563eb" });
  chrome.storage.sync.get([STORAGE_API_BASE], (config) => {
    if (!config[STORAGE_API_BASE]) {
      chrome.storage.sync.set({ [STORAGE_API_BASE]: DEFAULT_API_BASE_URL });
    }
  });
});

refreshTrendingAlerts(true);
setInterval(() => refreshTrendingAlerts(false), TRENDING_REFRESH_INTERVAL);

function shouldScan(tab) {
  return tab && tab.url && tab.url.startsWith("http");
}

chrome.tabs.onUpdated.addListener((tabId, changeInfo, tab) => {
  if (changeInfo.status !== "complete" || !shouldScan(tab)) {
    return;
  }
  runScan(tabId, tab.url);
});

chrome.tabs.onActivated.addListener(async ({ tabId }) => {
  try {
    const tab = await chrome.tabs.get(tabId);
    if (shouldScan(tab)) {
      runScan(tabId, tab.url);
    }
  } catch (error) {
    console.warn("onActivated get tab failed", error);
  }
});

chrome.tabs.onRemoved.addListener((tabId) => {
  chrome.storage.local.get([STORAGE_SCAN_RESULTS], (data) => {
    const scans = data[STORAGE_SCAN_RESULTS] || {};
    if (scans[tabId]) {
      delete scans[tabId];
      chrome.storage.local.set({ [STORAGE_SCAN_RESULTS]: scans });
    }
  });
  prunePageFeatures(tabId);
});

async function runScan(tabId, url, options = {}) {
  const { notifyFailure = false } = options;
  if (!tabId || !url || !url.startsWith("http")) {
    if (notifyFailure) {
      throw new Error("Invalid tab or URL for scanning");
    }
    return;
  }
  try {
    await chrome.action.setBadgeText({ tabId, text: "..." });
    const apiBaseUrl = await getApiBaseUrl();
    const pageFeatures = await getPageFeatures(tabId);
    const response = await fetch(`${apiBaseUrl}/scan`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url, features: pageFeatures || undefined }),
    });
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const payload = await response.json();
    await persistResult(tabId, payload);
    await updateBadge(tabId, payload.verdict);
    if (payload.verdict === "danger") {
      await recordAlert(payload);
    }
  } catch (error) {
    console.error("scan failed", error);
    await chrome.action.setBadgeBackgroundColor({ tabId, color: "#d97706" });
    await chrome.action.setBadgeText({ tabId, text: "!" });
    if (notifyFailure) {
      throw error;
    }
  }
}

function getApiBaseUrl() {
  return new Promise((resolve) => {
    chrome.storage.sync.get([STORAGE_API_BASE], (config = {}) => {
      resolve(config?.[STORAGE_API_BASE] || DEFAULT_API_BASE_URL);
    });
  });
}

async function persistResult(tabId, payload) {
  const data = await chrome.storage.local.get([STORAGE_SCAN_RESULTS]);
  const scans = data[STORAGE_SCAN_RESULTS] || {};
  scans[tabId] = {
    url: payload.url,
    verdict: payload.verdict,
    score: payload.score,
    reasons: payload.reasons,
    blacklistMatch: payload.blacklist_match,
    scannedAt: new Date().toISOString(),
  };
  await chrome.storage.local.set({ [STORAGE_SCAN_RESULTS]: scans });
}

async function updateBadge(tabId, verdict) {
  const colors = {
    safe: "#16a34a",
    caution: "#d97706",
    danger: "#dc2626",
  };
  const labels = {
    safe: "OK",
    caution: "!",
    danger: "X",
  };
  await chrome.action.setBadgeBackgroundColor({ tabId, color: colors[verdict] || "#6b7280" });
  await chrome.action.setBadgeText({ tabId, text: labels[verdict] || "?" });
}

async function recordAlert(payload) {
  const data = await chrome.storage.local.get([STORAGE_ALERTS]);
  const alerts = data[STORAGE_ALERTS] || [];
  alerts.unshift({
    url: payload.url,
    reasons: payload.reasons,
    score: payload.score,
    timestamp: new Date().toISOString(),
  });
  const trimmed = alerts.slice(0, 20);
  await chrome.storage.local.set({ [STORAGE_ALERTS]: trimmed });
}

chrome.runtime.onMessage.addListener((message, sender, sendResponse) => {
  if (message.type === "GET_SCAN_RESULT") {
    chrome.storage.local.get([STORAGE_SCAN_RESULTS], (data) => {
      const scans = data[STORAGE_SCAN_RESULTS] || {};
      sendResponse(scans[message.tabId] || null);
    });
    return true;
  }
  if (message.type === "GET_ALERTS") {
    chrome.storage.local.get([STORAGE_ALERTS], (data) => {
      sendResponse(data[STORAGE_ALERTS] || []);
    });
    return true;
  }
  if (message.type === "GET_DASHBOARD") {
    chrome.storage.local.get([STORAGE_SCAN_RESULTS], (data) => {
      const scans = Object.values(data[STORAGE_SCAN_RESULTS] || {});
      const stats = scans.reduce(
        (acc, scan) => {
          acc.counts[scan.verdict] = (acc.counts[scan.verdict] || 0) + 1;
          if (scan.verdict === "danger") acc.danger += 1;
          if (scan.verdict === "caution") acc.caution += 1;
          if (scan.verdict === "safe") acc.safe += 1;
          return acc;
        },
        { counts: { safe: 0, caution: 0, danger: 0 }, safe: 0, caution: 0, danger: 0 }
      );
      sendResponse(stats);
    });
    return true;
  }
  if (message.type === "RUN_SCAN") {
    runScan(message.tabId, message.url, { notifyFailure: true })
      .then(() => sendResponse({ ok: true }))
      .catch((error) => {
        console.error("manual runScan failed", error);
        sendResponse({ ok: false, error: error?.message || "Scan failed" });
      });
    return true;
  }
  if (message.type === "GET_TRENDING") {
    chrome.storage.local.get([STORAGE_TRENDING], (data) => {
      sendResponse(data[STORAGE_TRENDING] || []);
    });
    return true;
  }
  if (message.type === "PAGE_FEATURES") {
    const tabId = sender.tab?.id;
    if (!tabId) {
      sendResponse?.({ ok: false });
      return false;
    }
    chrome.storage.local.get([STORAGE_PAGE_FEATURES], (data) => {
      const features = data[STORAGE_PAGE_FEATURES] || {};
      features[tabId] = message.features;
      chrome.storage.local.set({ [STORAGE_PAGE_FEATURES]: features });
      sendResponse?.({ ok: true });
    });
    return true;
  }
  return false;
});

async function refreshTrendingAlerts(showNotification) {
  try {
    const apiBase = await getApiBaseUrl();
    const response = await fetch(`${apiBase}/alerts/trending?limit=5`);
    if (!response.ok) {
      throw new Error(`HTTP ${response.status}`);
    }
    const items = await response.json();
    await chrome.storage.local.set({ [STORAGE_TRENDING]: items });
    if (showNotification && items.length) {
      const top = items[0];
      chrome.notifications?.create?.({
        type: "basic",
        iconUrl: "assets/icon-128.png",
        title: "Trending UK Scam",
        message: `${top.domain} has ${top.report_count} community reports. Stay alert!`,
        priority: 1,
      });
    }
  } catch (error) {
    console.warn("Unable to refresh trending alerts", error);
  }
}

function getPageFeatures(tabId) {
  return new Promise((resolve) => {
    chrome.storage.local.get([STORAGE_PAGE_FEATURES], (data) => {
      const store = data[STORAGE_PAGE_FEATURES] || {};
      resolve(store[tabId] || null);
    });
  });
}

function prunePageFeatures(tabId) {
  chrome.storage.local.get([STORAGE_PAGE_FEATURES], (data) => {
    const store = data[STORAGE_PAGE_FEATURES] || {};
    if (store[tabId]) {
      delete store[tabId];
      chrome.storage.local.set({ [STORAGE_PAGE_FEATURES]: store });
    }
  });
}
