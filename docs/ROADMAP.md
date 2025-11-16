# CommunityShield Product Roadmap

This roadmap guides CommunityShield from concept to national footprint. Each phase lists ownership focus, key tasks, deliverables, success signals, and known risks so the team can execute and measure progress.

## Timeline Overview

| Phase | Calendar Window | Core Objective |
| --- | --- | --- |
| 1. Foundation & MVP | Weeks 1–2 | Deliver a working Chrome extension plus FastAPI backend that blocks top UK scams. |
| 2. Community Reporting | Weeks 3–4 | Turn CommunityShield into a network where users report and validate new threats. |
| 3. Local Deals & Monetization | Weeks 4–6 | Launch a trusted deals tab and onboard initial business sponsors. |
| 4. Pro Features | Weeks 6–8 | Introduce paid tier with AI deep scans, parental modes, and business insights. |
| 5. Stability & Store Launch | Weeks 8–10 | Harden, certify, and publish to major extension stores with marketing assets. |
| 6. Growth & Expansion | Weeks 10–12+ | Scale partnerships, launch mobile companion, and personalize protection. |

---

## Phase 1 – Foundation & MVP (Weeks 1–2)
**Goal:** Release a basic, reliable security extension focused on UK threats.

**Key Tasks**
- Build Chrome extension UI with Home, Alerts, and Dashboard tabs plus badge indicator.
- Implement real-time URL scanner (heuristics + API checks) and HMRC/Royal Mail/bank blacklist ingestion.
- Create FastAPI backend for URL validation, telemetry, and badge scoring.
- Display `Safe / Caution / Dangerous` status and log every decision for QA.

**Deliverables**
1. Extension installable via developer mode with auto-update scripts.
2. FastAPI service deployed to staging with automated schema tests.
3. Shared threat test suite covering phishing/malware cases.

**Success Metrics**
- ≥90% detection on curated threat set, <200 ms API latency, <1% UI crash rate.

**Risks & Mitigations**
- *Threat feed freshness:* nightly cron with manual override.
- *Privacy concerns:* anonymize telemetry by default and document consent in onboarding.

---

## Phase 2 – Community Reporting (Weeks 3–4)
**Goal:** Enable users to report and moderators to triage scams quickly.

**Key Tasks**
- Add "Report Scam" flow with optional evidence and contact info opt-in.
- Build moderation dashboard (role-based auth, review queue, audit trail).
- Launch crowdsourced threat DB combining community reports with verified entries.
- Push notifications for trending UK scams using service workers.

**Deliverables**
1. Reporting UI with abuse protection (rate limits, captcha fallback).
2. Moderator backlog SLA playbook (<24 h for high risk).
3. Alert feed surfaced inside extension and via email digest.

**Success Metrics**
- ≥100 pilot reports, <5% false positives, 90% notifications opened within 12 h.

**Risks & Mitigations**
- *Spam/abuse:* scoring and throttling per user signature.
- *Moderator load:* rota scheduling + bulk-review tooling.

---

## Phase 3 – Local Deals & Monetization (Weeks 4–6)
**Goal:** Generate first revenue while keeping user trust intact.

**Key Tasks**
- Add "Local Deals & Trusted Shops" tab with clear sponsored labels.
- Business onboarding page (KYC, offer submission, contract e-sign).
- Analytics pipeline for impressions, clicks, redemptions.
- Secure 5–10 launch partners (banks, delivery firms, local retailers).

**Deliverables**
1. CMS or admin panel for deal management.
2. Reporting dashboards (daily revenue, CTR, redemption funnel).
3. Public-facing trust charter explaining sponsorship policies.

**Success Metrics**
- £1k monthly recurring sponsorship commitments.
- ≥20% CTR on featured deals, user satisfaction ≥4/5 in in-app survey.

**Risks & Mitigations**
- *Trust erosion:* enforce manual QA, allow quick opt-out toggle for users.
- *Sales bottleneck:* dedicate BD owner and pre-approved contract templates.

---

## Phase 4 – Pro Features (Weeks 6–8)
**Goal:** Ship a freemium offering with compelling premium capabilities.

**Key Tasks**
- AI-based Deep Page Scan detecting fake login patterns and malicious DOM signals.
- Parental/Youth Mode blocking harmful categories with educational explanations.
- Business dashboard summarizing safety reports and customer alerts.
- Stripe billing integration (£2.99/mo) with upgrade/downgrade flows and receipts.
- Premium settings management (device sync, notification preferences).

**Deliverables**
1. Premium paywall surfaces inside extension and marketing site.
2. Model evaluation suite + human-in-the-loop review pipeline.
3. Business insights PDF/email export.

**Success Metrics**
- ≥5% conversion from free → Pro in beta cohort.
- >95% payment success, churn <3% monthly.

**Risks & Mitigations**
- *Model precision:* maintain dataset refresh and fallback heuristics.
- *Regulatory (PCI/GDPR):* isolate billing iframe, complete DPIA.

---

## Phase 5 – Stability, Compliance & Store Launch (Weeks 8–10)
**Goal:** Polish the product for public release and multi-store approval.

**Key Tasks**
- Code audits, permission minimization, performance profiling.
- GDPR compliance review, DPIA updates, privacy policy polishing.
- Accessibility fixes (keyboard nav, screen reader labels), UI consistency work.
- Submission packages for Chrome Web Store, Edge Add-ons, Firefox Add-ons.
- Marketing assets: landing page, screenshots, promo video, press kit.

**Deliverables**
1. Release candidate build + automated regression suite.
2. Compliance checklist (permissions doc, data-retention policy, vendor contracts).
3. Marketing site with waitlist capture and analytics.

**Success Metrics**
- Store approval on first submission, Core Web Vitals "Good" across tabs, <5 P1 bugs post-launch.

**Risks & Mitigations**
- *Store rejection:* pre-submit review with Chrome checklist, minimize optional permissions.
- *GDPR gaps:* engage external counsel for final audit.

---

## Phase 6 – Growth & Expansion (Weeks 10–12+)
**Goal:** Scale reach across the UK and extend platform surface area.

**Key Tasks**
- Partnerships with universities, schools, charities for bulk deployments and education.
- Collaborate with Action Fraud / UK cybercrime orgs for awareness content.
- Expand local deals to city-based targeting with geo-fenced campaigns.
- Build companion mobile app (notifications, scam feed, parental alerts).
- Analytics-based recommendation engine for proactive safety tips.

**Deliverables**
1. Partnership toolkit (slide deck, onboarding docs, deployment script).
2. Mobile MVP (React Native/Flutter) with push messaging and shared auth token.
3. Recommendation service API feeding personalized insights into extension/app.

**Success Metrics**
- 10k monthly active users, ≥3 institutional partners, mobile waitlist ≥1k.
- Engagement uplift: +25% daily active sessions via recommendations.

**Risks & Mitigations**
- *Resource split:* dedicate growth squad, reuse core services for mobile.
- *Data quality for AI recs:* instrument feedback loop + human review for false tips.

---

## Execution Cadence & Governance
- **Sprint Rhythm:** 1-week sprints with Monday planning, Wednesday demo check-ins, Friday review/retro.
- **KPIs Monitored Weekly:** Active users, detection accuracy, report SLA, revenue, churn.
- **Decision Forums:** Phase gates require PM, Tech Lead, Compliance, and Partnerships sign-off.
- **Tooling:** Linear/Jira for tracking, Notion for playbooks, Looker/Metabase for analytics.

Keep this roadmap under version control; update after each phase retrospective to reflect reality.
