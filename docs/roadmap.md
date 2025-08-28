# Roadmap & Timeframes

## Phase 0 — Discovery & Feasibility (2–3 weeks)
- Validate core user journeys with clickable prototypes
- Risk spike: WebRTC + low-latency agent loop
- Draft data model & privacy impact assessment

## Phase 1 — MVP (8–12 weeks)
- Realtime interview room (audio, code editor, basic whiteboard)
- Agentic interviewer (questioning + hints) using hosted LLMs
- Basic assessment: correctness, structure, communication (rule-based + light ML)
- Reports and recommendations
- Docker-compose dev, single-region cloud deploy (manual scale)
- Payments & auth (basic)

## Phase 2 — Beta (12–20 weeks post-MVP)
- Company-style simulators (Google SRE, AWS, etc.)
- Scenario Engine for on-call/incident simulations
- Speech-to-text & TTS pipeline hardening
- Vector semantic memory & personalization
- Initial mobile companion app
- CI/CD hardening, IaC, observability, SLOs

## Phase 3 — Enterprise (6–9 months post-Beta)
- Multi-tenant, SOC2-ready posture
- Custom fine-tuned models for scoring
- Panel interviews with multiple personas
- Market intelligence dashboards
- Integrations (ATS, Zoom/Teams, LMS)
- Multi-region HA and DR

> See `docs/personas.md` for AI persona ideas and `docs/data_privacy.md` for compliance scaffolding.
