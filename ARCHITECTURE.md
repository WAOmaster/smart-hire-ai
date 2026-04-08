# SmartHire AI — System Architecture & Build Plan

## Project Name: SmartHire AI
**Tagline:** Skill-First, Transparent Multi-Agent Recruitment System

## Problem Statement
Recruitment is broken: resumes are unreliable (GenAI-inflated), AI screening is opaque (candidates don't trust it), and recruiters juggle 5+ disconnected tools. No existing solution combines skill-based assessment with full decision transparency in a unified multi-agent pipeline.

## Solution
A multi-agent AI system built on **Google ADK** where specialized agents collaborate to screen candidates based on actual skills (not just resumes), provide transparent audit trails for every decision, and automate the full hiring workflow — from resume upload to interview scheduling.

---

## Architecture Overview

```
┌──────────────────────────────────────────────────────────────────┐
│                     SmartHire AI — Cloud Run                     │
│                    FastAPI REST API Server                        │
├──────────────────────────────────────────────────────────────────┤
│                                                                  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │              COORDINATOR AGENT (Google ADK)                │  │
│  │         Gemini 2.0 Flash — Orchestration Brain            │  │
│  │                                                            │  │
│  │  Responsibilities:                                         │  │
│  │  • Route candidates through pipeline stages                │  │
│  │  • Delegate tasks to sub-agents                            │  │
│  │  • Aggregate results & make advancement decisions          │  │
│  │  • Maintain audit trail for every decision                 │  │
│  └────┬──────────┬──────────┬──────────┬─────────────────────┘  │
│       │          │          │          │                         │
│  ┌────▼────┐ ┌───▼────┐ ┌──▼───┐ ┌───▼──────┐ ┌────────────┐  │
│  │SCREENER │ │ASSESSOR│ │SCHED-│ │COMMUNI-  │ │  BIAS      │  │
│  │ AGENT   │ │ AGENT  │ │ULER  │ │CATOR     │ │  AUDITOR   │  │
│  │         │ │        │ │AGENT │ │AGENT     │ │  AGENT     │  │
│  └────┬────┘ └───┬────┘ └──┬───┘ └───┬──────┘ └─────┬──────┘  │
│       │          │          │         │               │         │
│  ┌────▼────┐ ┌───▼────┐ ┌──▼────┐ ┌──▼──────┐ ┌─────▼──────┐ │
│  │Gemini   │ │Gemini  │ │Google │ │Gmail    │ │Gemini      │ │
│  │API      │ │API     │ │Calendar│ │API     │ │API         │ │
│  │(Parse)  │ │(Eval)  │ │API    │ │(Send)  │ │(Audit)     │ │
│  └─────────┘ └────────┘ └───────┘ └────────┘ └────────────┘  │
│                                                                  │
│  ┌────────────────────────────────────────────────────────────┐  │
│  │                  Firestore Database                        │  │
│  │  Collections:                                              │  │
│  │  • candidates — profile, parsed resume, status             │  │
│  │  • jobs — job descriptions, requirements, skills           │  │
│  │  • evaluations — scores, reasoning, audit trail            │  │
│  │  • assessments — skill test results, transparency logs     │  │
│  │  • interviews — scheduled slots, feedback                  │  │
│  └────────────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────────┘
```

---

## Agent Breakdown

### 1. Coordinator Agent (Primary)
- **Role:** Orchestrates the full pipeline
- **Tech:** Google ADK `SequentialAgent` wrapping sub-agents
- **Input:** Job posting + candidate resumes
- **Output:** Pipeline decisions with audit trail

### 2. Screener Agent (Sub-agent)
- **Role:** Parse resumes, extract structured data, initial fit scoring
- **Tech:** Gemini 2.0 Flash with structured JSON output
- **MCP Tool:** `resume_parser` — extracts skills, experience, education
- **Wow Factor:** Flags resume inconsistencies (e.g., "claims 10yr Python but graduated 2 years ago")

### 3. Assessor Agent (Sub-agent) — KEY DIFFERENTIATOR
- **Role:** Generate dynamic skill assessments tailored to the role
- **Tech:** Gemini 2.0 Flash
- **MCP Tool:** `skill_assessor` — creates + evaluates custom challenges
- **Wow Factor:**
  - Generates role-specific coding challenges, case studies, or problem-solving tasks
  - Evaluates responses with detailed scoring + reasoning
  - Transparent: candidate sees exactly what was assessed and why they scored what they did

### 4. Scheduler Agent (Sub-agent)
- **Role:** Find available interview slots, create calendar events
- **Tech:** Google Calendar API via MCP
- **MCP Tool:** `calendar_manager` — check availability, create events

### 5. Communicator Agent (Sub-agent)
- **Role:** Draft and send personalized emails to candidates
- **Tech:** Gmail API via MCP
- **MCP Tool:** `email_sender` — compose, personalize, send

### 6. Bias Auditor Agent (Sub-agent) — WOW FACTOR
- **Role:** Review every pipeline decision for potential bias
- **Tech:** Gemini 2.0 Flash
- **MCP Tool:** `bias_checker` — analyzes decisions for fairness
- **Wow Factor:** Proactive bias flags (e.g., "3 candidates from same university advanced — check for affinity bias")

---

## API Endpoints

```
POST   /api/jobs                    — Create job posting
GET    /api/jobs/{id}               — Get job details

POST   /api/candidates              — Upload resume (triggers pipeline)
GET    /api/candidates/{id}         — Get candidate status + audit trail
GET    /api/candidates/{id}/audit   — Full transparency report

POST   /api/pipeline/run            — Trigger full pipeline for a job
GET    /api/pipeline/{job_id}/status — Pipeline progress

GET    /api/assessments/{id}        — Get skill assessment details
POST   /api/assessments/{id}/submit — Submit assessment response

GET    /api/dashboard               — Overview metrics
```

---

## Data Models (Firestore)

### Candidate
```json
{
  "id": "auto",
  "name": "string",
  "email": "string",
  "resume_url": "string",
  "parsed_resume": {
    "skills": ["Python", "FastAPI", "GCP"],
    "experience_years": 5,
    "education": [{"degree": "BSc CS", "university": "MIT", "year": 2019}],
    "inconsistencies": ["Claims 8yr React but graduated 2021"]
  },
  "pipeline_stage": "screened | assessed | scheduled | offered | rejected",
  "scores": {
    "screening": 85,
    "assessment": 72,
    "overall": 78
  },
  "audit_trail": [
    {"agent": "screener", "action": "parsed_resume", "reasoning": "...", "timestamp": "..."},
    {"agent": "assessor", "action": "skill_test_generated", "reasoning": "...", "timestamp": "..."},
    {"agent": "bias_auditor", "action": "no_bias_detected", "details": "...", "timestamp": "..."}
  ],
  "created_at": "timestamp"
}
```

### Job
```json
{
  "id": "auto",
  "title": "Senior Backend Engineer",
  "description": "string",
  "required_skills": ["Python", "GCP", "FastAPI"],
  "nice_to_have": ["Kubernetes", "Terraform"],
  "experience_min": 3,
  "assessment_type": "coding_challenge",
  "interviewer_email": "hiring-manager@company.com"
}
```

### Evaluation (Audit Trail)
```json
{
  "candidate_id": "ref",
  "job_id": "ref",
  "agent": "screener | assessor | bias_auditor",
  "decision": "advance | hold | reject",
  "score": 85,
  "reasoning": "Candidate demonstrates strong Python skills with 5 years experience. Resume consistency check passed. Skills align with 4/5 required skills.",
  "bias_check": {
    "passed": true,
    "flags": [],
    "details": "No demographic indicators used in scoring"
  },
  "timestamp": "2026-04-07T10:30:00Z"
}
```

---

## Tech Stack

| Layer | Technology | Why |
|-------|-----------|-----|
| **Agent Framework** | Google ADK (Python) | Native multi-agent + MCP support, under 100 lines |
| **LLM** | Gemini 2.0 Flash | Fast, structured output, multimodal (resume PDFs) |
| **API Server** | FastAPI (Python) | Async, auto-docs, fast to build |
| **Database** | Firestore | Schemaless, real-time, zero setup |
| **Calendar** | Google Calendar API | Native Google ecosystem |
| **Email** | Gmail API | Native Google ecosystem |
| **Deployment** | Cloud Run | Serverless, auto-scale, Docker-based |
| **Auth** | Google OAuth 2.0 | For Calendar/Gmail API access |

---

## 1-Day Build Schedule (Solo)

### Phase 1: Foundation (0-2 hours)
- [ ] Project setup: FastAPI + Google ADK + Firestore
- [ ] Google OAuth setup (Calendar + Gmail scopes)
- [ ] Firestore collections + basic CRUD
- [ ] Basic API endpoints (jobs, candidates)

### Phase 2: Core Agents (2-5 hours)
- [ ] Screener Agent: Resume parsing with Gemini structured output
- [ ] Assessor Agent: Dynamic skill test generation + evaluation
- [ ] Coordinator Agent: Pipeline orchestration via ADK
- [ ] Wire agents together with Firestore state management

### Phase 3: Integrations (5-7 hours)
- [ ] Scheduler Agent: Calendar API — check availability + create events
- [ ] Communicator Agent: Gmail API — send interview invites
- [ ] Bias Auditor Agent: Review pipeline decisions for fairness
- [ ] MCP tool wrappers for all integrations

### Phase 4: Demo & Deploy (7-9 hours)
- [ ] Simple frontend (Streamlit or React) for demo flow
- [ ] Dockerize + deploy to Cloud Run
- [ ] Record demo video showing full pipeline
- [ ] Write submission README

### Phase 5: Polish (9-10 hours)
- [ ] Transparency dashboard: show audit trail visually
- [ ] Edge case handling + error states
- [ ] Final testing with sample resumes

---

## Demo Script (2-min pitch)

1. **Problem** (15s): "Resumes are unreliable. AI hiring is a black box. Candidates don't trust it."
2. **Upload** (15s): Drop 5 sample resumes for a "Senior Backend Engineer" role
3. **Screening** (20s): Watch Screener Agent parse & rank — show inconsistency detection
4. **Assessment** (30s): Show dynamically generated coding challenge tailored to the role
5. **Transparency** (20s): Click a candidate → see full audit trail with reasoning for every decision
6. **Bias Check** (10s): Show Bias Auditor flagging a potential pattern
7. **Schedule** (10s): Auto-scheduled interview appears on Google Calendar + Gmail invite sent
8. **Closing** (15s): "SmartHire: Skill-first hiring, fully transparent, powered by Google AI"

---

## Key Differentiators for Judges

1. **Skill-First, Not Resume-First** — Generates real assessments, doesn't just parse keywords
2. **Full Transparency** — Every decision has an audit trail (candidate can see WHY)
3. **Bias Detection** — Proactive fairness monitoring (not an afterthought)
4. **True Multi-Agent** — 5 specialized agents coordinated by ADK (not just "LLM with tools")
5. **Production-Ready Architecture** — MCP integrations, Firestore, Cloud Run deployment
6. **Google Ecosystem Native** — ADK + Gemini + Calendar + Gmail + Firestore + Cloud Run

---

## Project Structure

```
smarthire-ai/
├── main.py                     # FastAPI app entry point
├── agents/
│   ├── coordinator.py          # ADK coordinator agent
│   ├── screener.py             # Resume parsing agent
│   ├── assessor.py             # Skill assessment agent
│   ├── scheduler.py            # Calendar scheduling agent
│   ├── communicator.py         # Email communication agent
│   └── bias_auditor.py         # Bias detection agent
├── tools/
│   ├── resume_parser.py        # MCP tool: parse resumes via Gemini
│   ├── skill_assessor.py       # MCP tool: generate/evaluate assessments
│   ├── calendar_manager.py     # MCP tool: Google Calendar operations
│   ├── email_sender.py         # MCP tool: Gmail operations
│   └── bias_checker.py         # MCP tool: bias analysis
├── models/
│   ├── candidate.py            # Candidate data model
│   ├── job.py                  # Job posting model
│   └── evaluation.py           # Evaluation/audit model
├── db/
│   └── firestore.py            # Firestore client + operations
├── config/
│   └── settings.py             # Environment config
├── frontend/
│   └── app.py                  # Streamlit demo UI (optional)
├── Dockerfile
├── requirements.txt
├── .env.example
└── README.md
```
