# 💧 NeerSetu — WaterBridge

**Autonomous Multi-Agent Canal Dispatcher and Conflict Resolver**

[![CI](https://github.com/paramesh502/neersetu/actions/workflows/ci.yml/badge.svg)](https://github.com/paramesh502/neersetu/actions/workflows/ci.yml)

---

## What Is NeerSetu?

NeerSetu (Hindi: *Neer* = Water, *Setu* = Bridge) is a prototype irrigation coordinator for a shared canal. When a farmer sends an emergency request, a chain of agents scores how disadvantaged they are, picks an upstream farmer to swap slots with, works out how many hours that farmer is owed in return, and records the swap as a water credit.

It is a **demo on seeded data** (6 farmers on one canal). Consent is simulated, notifications are generated but not sent, and there is no authentication. See [Status and limitations](#status-and-limitations).

### Core Innovations

| Feature | Description |
|---|---|
| **Flow-aware fairness** | Hours ≠ usable water. Downstream farmers receive η-adjusted compensation |
| **Agentic negotiation** | 6-agent LangGraph pipeline: Intake → Fairness → Negotiation → Consent → Ledger → Dispatcher |
| **Water credits** | Every accepted swap issues a credit the yielding farmer can redeem for future hours |
| **Multi-channel messages** | Generates chat, SMS (≤160 chars), IVR script and printable-schedule text (not sent anywhere) |
| **Explainable scoring** | Every decision includes the per-component FWOS breakdown |
| **Audit log** | Every ledger action is logged; the API has no routes to edit or delete entries |

---

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    NeerSetu System                       │
│                                                         │
│  Frontend (Next.js 15)     Backend (FastAPI)            │
│  ┌──────────────────┐      ┌──────────────────────┐    │
│  │ Dashboard        │◄────►│ /dashboard           │    │
│  │ Farmers          │      │ /farmers             │    │
│  │ Emergency Req.   │      │ /emergency/process   │    │
│  │ Agent Workflow   │      │ /negotiations        │    │
│  │ Canal Simulation │      │ /credits             │    │
│  │ Water Credits    │      │ /audit               │    │
│  └──────────────────┘      └────────┬─────────────┘    │
│                                     │                    │
│                             LangGraph Pipeline           │
│                    ┌────────────────▼──────────────┐    │
│                    │  1. Intake Agent               │    │
│                    │  2. Flow & Fairness Agent      │    │
│                    │  3. Negotiation Agent          │    │
│                    │  4. Consent Agent              │    │
│                    │  5. Ledger Agent               │    │
│                    │  6. Dispatcher Agent           │    │
│                    └───────────────────────────────┘    │
└─────────────────────────────────────────────────────────┘
```

---

## Fairness Formula

```
FWOS = Downstream Penalty (30)
     + Efficiency Deficit (20)
     + Historical Deficit (25)
     + Missed Turns (15)
     + Crop Urgency (10)
     ──────────────────────────
     Max = 100
```

**Compensation Formula:**
```
Compensated Hours = Yielded Hours × (Yielding η / Receiving η)

Example:
  Yielded = 2 hrs, η_yielding = 1.0, η_receiving = 0.65
  Compensation = 2 × (1.0 / 0.65) = 3.08 hrs
```

---

## Demo Scenario

Seeded farmers (6 plots, upstream → downstream):

| Plot | Farmer | Crop | η |
|------|--------|------|---|
| Plot-1 | Arjun Patil | Wheat | 1.00 |
| Plot-2 | Bharat Sharma | Rice | 0.95 |
| Plot-3 | Chandrakant Desai | Cotton | 0.88 |
| Plot-4 | Dinesh Kumar | Maize | 0.80 |
| Plot-5 | Eknath Jadhav | Vegetables | 0.72 |
| Plot-6 | Farukh Mirza | Sugarcane | 0.65 |

**Run it:** on the **Emergency Request** page pick **F006 (Farukh Mirza)**, paste
`My sugarcane is drying. I need 3 hours of water today urgently.` and click **Run Pipeline**.

Without an LLM key the pipeline is deterministic and produces (this exact run is a test in `backend/tests/test_pipeline_api.py`):

1. **Intake:** crop Sugarcane, urgency *critical* ("drying"), 3 hours.
2. **Fairness:** FWOS **68.5** = downstream 30 + efficiency 7 + history 12.5 + missed turns 9 + urgency 10.
3. **Negotiation:** the nearest upstream farmer with a scheduled slot, **Eknath Jadhav (Plot-5)**, yields 3 hrs (swaps are capped at 3) and is owed 3 × (0.72 / 0.65) = **3.32 hrs**.
4. **Consent (simulated):** accepted, because urgency is critical.
5. **Ledger:** writes credit `CR-XXXXXXXX`, a negotiation record, the swapped slot and two audit entries.
6. **Dispatcher:** generates chat, SMS, IVR and printable-schedule text.

A request from **F001** (head of the canal) finds nobody upstream: it is recorded as *rejected*, no credit is issued, and the messages say no swap was arranged.

---

## Quick Start

### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Optional: add a Groq API key (free at console.groq.com). Works without one.
cp .env.example .env

# Start server (auto-seeds DB on first run)
uvicorn main:app --reload --port 8000
```

API docs: http://localhost:8000/docs

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Copy env file
cp .env.local.example .env.local

# Start dev server
npm run dev
```

App: http://localhost:3000

### Docker (full stack)

```bash
cd docker

# Optional Groq API key
export GROQ_API_KEY=gsk_...

# Build and start
docker-compose up --build
```

- Frontend: http://localhost:3000
- Backend: http://localhost:8000
- API Docs: http://localhost:8000/docs

---

## Pages

| Page | Route | Description |
|------|-------|-------------|
| Dashboard | `/dashboard` | Live schedule, FWOS scores, canal flow chart |
| Farmers | `/farmers` | All 6 farmer profiles with FWOS breakdown |
| Emergency Request | `/emergency` | Submit natural-language request, run 6-agent pipeline |
| Agent Negotiation | `/negotiation` | View past negotiations with full agent decision trace |
| Canal Simulation | `/canal` | Animated canal with flow efficiency visualisation |
| Water Credits | `/credits` | Credit ledger + audit log |

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | Next.js 15, React 19, TypeScript, Tailwind CSS |
| Backend | FastAPI, Python 3.12 |
| Database | SQLite (via SQLModel) |
| AI Pipeline | LangGraph + LangChain |
| LLM | `openai/gpt-oss-120b` on Groq via `langchain-groq` (rule-based fallback without a key) |
| Charts | Recharts |
| Deployment | Docker + Docker Compose |

---

## Without an LLM Key

NeerSetu works fully without an API key using deterministic rule-based logic:
- Intake Agent: keyword extraction
- Fairness Agent: formula computation (no LLM needed)
- Negotiation Agent: template-based proposal
- Consent Agent: rule-based: accept if FWOS ≥ 70 or urgency is critical, or FWOS ≥ 50 with compensation > hours yielded; otherwise reject
- Dispatcher Agent: template notifications

Add `GROQ_API_KEY` to `backend/.env` to let the LLM extract request details, write the proposal text and role-play the yielding farmer's consent. Unparseable LLM output falls back to the rules.

---

## Tests

```bash
cd backend && pip install -r requirements-dev.txt && pytest
```

21 tests, no network or LLM needed: every FWOS component and its 0–100 bounds, the compensation formula, intake keyword extraction, the consent rules, and the full pipeline over HTTP against a temporary SQLite database (the demo run above, the no-swap case, input limits, double redemption). CI runs them plus a frontend type-check and production build.

---

## Status and limitations

- **Prototype on seeded data.** One canal, six farmers, generated schedules. Not tested with real farmers or canal data.
- **Consent is simulated.** No farmer is contacted. An LLM (or the rule above) decides on the yielding farmer's behalf. A real system would wait for their SMS/IVR reply.
- **Messages are not sent.** The SMS, IVR and chat texts are returned by the API and shown in the UI only.
- **No authentication.** Anyone who can reach the API can submit requests or redeem credits. Add auth before exposing it.
- **Audit log is append-only by convention.** No API route edits or deletes it, but the database does not enforce it.
- The Docker files were corrected in this revision but have not been run end to end.

---

## Project Structure

```
neersetu/
├── backend/
│   ├── agents/          # LangGraph 6-agent pipeline
│   │   ├── state.py
│   │   ├── intake_agent.py
│   │   ├── fairness_agent.py
│   │   ├── negotiation_agent.py
│   │   ├── consent_agent.py
│   │   ├── ledger_agent.py
│   │   ├── dispatcher_agent.py
│   │   └── pipeline.py
│   ├── api/             # FastAPI route handlers
│   ├── db/              # Database + seed data
│   ├── models/          # SQLModel schemas
│   └── main.py
├── frontend/
│   └── src/
│       ├── app/         # Next.js 15 App Router pages
│       ├── components/  # Layout, charts, UI
│       ├── lib/         # API client, utils, fairness
│       └── types/       # TypeScript interfaces
└── docker/              # Dockerfiles + compose
```

---

*Built with ❤️ by ThinkByte*
