# AI-First CRM — HCP Module (Log Interaction Screen)

A split-screen CRM module for pharma field reps: an **Interaction Details form** on the left and an **AI Assistant chat** on the right. The form is never filled manually — a **LangGraph agent** powered by a **Groq-hosted LLM** extracts details from natural language and drives the form through **6 tools** (assignment minimum: 5). A structured-form path also exists: the form has its own Save button, satisfying the "either a structured form or a conversational chat interface" requirement.

## Architecture

```
┌─────────────────────────────┐         ┌──────────────────────────────────┐
│  React 19 + Redux Toolkit   │  HTTP   │        FastAPI (Python)          │
│                             │ ──────► │  POST /api/chat                  │
│  Left: Interaction form     │         │        │                         │
│  Right: AI assistant chat   │ ◄────── │        ▼                         │
│  (form state in Redux)      │  JSON   │  LangGraph agent (StateGraph)    │
└─────────────────────────────┘         │   START → agent ⇄ tools → END    │
                                        │        │            │            │
                                        │   Groq LLM      5 @tool funcs    │
                                        │  (gpt-oss-120b)     │            │
                                        │                     ▼            │
                                        │        PostgreSQL (Docker)       │
                                        └──────────────────────────────────┘
```

**Flow:** user types a message → LangGraph agent (LLM) decides which tool to call → the tool writes to PostgreSQL → the API returns the AI's reply **plus the fresh form state** → Redux updates → the left form fills/edits itself, with changed fields flashing yellow.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 19, Redux Toolkit 2, Vite |
| Backend | Python, FastAPI, SQLAlchemy |
| AI agent framework | **LangGraph** (StateGraph + ToolNode + conditional edges) |
| LLM | Groq — `openai/gpt-oss-120b` (configurable via `.env`) |
| Database | PostgreSQL 16 (Docker) |
| Font | Google Inter |

### Note on the LLM choice

The assignment specifies `gemma2-9b-it` on Groq. That model was **deprecated by Groq and shut down on 2025-10-08**, so no submission can use it. This project therefore defaults to the document's suggested alternative **`llama-3.3-70b-versatile`**. Since that model is itself scheduled for shutdown on 2026-08-16, the model is a single line in `backend/.env` (`GROQ_MODEL`) — Groq's recommended replacement **`openai/gpt-oss-120b`** has also been tested and can be swapped in instantly.

## The 6 LangGraph tools (assignment minimum: 5)

All tools live in [`backend/app/agent/tools.py`](backend/app/agent/tools.py); the graph that wires them to the LLM is [`backend/app/agent/graph.py`](backend/app/agent/graph.py). The LLM decides which tool to call from the tool docstrings — no keyword matching or hard-coded routing anywhere.

| # | Tool | What it does | Example prompt |
|---|---|---|---|
| 1 | `log_interaction` | Extracts entities from a free-text description and creates a new interaction (fills the form) | "Today I met Dr. Smith and discussed Product X efficacy. Sentiment was positive and I shared the brochures." |
| 2 | `edit_interaction` | Updates **only** the fields the user corrects, everything else untouched | "Sorry, the name was actually Dr. John and the sentiment was negative." |
| 3 | `get_hcp_history` | Reads past interactions with an HCP from PostgreSQL and summarises them | "When did I last meet Dr. John?" |
| 4 | `schedule_followup` | Creates a follow-up task with an LLM-computed due date, linked to the interaction | "Schedule a follow-up meeting with Dr. John in 2 weeks." |
| 5 | `suggest_followup_actions` | Uses the LLM *inside the tool* to generate 3 context-aware next steps, shown under "AI Suggested Follow-ups" | "Suggest follow-up actions for this interaction." |
| 6 | `save_form` | Persists the form exactly as shown on screen (the frontend sends the live form snapshot with every chat message, so manual edits are never lost) | "Save this form." |

### Role of the LangGraph agent

The LangGraph agent is the single brain managing all HCP interactions: every chat message flows through a `StateGraph` where the LLM interprets the rep's intent, selects one of the 6 tools (based purely on tool docstrings — no keyword matching), executes it against PostgreSQL, and loops until the task is complete. It replaces all hard-coded form logic with LLM-driven decisions: creating records, surgical field edits, history lookups, follow-up scheduling, generating suggestions, and saving on-screen form state.

## Getting started

### Prerequisites

- Python 3.11+, Node.js 20.19+, Docker Desktop
- A free Groq API key from [console.groq.com](https://console.groq.com) (API Keys → Create)

### 1. Database

```bash
docker compose up -d
```

### 2. Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows (source venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
copy .env.example .env         # then paste your GROQ_API_KEY into .env
python -m uvicorn app.main:app --reload --port 8000
```

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173** — type into the chat on the right and watch the form on the left fill itself.

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| POST | `/api/chat` | Run the LangGraph agent on a user message; returns `{reply, interaction, tools_used}` |
| GET | `/api/interactions/latest` | Latest interaction (form state on page load) |
| GET | `/api/interactions` | List interactions |
| GET | `/api/interactions/{id}` | Single interaction |
| POST | `/api/interactions` | Create from the form's Save button |
| PUT | `/api/interactions/{id}` | Update from the form's Save button |
| GET | `/api/followups` | List scheduled follow-ups |
| GET | `/health` | Health check |

## Project structure

```
├── docker-compose.yml            # PostgreSQL 16
├── backend/
│   ├── requirements.txt
│   ├── .env.example              # GROQ_API_KEY, GROQ_MODEL, DATABASE_URL
│   └── app/
│       ├── main.py               # FastAPI app, CORS, startup table creation
│       ├── config.py             # env settings
│       ├── database.py           # SQLAlchemy engine/session
│       ├── models.py             # Interaction + FollowUp tables
│       ├── schemas.py            # Pydantic request models
│       ├── agent/
│       │   ├── llm.py            # ChatGroq factory
│       │   ├── tools.py          # ★ the 6 LangGraph tools
│       │   └── graph.py          # ★ StateGraph: agent ⇄ tools loop + system prompt
│       └── routes/
│           ├── chat.py           # ★ POST /api/chat — runs the agent
│           └── interactions.py   # REST endpoints
└── frontend/
    └── src/
        ├── App.jsx               # split-screen layout
        ├── api.js                # fetch helpers
        ├── store/
        │   ├── store.js          # Redux store
        │   ├── chatSlice.js      # messages + sendMessage thunk
        │   └── interactionSlice.js  # form state; listens to chat responses
        └── components/
            ├── InteractionForm.jsx  # left panel (form)
            └── ChatPanel.jsx        # right panel (AI assistant)
```
