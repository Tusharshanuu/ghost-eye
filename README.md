# 👁️ GHOST-EYE — Autonomous OSINT Intelligence Agent

> A cyber-terminal themed web app where an autonomous AI agent investigates any public target — a person, brand, company, domain, email, or URL — and produces a professional intelligence dossier.

Built with **Streamlit · LangChain · OpenAI · Tavily · HaveIBeenPwned · Wayback Machine · pyvis · ReportLab**.

---

## 🎬 What it does

You type a target → click **INITIATE SCAN** → the agent autonomously:

1. **Decides** what kind of target it is (person, company, domain, email, topic)
2. **Calls 2–4 tools** in the right order — web search, sentiment, breach check, archive
3. **Streams its reasoning live** to a terminal-style log
4. **Extracts entities** and builds an interactive **knowledge graph**
5. **Synthesises a CONFIDENTIAL PDF dossier** you can download
6. **Saves** the investigation to MongoDB (or local JSON if no MongoDB)

You watch every step happen live in a black-and-neon-green terminal.

---

## 🛠️ The agent's five tools

| Tool | Source | Use case |
|------|--------|----------|
| `deep_web_search` | Tavily | Any target, any domain |
| `public_company_intel` | Tavily (filtered to Bloomberg/SEC/MCA/Crunchbase) | Business research |
| `analyze_sentiment` | TextBlob | Score polarity/subjectivity of excerpts |
| `check_breach_exposure` | HaveIBeenPwned | Verify email/password compromise |
| `wayback_snapshot` | Internet Archive | Historical web verification |

The agent decides **which** to use and **when** — that's the agentic part. It does not spam every tool on every target.

**Plus** (post-investigation):
- `extract_entities_with_llm` — uses the LLM to extract entities from findings
- `build_knowledge_graph_html` — renders an interactive pyvis network

---

## 🏗️ Architecture

```
┌──────────────────────────────────────────────────────────┐
│  BROWSER (Streamlit)                                     │
│                                                          │
│  • Cyber terminal UI (black bg, neon green, scanlines)   │
│  • Live agent trace (HTML in st.markdown)                │
│  • Tabs: Report | Knowledge Graph | Sources | Sentiment  │
│  • PDF download button                                   │
└─────────────────────────┬────────────────────────────────┘
                          │
┌─────────────────────────┴────────────────────────────────┐
│  app.py — orchestrates the run                           │
└─────────────────────────┬────────────────────────────────┘
                          │
        ┌─────────────────┼─────────────────────────┐
        ▼                 ▼                         ▼
┌──────────────┐  ┌────────────────┐    ┌────────────────────┐
│  brain.py    │  │  reporting.py  │    │   database.py      │
│  LangChain   │  │  ReportLab PDF │    │  MongoDB (or local │
│  Agent       │  │  with sentiment│    │  JSON fallback)    │
│  executor    │  │  chart + cover │    │                    │
└──────┬───────┘  └────────────────┘    └────────────────────┘
       │
       ▼
┌──────────────┐
│  tools.py    │
│  5 tools +   │
│  knowledge   │
│  graph       │
└──────────────┘
       │
       ▼
┌─────────────────────────────────────────────────────────┐
│  External APIs                                          │
│  • OpenAI (LLM core)                                    │
│  • Tavily (web search)                                  │
│  • HaveIBeenPwned (optional, ~$3.99/mo)                 │
│  • Internet Archive Wayback (free)                      │
└─────────────────────────────────────────────────────────┘
```

---

## 📁 File structure

```
ghost_eye/
├── app.py              # Streamlit UI + orchestration
├── brain.py            # LangChain agent (streams events)
├── tools.py            # 5 tools + knowledge graph builder
├── styles.py           # Cyber terminal CSS + HTML helpers
├── reporting.py        # PDF dossier generator (ReportLab + matplotlib)
├── database.py         # MongoDB save w/ local JSON fallback
├── requirements.txt
├── .env.example
├── README.md
└── DEMO_PLAN.md
```

---

## 🚀 Setup

```bash
# 1. Install
pip install -r requirements.txt

# 2. Configure
cp .env.example .env
# Open .env and add:
#   OPENAI_API_KEY  (required)  — https://platform.openai.com
#   TAVILY_API_KEY  (required)  — https://tavily.com (1000 free searches/month)
#   HIBP_API_KEY    (optional)  — https://haveibeenpwned.com/API/Key
#   MONGODB_URI     (optional)  — leave empty for local JSON storage

# 3. Run
streamlit run app.py
```

The app opens at **http://localhost:8501**.

---

## 🔑 API keys explained

| Key | Required? | Cost | What happens without it |
|-----|-----------|------|-------------------------|
| `OPENAI_API_KEY` | ✅ Yes | ~$0.002 per investigation (gpt-4o-mini) | App refuses to start |
| `TAVILY_API_KEY` | ✅ Yes | 1000 free searches/month | App refuses to start |
| `HIBP_API_KEY` | ⚪ No | $3.99/month | Email breach checks gracefully degrade; password checks (k-anonymity) still work for free |
| `MONGODB_URI` | ⚪ No | Free tier exists | Investigations save to `./investigations/*.json` locally |

---

## 🎯 Try these targets

| Target | Why it's a good demo |
|--------|----------------------|
| **OpenAI** | Triggers `public_company_intel` → many sources → rich knowledge graph |
| **tesla.com** | Triggers `wayback_snapshot` + `deep_web_search` |
| **Elon Musk** | Shows person-style investigation with sentiment |
| **GPT-4** | Shows topic/product investigation |
| **test@example.com** | Triggers `check_breach_exposure` (will show "skipped" if no HIBP key) |

---

## 🛡️ Ethics & guardrails

GHOST-EYE is built around three hard rules — baked into both the system prompt and the tool layer:

1. **Public sources only.** Tavily returns indexed web pages. Wayback returns archived public pages. HIBP returns aggregated breach metadata (no plaintext). No tool can fetch private accounts, paywalled content, or non-consensual surveillance data.
2. **No password storage.** The breach checker uses HIBP's k-anonymity password endpoint — your password's SHA-1 prefix is sent, never the full hash or plaintext.
3. **No invented facts.** The system prompt explicitly tells the agent: *"Only use information from your tool results. Never invent facts."*

---

## 🎨 Design

The UI is intentionally **not Streamlit-default**. Custom CSS overrides everything:
- **Pure black background** (`#050807`)
- **Neon green** (`#00ff9f`) as the primary, with red/gold accents for alerts and downloads
- **Monospace fonts** (JetBrains Mono + Share Tech Mono)
- **CRT scanlines** via repeating-linear-gradient overlay
- **Animated glitch effect** on the GHOST-EYE title
- **Live terminal log** with colored tags by event type
- **CONFIDENTIAL stamp** above the results dashboard

---

## 🔮 Extensions for v2

- **Domain intelligence**: WHOIS + DNS + SSL cert history + subdomain enumeration (Shodan API)
- **Multi-agent**: a "critic" agent that fact-checks the primary agent's report before showing it
- **Source credibility scoring**: tag each source by tier (.gov > major news > blog > forum)
- **Timeline reconstruction**: chronological view of events from gathered sources
- **Export formats**: JSON, CSV, STIX (security incident format)
- **Cloud deployment**: Render / Hugging Face Spaces / Fly.io
- **Authentication**: per-user investigation history with NextAuth or Streamlit-Authenticator
- **Rate limiting & cost caps**: per-user daily budget on OpenAI tokens

---

## ⚠️ Acceptable-use note

GHOST-EYE is for journalism, security research, brand monitoring, and due-diligence on publicly available information. **Do not** use it to investigate private individuals without their consent. The tools are intentionally limited to public sources for this reason.
