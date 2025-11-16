# CommunityShield Moderation Guide

Phase 2 introduces community scam reporting. Use this guide to triage submissions until the dedicated dashboard ships.

## API Quick Reference

| Endpoint | Method | Description |
| --- | --- | --- |
| `/reports` | POST | Submit a report from the extension/app. Payload includes URL, description, optional email/evidence, tags. |
| `/reports?status=pending` | GET | List reports filtered by status (`pending`, `approved`, `rejected`). Defaults to all. |
| `/reports/{id}` | PATCH | Update a report's status and moderator notes. |
| `/alerts/trending` | GET | Returns the most reported domains (approved only) for the extension's Trending section. |

## Workflow

1. **Review pending reports**
   ```bash
   curl -s http://localhost:8000/reports?status=pending | jq
   ```
2. **Verify the URL manually** using internal tools.
3. **Update status** (`approved` or `rejected`) with notes:
   ```bash
   curl -X PATCH http://localhost:8000/reports/<id> \
        -H "Content-Type: application/json" \
        -d '{"status": "approved", "moderator_notes": "Confirmed fake login"}'
   ```
4. **Monitor trending alerts** via `/alerts/trending` to ensure high-signal scams reach end users.

Approved reports fuel the Trending list in the extension and future community threat feeds, so keep SLA <24h for high-risk submissions.
