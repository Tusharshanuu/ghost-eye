"""
GHOST-EYE — tools module.

All intelligence-gathering tools the agent can call:

    1.  deep_web_search           — Tavily web search
    2.  analyze_sentiment         — TextBlob polarity / subjectivity
    3.  check_breach_exposure     — HaveIBeenPwned (degrades gracefully w/o key)
    4.  public_company_intel      — Tavily filtered for business sources
    5.  wayback_snapshot          — Internet Archive Wayback Machine
    6.  extract_entities          — LLM-driven entity extraction for the graph

Every function returns a plain string for the LLM to read, but also
appends a structured record to a per-run findings list (passed in via
the agent setup) so the UI / PDF / knowledge graph can render the data.
"""

from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime
from typing import Any

import requests
import wikipedia
from langchain_core.tools import Tool
from langchain_community.tools.tavily_search import TavilySearchResults
from textblob import TextBlob


# ---------------------------------------------------------------------------
# Per-run findings buffer
# ---------------------------------------------------------------------------
# The agent populates this list as it works. app.py reads it after the run
# to render dashboards / PDF / knowledge graph. The brain wires it up.

class FindingsBuffer:
    """In-memory record of everything the agent learned during one run."""

    def __init__(self) -> None:
        self.sources: list[dict[str, Any]] = []      # web search results
        self.sentiment: list[dict[str, Any]] = []    # sentiment readings
        self.breaches: list[dict[str, Any]] = []     # HIBP results
        self.snapshots: list[dict[str, Any]] = []    # Wayback snapshots
        self.entities: list[dict[str, Any]] = []     # extracted entities

    def to_dict(self) -> dict[str, Any]:
        return {
            "sources": self.sources,
            "sentiment": self.sentiment,
            "breaches": self.breaches,
            "snapshots": self.snapshots,
            "entities": self.entities,
        }


# ---------------------------------------------------------------------------
# 1.  Deep web search via Tavily
# ---------------------------------------------------------------------------

def make_deep_search_tool(findings: FindingsBuffer) -> Tool:
    tavily = TavilySearchResults(
        max_results=6,
        search_depth="advanced",
        include_answer=True,
    )

    def _run(query: str) -> str:
        try:
            results = tavily.invoke(query)
        except Exception as e:
            return f"Search failed: {e}"

        # Handle different return shapes across Tavily/LangChain versions
        if isinstance(results, str):
            try:
                import json as _json
                results = _json.loads(results)
            except Exception:
                return results
        if isinstance(results, dict):
            results = results.get("results", [])
        if not isinstance(results, list) or not results:
            return "No results found."

        lines = []
        for i, r in enumerate(results, 1):
            if not isinstance(r, dict):
                continue
            findings.sources.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": str(r.get("content", ""))[:1200],
                "score": r.get("score", 0),
                "query": query,
            })
            lines.append(
                f"{i}. {r.get('title','(no title)')}\n"
                f"   URL: {r.get('url','')}\n"
                f"   {str(r.get('content',''))[:280]}..."
            )
        return "\n\n".join(lines) if lines else "No usable results."

    return Tool(
        name="deep_web_search",
        description=(
            "Search the open web for intelligence on any target — a person, "
            "brand, company, domain, product, or event. Pass a natural "
            "language search query. Use this FIRST to gather sources."
        ),
        func=_run,
    )


# ---------------------------------------------------------------------------
# 2.  Sentiment analysis
# ---------------------------------------------------------------------------

def make_sentiment_tool(findings: FindingsBuffer) -> Tool:
    def _run(text: str) -> str:
        if not text or len(text.strip()) < 10:
            return "Text too short for meaningful sentiment analysis."

        blob = TextBlob(text)
        polarity = blob.sentiment.polarity            # -1.0 .. 1.0
        subjectivity = blob.sentiment.subjectivity    #  0.0 .. 1.0

        if polarity > 0.15:
            label = "POSITIVE"
        elif polarity < -0.15:
            label = "NEGATIVE"
        else:
            label = "NEUTRAL"

        findings.sentiment.append({
            "text_sample": text[:240],
            "polarity": round(polarity, 3),
            "subjectivity": round(subjectivity, 3),
            "label": label,
        })

        return (
            f"Sentiment: {label}\n"
            f"Polarity: {polarity:+.3f} (-1 negative .. +1 positive)\n"
            f"Subjectivity: {subjectivity:.3f} (0 objective .. 1 subjective)"
        )

    return Tool(
        name="analyze_sentiment",
        description=(
            "Analyze the sentiment of a chunk of text (a social post, "
            "review, news excerpt). Pass the raw text. Returns polarity "
            "and subjectivity scores."
        ),
        func=_run,
    )


# ---------------------------------------------------------------------------
# 3.  Breach exposure check (HaveIBeenPwned)
# ---------------------------------------------------------------------------
# Two modes:
#   - With HIBP_API_KEY → checks the email against the breach DB
#   - Without           → checks a password via the free k-anonymity endpoint
#                          OR returns a graceful explanation

def _check_email_breaches(email: str, api_key: str) -> dict[str, Any]:
    url = f"https://haveibeenpwned.com/api/v3/breachedaccount/{email}"
    headers = {
        "hibp-api-key": api_key,
        "user-agent": "GHOST-EYE-OSINT-Agent/1.0",
    }
    r = requests.get(url, headers=headers, params={"truncateResponse": "false"}, timeout=10)
    if r.status_code == 404:
        return {"breached": False, "breaches": []}
    if r.status_code == 200:
        return {"breached": True, "breaches": r.json()}
    return {"error": f"HIBP returned {r.status_code}"}


def _check_password_pwned(password: str) -> dict[str, Any]:
    """Free k-anonymity password check — never sends full password to HIBP."""
    sha1 = hashlib.sha1(password.encode("utf-8")).hexdigest().upper()
    prefix, suffix = sha1[:5], sha1[5:]
    r = requests.get(
        f"https://api.pwnedpasswords.com/range/{prefix}",
        headers={"user-agent": "GHOST-EYE-OSINT-Agent/1.0"},
        timeout=10,
    )
    if r.status_code != 200:
        return {"error": f"HIBP returned {r.status_code}"}
    for line in r.text.splitlines():
        h, count = line.split(":")
        if h == suffix:
            return {"pwned": True, "count": int(count)}
    return {"pwned": False, "count": 0}


def make_breach_tool(findings: FindingsBuffer) -> Tool:
    api_key = os.getenv("HIBP_API_KEY", "").strip()

    def _run(target: str) -> str:
        target = target.strip()

        # Email path
        if "@" in target and "." in target:
            if not api_key:
                msg = (
                    "Email breach lookup requires a HIBP API key (paid). "
                    "Skipping — proceeding without breach data. "
                    "Note in the report: 'breach exposure unverified — "
                    "no HIBP credentials configured.'"
                )
                findings.breaches.append({
                    "target": target, "type": "email", "result": "unavailable",
                })
                return msg

            try:
                result = _check_email_breaches(target, api_key)
            except Exception as e:
                return f"HIBP lookup failed: {e}"

            findings.breaches.append({
                "target": target,
                "type": "email",
                "result": result,
            })

            if "error" in result:
                return result["error"]
            if not result.get("breached"):
                return f"{target}: NOT found in any known breach."

            breaches = result["breaches"]
            lines = [f"{target}: FOUND in {len(breaches)} breach(es):"]
            for b in breaches[:8]:
                lines.append(
                    f"  - {b.get('Name')} ({b.get('BreachDate')}): "
                    f"{b.get('PwnCount', 0):,} accounts. "
                    f"Data: {', '.join(b.get('DataClasses', [])[:5])}"
                )
            return "\n".join(lines)

        # Password path (k-anonymity, free)
        try:
            result = _check_password_pwned(target)
        except Exception as e:
            return f"Password check failed: {e}"

        findings.breaches.append({
            "target": "(password — value redacted)",
            "type": "password",
            "result": result,
        })

        if "error" in result:
            return result["error"]
        if result.get("pwned"):
            return (
                f"Password compromised: seen {result['count']:,} times "
                f"in known breaches. Do not use this password anywhere."
            )
        return "Password: NOT found in any known breach."

    return Tool(
        name="check_breach_exposure",
        description=(
            "Check whether an email address has appeared in known data "
            "breaches (HaveIBeenPwned). Pass an email address as the input. "
            "Can also check a password via the free k-anonymity endpoint."
        ),
        func=_run,
    )


# ---------------------------------------------------------------------------
# 4.  Public company intelligence
# ---------------------------------------------------------------------------
# Same Tavily backend but seeded toward business-information sources.

def make_company_intel_tool(findings: FindingsBuffer) -> Tool:
    tavily = TavilySearchResults(
        max_results=5,
        search_depth="advanced",
        include_domains=[
            "crunchbase.com",
            "linkedin.com",
            "sec.gov",
            "bloomberg.com",
            "reuters.com",
            "forbes.com",
            "techcrunch.com",
            "wsj.com",
            "mca.gov.in",
        ],
    )

    def _run(company: str) -> str:
        query = (
            f"{company} company overview funding revenue leadership "
            f"latest news"
        )
        try:
            results = tavily.invoke(query)
        except Exception as e:
            return f"Company lookup failed: {e}"

        if isinstance(results, str):
            try:
                import json as _json
                results = _json.loads(results)
            except Exception:
                return results
        if isinstance(results, dict):
            results = results.get("results", [])
        if not isinstance(results, list) or not results:
            return f"No public business data found for '{company}'."

        lines = [f"Public intel on {company}:"]
        for i, r in enumerate(results, 1):
            if not isinstance(r, dict):
                continue
            findings.sources.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": str(r.get("content", ""))[:1200],
                "score": r.get("score", 0),
                "query": f"[company] {company}",
            })
            lines.append(
                f"{i}. {r.get('title','')} — {r.get('url','')}\n"
                f"   {str(r.get('content',''))[:260]}..."
            )
        return "\n\n".join(lines) if len(lines) > 1 else f"No usable data on {company}."

    return Tool(
        name="public_company_intel",
        description=(
            "Pull public business intelligence on a company — funding, "
            "leadership, news, regulatory filings. Pass a company name. "
            "Sources are restricted to reputable business outlets and "
            "regulatory sites (SEC, MCA, Crunchbase, Bloomberg, Reuters)."
        ),
        func=_run,
    )


# ---------------------------------------------------------------------------
# 5.  Wayback Machine — historical snapshots
# ---------------------------------------------------------------------------

def make_wayback_tool(findings: FindingsBuffer) -> Tool:
    def _run(url: str) -> str:
        url = url.strip()
        # Normalise — Wayback needs no scheme but tolerates it
        try:
            r = requests.get(
                "https://archive.org/wayback/available",
                params={"url": url},
                headers={"user-agent": "GHOST-EYE-OSINT-Agent/1.0"},
                timeout=12,
            )
            r.raise_for_status()
            data = r.json()
        except Exception as e:
            return f"Wayback lookup failed: {e}"

        snap = data.get("archived_snapshots", {}).get("closest")
        if not snap:
            findings.snapshots.append({"url": url, "available": False})
            return f"No archived snapshots found for {url}."

        snap_url = snap.get("url")
        snap_ts = snap.get("timestamp")
        snap_status = snap.get("status")

        # Pretty timestamp: 20240315120000 → 2024-03-15 12:00:00
        try:
            pretty = datetime.strptime(snap_ts, "%Y%m%d%H%M%S").strftime("%Y-%m-%d %H:%M UTC")
        except Exception:
            pretty = snap_ts

        findings.snapshots.append({
            "url": url,
            "snapshot_url": snap_url,
            "timestamp": pretty,
            "status": snap_status,
            "available": True,
        })

        return (
            f"Most recent Wayback snapshot of {url}:\n"
            f"  Captured: {pretty}\n"
            f"  HTTP status when captured: {snap_status}\n"
            f"  Archive URL: {snap_url}"
        )

    return Tool(
        name="wayback_snapshot",
        description=(
            "Look up the most recent Internet Archive (Wayback Machine) "
            "snapshot of a URL. Useful to see what a website used to look "
            "like, or to verify content existed at a point in time. Pass "
            "a URL (with or without https://)."
        ),
        func=_run,
    )


# ---------------------------------------------------------------------------
# 6.  Wikipedia direct lookup — structured, fact-checked summaries
# ---------------------------------------------------------------------------

def make_wiki_tool(findings: FindingsBuffer) -> Tool:
    def _run(target: str) -> str:
        target = target.strip()
        try:
            page = wikipedia.page(target, auto_suggest=True)
        except wikipedia.DisambiguationError as e:
            # Multiple possible matches — pick the first option
            try:
                page = wikipedia.page(e.options[0], auto_suggest=False)
            except Exception as e2:
                return f"Wikipedia disambiguation failed: {e2}"
        except wikipedia.PageError:
            return f"No Wikipedia page found for '{target}'."
        except Exception as e:
            return f"Wikipedia lookup failed: {e}"

        summary = page.summary[:2000]
        findings.sources.append({
            "title": f"Wikipedia: {page.title}",
            "url": page.url,
            "content": summary,
            "score": 1.0,
            "query": f"[wikipedia] {target}",
        })

        return (
            f"Wikipedia entry: {page.title}\n"
            f"URL: {page.url}\n\n"
            f"{summary[:600]}..."
        )

    return Tool(
        name="wikipedia_lookup",
        description=(
            "Look up a structured Wikipedia summary for a person, company, "
            "place, event, or product. Use this when the target is a "
            "well-known entity and you want a clean, fact-checked overview. "
            "Returns the page summary and URL."
        ),
        func=_run,
    )


# ---------------------------------------------------------------------------
# Tool factory — wires all six tools to a shared findings buffer
# ---------------------------------------------------------------------------

def build_toolset(findings: FindingsBuffer) -> list[Tool]:
    return [
        make_deep_search_tool(findings),
        make_sentiment_tool(findings),
        make_breach_tool(findings),
        make_company_intel_tool(findings),
        make_wayback_tool(findings),
        make_wiki_tool(findings),
    ]


# ---------------------------------------------------------------------------
# 6.  Knowledge graph builder — called AFTER the agent finishes
# ---------------------------------------------------------------------------
# Uses the LLM to extract entities + relations from the gathered sources,
# then renders an interactive pyvis HTML graph.

def extract_entities_with_llm(target: str, findings: FindingsBuffer, llm) -> list[dict[str, Any]]:
    """
    Ask the LLM to extract entities and relations from the gathered sources.
    Returns a list of {source, relation, target, type} dicts.
    """
    if not findings.sources:
        return []

    # Concatenate the top sources for context
    source_blob = "\n\n".join(
        f"[{s.get('title','')}] {s.get('content','')[:500]}"
        for s in findings.sources[:8]
    )

    prompt = f"""You are an OSINT analyst. Given the search findings below about "{target}",
extract the key entities and the relationships between them.

Return ONLY a JSON array (no prose, no markdown fences) where each item is:
{{
  "source": "<entity name>",
  "relation": "<short verb phrase>",
  "target": "<entity name>",
  "source_type": "person|organization|location|product|domain|event|other",
  "target_type": "person|organization|location|product|domain|event|other"
}}

Aim for 8-20 relations. Use short entity names. Skip anything you're not confident about.

Findings:
{source_blob}
"""

    try:
        response = llm.invoke(prompt)
        text = response.content if hasattr(response, "content") else str(response)
        # Strip code fences if present
        text = text.strip()
        if text.startswith("```"):
            text = text.split("```", 2)[1]
            if text.startswith("json"):
                text = text[4:]
            text = text.strip("` \n")
        relations = json.loads(text)
        if isinstance(relations, list):
            findings.entities = relations
            return relations
    except Exception as e:
        print(f"Entity extraction failed: {e}")

    return []


def build_knowledge_graph_html(target: str, relations: list[dict[str, Any]]) -> str:
    """Render the relations as an interactive pyvis HTML graph (returns HTML string)."""
    from pyvis.network import Network

    net = Network(
        height="520px",
        width="100%",
        bgcolor="#020403",
        font_color="#00ff9f",
        directed=True,
        notebook=False,
    )
    net.barnes_hut(gravity=-6000, spring_length=120)

    type_colors = {
        "person":       "#ff7eb3",
        "organization": "#00d4ff",
        "location":     "#ffd700",
        "product":      "#5cffc4",
        "domain":       "#ff4757",
        "event":        "#c084fc",
        "other":        "#00ff9f",
    }

    # Central node
    net.add_node(
        target,
        label=target,
        color="#00ff9f",
        size=34,
        title=f"Investigation target: {target}",
        borderWidth=3,
    )

    seen = {target}
    for rel in relations:
        for side in ("source", "target"):
            name = rel.get(side)
            if not name or name in seen:
                continue
            etype = rel.get(f"{side}_type", "other").lower()
            net.add_node(
                name,
                label=name,
                color=type_colors.get(etype, "#00ff9f"),
                size=22,
                title=f"{etype.title()}",
            )
            seen.add(name)

        if rel.get("source") and rel.get("target"):
            net.add_edge(
                rel["source"],
                rel["target"],
                label=rel.get("relation", ""),
                color="#00ff9f55",
                font={"color": "#5cffc4", "size": 11},
            )

    net.set_options("""
    {
      "physics": { "stabilization": { "iterations": 150 } },
      "nodes": { "font": { "color": "#00ff9f", "face": "JetBrains Mono", "size": 14 },
                 "borderWidth": 2 },
      "edges": { "smooth": { "type": "continuous" },
                 "arrows": { "to": { "enabled": true, "scaleFactor": 0.5 } } }
    }
    """)

    return net.generate_html(notebook=False)
