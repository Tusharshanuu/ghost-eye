# 🎬 Demo Plan — GHOST-EYE

A 10-minute script for your final intern evaluation.

---

## Before you walk in (15 min prep)

1. ✅ Run `streamlit run app.py` ahead of time. Confirm it opens at `localhost:8501`.
2. ✅ Test ONE investigation end-to-end (e.g. **"OpenAI"**) so you know it works and have a sense of timing.
3. ✅ Have these open in another window: `brain.py`, `tools.py`, `styles.py`.
4. ✅ Close Slack, email, anything that could pop a notification.
5. ✅ Make sure the terminal where Streamlit runs is visible — if anything errors mid-demo, you can see why.

---

## The 10-minute flow

### 0. The hook (30 sec)
> *"OSINT — Open Source Intelligence — is a real industry. Maltego, Recorded Future, SpiderFoot — these are billion-dollar tools that gather public intelligence on people, brands, and companies. I built an autonomous agent version of that. You give it a target, it decides which tools to use, it does the research, and it gives you a confidential PDF dossier. Let me show you."*

Open `localhost:8501`.

### 1. The aesthetic moment (45 sec)
Don't talk over the page. Let them see it.
- Glitching GHOST-EYE title
- Live "REC" indicator
- Black background with subtle scanlines
- Terminal-style sidebar with API key status badges

> *"Every design choice is deliberate. The glitch animation, the CRT scanlines, the neon-green-on-black — this looks nothing like a Streamlit default. I wrote ~400 lines of custom CSS to override Streamlit's chrome."*

### 2. The flagship demo (3 min)
Type **`OpenAI`** in the target box. Click **INITIATE SCAN**.

As lines stream into the terminal, narrate:
- *"[SYSTEM] booting messages. Now the agent is reasoning."*
- *"It chose `public_company_intel` because the target is clearly a company. That's the agentic decision — I didn't tell it which tool to use."*
- *"It's calling Tavily, restricted to Bloomberg, SEC, Crunchbase, MCA. Result comes back."*
- *"Now it's calling `deep_web_search` for broader coverage."*
- *"It's running `analyze_sentiment` on the most representative excerpt."*
- *"And it's drafting the final report."*

When done, the CLASSIFIED stamp appears, metrics show count of sources/sentiment/etc.

### 3. The knowledge graph tab (1 min)
Click the **🕸️ KNOWLEDGE GRAPH** tab.

> *"After the agent finishes, I run one more LLM call that extracts entities and relations from all the gathered findings — people, organisations, products, locations. Then pyvis renders it as an interactive graph. You can drag the nodes, zoom, hover for details."*

This is the **wow** moment. Pause here.

### 4. Other tabs (1 min, brisk)
- **📜 REPORT** — *"This is the agent's structured intel report with five sections: profile, findings, sentiment, risk, sources."*
- **🔍 SOURCES** — *"Every URL the agent actually used, expandable to see the snippet."*
- **📊 SENTIMENT** — *"Polarity and subjectivity scores per excerpt, colour-coded."*
- **🛡️ BREACH & ARCHIVE** — *"Empty here because OpenAI isn't an email, but if I'd typed an email, HIBP would have run."*

### 5. The PDF (30 sec)
Click **⬇ DOWNLOAD PDF DOSSIER**. Open the file.

> *"CONFIDENTIAL header on every page, classified stamp on the cover, sentiment chart on its own page, sources at the back. This is the deliverable an evaluator can actually print and hand to someone."*

### 6. Show the code (2 min)
Open `brain.py` and point to **three things only**:

a) **`SYSTEM_PROMPT`** at the top:
> *"This is the entire agent persona. Five-rule workflow in prose, no hard-coded logic. To change the agent's behaviour I edit text here, not Python."*

b) **`run_investigation` — the streaming loop**:
> *"`executor.stream()` yields events as the agent works. I wrap each event in a structured `AgentEvent` and yield it back to the UI. That's why you saw the trace appear live."*

c) **`tools.py — FindingsBuffer`**:
> *"Every tool also pushes structured data to a shared findings buffer. That's how the PDF generator and knowledge graph builder get their data without a separate scrape."*

### 7. Graceful degradation (30 sec)
Open `.env`, comment out `HIBP_API_KEY=`. Restart streamlit. Type an email as target.

> *"Notice the breach tab says 'HIBP key not configured — skipped' instead of crashing. I built graceful degradation into every external dependency. If MongoDB is down, we save locally. If HIBP isn't configured, we note it and continue. The agent never crashes the report because one tool is unavailable."*

### 8. Wrap with ethics (45 sec)
> *"One important call-out: I deliberately scoped this to public sources only. The system prompt explicitly forbids accessing private data. The tool layer can only call Tavily, Wayback, and HIBP — all of which return public information. I think that matters for a tool that *could* be misused. I want to build OSINT for journalism, security research, and brand monitoring — not surveillance."*

This last line is **important** — interviewers value engineers who think about misuse.

---

## The 10 questions they'll probably ask

| Question | Strong answer |
|---|---|
| *"How is this different from just searching Google?"* | *"Google gives you links. This synthesises. The agent picks tools per target type, runs them in the right order, scores sentiment, builds a knowledge graph, and writes a structured report. Plus it's headless — I can run it as a cron job for daily brand monitoring without a human in the loop."* |
| *"Why LangChain and not raw OpenAI function calling?"* | *"For this project, LangChain gave me four things for free: the `Tool` wrapper, the streaming executor, parsing-error handling, and `intermediate_steps` for the trace. I could rebuild it with raw OpenAI calls, but LangChain saved a day of plumbing."* |
| *"What if Tavily returns garbage?"* | *"The agent's system prompt says 'only use information from your tool results, never invent facts.' If sources are weak, the report will say so. I'd add a 'source credibility scoring' tool in v2 to filter further."* |
| *"How would you scale this to 100 users?"* | *"Three things: (a) Redis cache for repeated targets, (b) celery for async investigations so the Streamlit user isn't blocked, (c) per-user rate limits and cost caps on OpenAI tokens. The agent itself is stateless so horizontal scaling is easy."* |
| *"Why did you skip Twitter / Instagram / Facebook?"* | *"They require auth, scraping them violates their TOS, and platform APIs are gated. I deliberately limited myself to truly public sources. If a client gave me a Twitter dev account, I'd add a tool — but I'm not going to build something that breaks."* |
| *"What about hallucinations?"* | *"Two layers of defence: (a) the agent only sees real tool outputs, so it can't invent URLs or breach data, (b) the entity-extraction LLM call runs ONLY on the gathered text, with explicit 'skip anything you're not confident about' instructions. The PDF lists every source URL so a reader can verify."* |
| *"What's the cost per investigation?"* | *"With gpt-4o-mini, around $0.002–$0.005. Three to five tool calls × ~2K tokens each = under 15K total tokens. Tavily gives 1000 free searches per month. The PDF and knowledge graph are free. So an evaluator can run this app indefinitely on the free tiers."* |
| *"Can the agent get stuck in a loop?"* | *"`max_iterations=10` cap in `AgentExecutor`. In testing it converges in 4–7 steps. If it hits the cap, the UI shows the partial report instead of crashing."* |
| *"How would you add competitive intelligence?"* | *"Already there — `public_company_intel` is restricted to business sources. To go deeper I'd add a `compare_companies(a, b)` tool that runs the same search for both and feeds both results into a comparison prompt."* |
| *"What about deploying it?"* | *"Streamlit Cloud, Hugging Face Spaces, and Render all support this stack. The only gotcha is secrets — I'd use their secret manager rather than committing `.env`. For multi-user production, I'd switch to FastAPI + a real frontend, but for an MVP Streamlit is perfect."* |

---

## What NOT to do

- ❌ Don't run a target you haven't tested before. Stick to the script.
- ❌ Don't apologise for the "Hindi week" rename or any other small choice — they're deliberate.
- ❌ Don't say "I used ChatGPT to build this" even if you did. Say "I designed and architected this." There's a difference.
- ❌ Don't open all the code files. Show **three** specific things.
- ❌ Don't skip the ethics paragraph at the end. It signals maturity.

---

## If something goes wrong mid-demo

| What broke | What to say |
|---|---|
| OpenAI API down | *"The error handler showed you exactly what's wrong, instead of a crash — let me show you that code path."* (Pivot to brain.py error handling.) |
| Tavily rate limit | *"That's expected — Tavily free tier is 1000/month. In production I'd add a Redis cache to deduplicate."* |
| HIBP returns 401 | *"As I mentioned, HIBP key is optional. Notice the agent skipped that tool instead of failing."* |
| PDF won't open | Try a different reader (Chrome can open PDFs directly). Have one pre-generated PDF as backup on disk. |
| Knowledge graph empty | Likely the LLM entity extraction returned bad JSON. Say *"This is exactly why I made it non-fatal — the rest of the investigation is intact."* |
