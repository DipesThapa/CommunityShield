# CommunityShield Chrome Extension (Phase 1)

Real-time browser companion that calls the CommunityShield backend to classify pages and visualize risk to UK users.

## Load in Chrome (Developer Mode)

1. Open `chrome://extensions` and enable **Developer mode**.
2. Click **Load unpacked** and select the `extension/` directory from this repo.
3. Keep the FastAPI backend running locally on `http://localhost:8000` (or override via `chrome.storage.sync.set({ apiBaseUrl: "https://staging.example" })`).
4. Navigate to any website—the badge will show `OK`, `!`, or `X`. Use the **Report** tab to submit suspicious URLs. The Alerts tab shows the latest detections plus a Trending list, and you'll receive browser notifications when new community scams spike.

## File Layout

```
extension/
├── manifest.json
├── assets/
│   └── icon-*.png
└── src/
    ├── background.js   # Service worker: scans tabs, maintains alerts and badge
    ├── popup.html      # UI with Home / Alerts / Dashboard tabs
    ├── popup.css
    └── popup.js
```
