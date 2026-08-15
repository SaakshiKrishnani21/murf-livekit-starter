# Saathi — A Voice Learning Companion

Built for Murf's **Voice for Bharat Challenge 2026** (Learning & Literacy track). Saathi is a voice agent you can talk to in English, Hindi, Marathi, or a natural code-mixed blend of all three — for reading, writing, math, general knowledge, and structured Computer Science practice.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT) [![Murf Falcon](https://img.shields.io/badge/TTS-Murf%20Falcon-6366F1)](https://murf.ai/api/docs/text-to-speech/streaming) [![LiveKit](https://img.shields.io/badge/Transport-LiveKit-002cf2)](https://docs.livekit.io) [![TypeScript](https://img.shields.io/badge/TypeScript-007ACC?logo=typescript&logoColor=white)](https://www.typescriptlang.org/) [![Python](https://img.shields.io/badge/Python-3.10+-3776AB?logo=python&logoColor=white)](https://www.python.org/)

📖 **[Read the full Day 10 build story on Medium](#)** — why Saathi exists, the architecture, the features, and what actually broke along the way.


## What Saathi does

- Talks through reading, writing, math, science, and general knowledge practice, mirroring whatever language mix the learner uses.
- Hands off to a dedicated **Computer Science quiz specialist** for structured practice — data structures, algorithms, OOP, DBMS, operating systems, networks, AI, web dev.
- **Remembers returning learners** — name, language preference, and what they've been working on — saved only after explicit consent.
- Places **outbound practice calls** over SIP (via Linphone), opening every call with who's calling, why, and how to opt out.
- **Escalates to a human** when a learner is distressed or asks for a teacher, with consent asked before anything is sent.
- Tracks call outcomes on a lightweight, privacy-conscious **analytics dashboard** — no names, numbers, or transcripts, just totals and outcomes.

## Architecture

- **STT:** Deepgram Nova-3, multilingual mode, for code-mixed Hindi/English/Marathi.
- **LLM:** Gemini (`gemini-3.5-flash-lite`) — carries the system prompt, guardrails, and tools.
- **TTS:** Murf Falcon — `Anusha`, `locale="en-IN"`, `style="Conversation"`.
- **Transport:** LiveKit — real-time audio both ways, plus live agent-state updates to the frontend.
- **Telephony:** Linphone as the SIP endpoint for outbound calls.


## Quickstart

### Prerequisites

- **Python** 3.10+
- **[uv](https://docs.astral.sh/uv/)** — fast Python package manager
  ```bash
  # macOS/Linux
  curl -LsSf https://astral.sh/uv/install.sh | sh
  # Windows (PowerShell)
  powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
  ```
- **Node.js** 18+
- **pnpm**
  ```bash
  npm install -g pnpm
  ```
- A [LiveKit](https://cloud.livekit.io/) project (free tier available)

### Step 1: Clone the repo

```bash
git clone https://github.com/SaakshiKrishnani21/murf-livekit-starter.git
cd murf-livekit-starter
```

### Step 2: Set up environment variables

Create `.env.local` in both `backend/` and `frontend/` (copy from `.env.example` in each). Never commit real keys — both files are already git-ignored.

| Variable                               | Where to get it                                        | Required |
| --------------------------------------- | ------------------------------------------------------ | -------- |
| `LIVEKIT_URL`                           | LiveKit Cloud dashboard                                 | Yes      |
| `LIVEKIT_API_KEY`                       | LiveKit Cloud dashboard                                 | Yes      |
| `LIVEKIT_API_SECRET`                    | LiveKit Cloud dashboard                                 | Yes      |
| `MURF_API_KEY`                          | [murf.ai/api/dashboard](https://murf.ai/api/dashboard)  | Yes      |
| `DEEPGRAM_API_KEY`                      | [deepgram.com](https://deepgram.com)                    | Yes      |
| `GOOGLE_API_KEY` (or `OPENAI_API_KEY`)  | [aistudio.google.com](https://aistudio.google.com/apikey) | Yes    |

### Step 3: Install backend dependencies

```bash
cd backend
uv sync
uv run python src/agent.py download-files
```

### Step 4: Install frontend dependencies

```bash
cd frontend
pnpm install
```

### Step 5: Run it

**Option A — all-in-one (from repo root):**

```bash
# macOS/Linux
chmod +x start_app.sh
./start_app.sh

# Windows (PowerShell)
.\start_app.ps1
```

**Option B — separate terminals:**

```bash
# Terminal 1 — LiveKit Server
livekit-server --dev

# Terminal 2 — Backend agent
cd backend && uv run python src/agent.py dev

# Terminal 3 — Frontend
cd frontend && pnpm dev
```

Open **http://localhost:3000**, click **Start talking**, allow microphone access, and speak. You can also test from the terminal without a browser: `uv run python src/agent.py console` from `backend/`.

---

## Project structure

```
murf-livekit-starter/
├── backend/
│   ├── src/
│   │   ├── agent.py              # Agent entrypoint, pipeline (STT/LLM/TTS), guardrails
│   │   ├── prompt.py             # System prompt: identity, objectives, guardrails, style
│   │   ├── memory.py             # SQLite-backed caller memory (lookup + save, consent-gated)
│   │   ├── cs_specialist.py      # Computer Science quiz specialist agent (handoff target)
│   │   ├── learning.py           # Quiz tools: start_quiz, next_quiz_question, check_quiz_answer
│   │   ├── learning_data.json    # Local CS question library
│   │   ├── escalation.py         # Human-escalation tool + Slack/Discord webhook
│   │   ├── escalation_store.py   # SQLite escalation records
│   │   ├── calls_store.py        # Per-call outcome records (privacy-conscious)
│   │   ├── calls_dashboard.py    # Plain-stdlib call analytics dashboard
│   │   ├── escalation_dashboard.py
│   │   ├── outbound_call.py      # Outbound call trigger logic
│   │   └── telephony/outbound/   # Linphone SIP dial + outbound agent
│   ├── tests/
│   ├── .env.example
│   └── pyproject.toml
├── frontend/
│   ├── app/
│   ├── components/app/           # Saathi session view, mic-blocked view, view controller
│   ├── app-config.ts             # Saathi branding, voice, accent colors
│   └── .env.example
├── start_app.sh
├── start_app.ps1
└── README.md
```

---

## The 10-day build

| Day | What was added |
| --- | --- |
| 1 | Forked the starter, chose the Learning & Literacy track, connected an Indian voice |
| 2 | Wrote the personality, call objectives, and hard guardrails; verified code-mixed language handling |
| 3 | Custom Saathi frontend — five agent states, live audio visualizer, mic-permission error handling |
| 4 | SQLite memory — consent-gated, name + language preference + facts, greets returning learners |
| 5 | Quiz tools (`start_quiz`, `next_quiz_question`, `check_quiz_answer`) backed by a local question library |
| 6 | Outbound calling over SIP via Linphone, with a consent-first opening line |
| 7 | Human escalation tool, gated on caller consent, saved locally with a best-effort webhook ping |
| 8 | Privacy-conscious call analytics dashboard — totals, successes, failures, no personal data |
| 9 | Computer Science quiz specialist agent, reached through a context-preserving handoff |
| 10 | This README, plus the [full write-up](#) of the build |

The full story — including what broke (endpointing was the hardest problem by far) and how it got fixed — is in the [Day 10 blog post](#).

---

## Configuration

### Murf voice

Set in `backend/src/agent.py`, the `tts=murf.TTS(...)` call. Saathi uses `Anusha` (Indian English, female) with `locale="en-IN"` and `style="Conversation"`. Browse other voices: [Murf Voice Library](https://murf.ai/api/docs/voices-styles/voice-library).

### STT

Deepgram Nova-3 in multilingual mode, configured in `AgentSession(stt=...)` in `agent.py`.

### LLM

Gemini by default (`llm=google.LLM(model="gemini-3.5-flash-lite")`, needs `GOOGLE_API_KEY`). Swap to OpenAI by setting `OPENAI_API_KEY` and using the corresponding `llm=openai.LLM(...)`.

### Telephony

Outbound calls use **Linphone** as the SIP endpoint — see `backend/src/telephony/outbound/` for the dial and agent logic.

---

## Deploy

Two services, same LiveKit project for both.

**Backend (Python agent) — Railway:**

[![Deploy on Railway](https://railway.com/button.svg)](https://railway.com/deploy/tIVCF1?referralCode=cNjn2P&utm_medium=integration&utm_source=template&utm_campaign=generic)

Set: `MURF_API_KEY`, `DEEPGRAM_API_KEY`, `GOOGLE_API_KEY` (or `OPENAI_API_KEY`), `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`.

**Frontend (Next.js) — Vercel:**

[![Deploy with Vercel](https://vercel.com/button)](https://vercel.com/new/clone?repository-url=https://github.com/SaakshiKrishnani21/murf-livekit-starter&root-directory=frontend&env=LIVEKIT_URL,LIVEKIT_API_KEY,LIVEKIT_API_SECRET&project-name=saathi-voice-agent&repository-name=saathi-voice-agent)

Set: `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `AGENT_NAME` (matches `agent_name` in `backend/src/agent.py`).

Both services must point at the same LiveKit project — check Railway logs to confirm the agent connected, then open the Vercel URL and click **Start talking**.

---

## Links

- [Day 10 blog post](#) — full build story, features, and challenges
- [Murf API Docs](https://murf.ai/api/docs)
- [Murf Voice Library](https://murf.ai/api/docs/voices-styles/voice-library)
- [LiveKit Docs](https://docs.livekit.io)
- [Deepgram Docs](https://developers.deepgram.com)
- [Murf Discord](https://discord.gg/FbKAy96Sz7)

---

## License

MIT
