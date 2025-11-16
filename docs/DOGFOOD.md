# CommunityShield Dogfooding Guide

Use this checklist while browsing to capture real-world URLs for tuning the Phase 1 heuristic scanner.

## 1. Install From Main Branch
- Pull latest `main` and rebuild the backend container or run the FastAPI server locally.
- Load the Chrome extension via `chrome://extensions` → **Load unpacked** → `extension/`.
- Confirm the badge reads `OK` on trusted sites and flips to `X` on known blacklist domains (see `backend/app/data/uk_blacklist.json`).

## 2. Confirm API Target
The extension calls `http://localhost:8000` during development. If you deploy the backend elsewhere, open the service worker console and run:

```
chrome.storage.sync.set({ apiBaseUrl: "https://staging.communityshield.uk" })
```

Then reload the extension.

## 3. Capture URLs & Signals
While browsing everyday sites:

- When the badge shows `!` or `X`, open the popup → **Alerts** tab to view reasons.
- Use the **Report** tab (new in Phase 2) to submit suspicious URLs directly, including optional notes and evidence. The backend stores these immediately in the moderation queue.
- Record the URL, verdict, and reasons in the shared "Dogfood Findings" sheet.
- If you spot a scam site that stayed `Safe`, submit through the Report tab *and* copy the URL to the sheet for prioritization.

Recommended fields per entry:

| Field | Description |
| --- | --- |
| Date | Local date/time of detection |
| URL | Full page URL |
| Verdict | Safe / Caution / Danger |
| Expected Verdict | What it should be |
| Notes | Why it's wrong/right |

## 4. Feedback Loop
- Daily: triage the sheet and `/reports?status=pending`, update statuses via the moderation API, and add new domains/keywords/tests as needed.
- Twice a week: deploy updated backend builds and notify testers. Highlight newly approved reports so the Trending section stays fresh.
