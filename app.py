"""
GHOST-EYE — main Streamlit application.

The command centre: cyber-terminal UI, live agent logs, results dashboard,
knowledge graph, PDF dossier download.
"""

from __future__ import annotations

import os
import time
from datetime import datetime, timezone

import streamlit as st
import streamlit.components.v1 as components
from dotenv import load_dotenv

from brain import run_investigation
from database import list_recent, save_investigation
from reporting import generate_pdf
from styles import (
    banner_html,
    get_css,
    render_line,
    terminal_footer,
    terminal_header,
)
from tools import (
    FindingsBuffer,
    build_knowledge_graph_html,
    extract_entities_with_llm,
)

load_dotenv()


# ---------------------------------------------------------------------------
# Page config — must be first
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="GHOST-EYE — OSINT Intelligence Agent",
    page_icon="👁️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(get_css(), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Session state
# ---------------------------------------------------------------------------

def _init_state() -> None:
    defaults = {
        "investigation_done":  False,
        "report":              "",
        "target":              "",
        "findings":            None,
        "graph_html":          "",
        "pdf_bytes":           None,
        "saved_location":      "",
    }
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


_init_state()


# ---------------------------------------------------------------------------
# Banner
# ---------------------------------------------------------------------------

st.markdown(banner_html(), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Sidebar — config + history
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("### ⚙️ Config")

    openai_ok = bool(os.getenv("OPENAI_API_KEY", "").strip())
    tavily_ok = bool(os.getenv("TAVILY_API_KEY", "").strip())
    hibp_ok   = bool(os.getenv("HIBP_API_KEY", "").strip())
    mongo_ok  = bool(os.getenv("MONGODB_URI", "").strip())

    def _badge(label: str, ok: bool, required: bool = True) -> None:
        if ok:
            st.markdown(f"`✓ {label}`")
        elif required:
            st.markdown(f"`✗ {label} (REQUIRED)`")
        else:
            st.markdown(f"`○ {label} (optional)`")

    _badge("OPENAI_API_KEY", openai_ok)
    _badge("TAVILY_API_KEY", tavily_ok)
    _badge("HIBP_API_KEY",   hibp_ok, required=False)
    _badge("MONGODB_URI",    mongo_ok, required=False)

    st.markdown("---")
    st.markdown("### 📂 Recent investigations")
    history = list_recent(limit=10)
    if not history:
        st.caption("No investigations yet.")
    else:
        for h in history:
            ts = h.get("timestamp", "")
            try:
                ts_short = datetime.fromisoformat(ts.replace("Z", "+00:00")).strftime("%m-%d %H:%M")
            except Exception:
                ts_short = ""
            st.markdown(f"`{ts_short}` · {h.get('target','')}")

    st.markdown("---")
    st.caption(
        "GHOST-EYE only uses public sources.\n\n"
        "Do not investigate individuals without consent."
    )


# ---------------------------------------------------------------------------
# Target input form
# ---------------------------------------------------------------------------

st.markdown("### ◢ TARGET ACQUISITION")

with st.form("target_form", clear_on_submit=False):
    col1, col2 = st.columns([4, 1])
    with col1:
        target = st.text_input(
            "Enter target (person, brand, company, domain, URL, or email)",
            placeholder="e.g. OpenAI / tesla.com / contact@example.com",
        )
    with col2:
        st.markdown("&nbsp;")
        submitted = st.form_submit_button("◢ INITIATE SCAN", use_container_width=True)


# ---------------------------------------------------------------------------
# Run investigation
# ---------------------------------------------------------------------------

def render_terminal_lines(lines: list[str], placeholder) -> None:
    html = terminal_header() + "\n".join(lines) + terminal_footer(show_cursor=True)
    placeholder.markdown(html, unsafe_allow_html=True)


if submitted:
    if not target.strip():
        st.error("✗ TARGET REQUIRED")
        st.stop()
    if not openai_ok or not tavily_ok:
        st.error(
            "✗ Missing required API keys. Add OPENAI_API_KEY and "
            "TAVILY_API_KEY to your .env file and restart."
        )
        st.stop()

    # Reset session
    st.session_state.update({
        "investigation_done": False,
        "report": "",
        "target": target.strip(),
        "findings": None,
        "graph_html": "",
        "pdf_bytes": None,
        "saved_location": "",
    })

    # Live terminal
    st.markdown("### ◢ LIVE INTELLIGENCE FEED")
    st.markdown('<div class="scan-bar"></div>', unsafe_allow_html=True)
    terminal_placeholder = st.empty()

    findings = FindingsBuffer()
    lines: list[str] = []
    llm_for_graph = None

    for event in run_investigation(target.strip(), findings):
        ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
        lines.append(render_line(event.kind, event.message, ts))
        render_terminal_lines(lines, terminal_placeholder)
        time.sleep(0.04)  # small breath so the UI can paint

        if event.kind == "done":
            st.session_state.report = (event.payload or {}).get("report", "")
            llm_for_graph = (event.payload or {}).get("llm")

    # Final cursor-less render
    html_final = terminal_header() + "\n".join(lines) + terminal_footer(show_cursor=False)
    terminal_placeholder.markdown(html_final, unsafe_allow_html=True)

    # Knowledge graph + PDF + save
    if st.session_state.report and llm_for_graph is not None:
        with st.spinner("Extracting entities for knowledge graph..."):
            try:
                relations = extract_entities_with_llm(
                    st.session_state.target, findings, llm_for_graph
                )
                if relations:
                    st.session_state.graph_html = build_knowledge_graph_html(
                        st.session_state.target, relations
                    )
            except Exception as e:
                st.warning(f"Knowledge graph generation failed: {e}")

        with st.spinner("Generating PDF dossier..."):
            try:
                st.session_state.pdf_bytes = generate_pdf(
                    target=st.session_state.target,
                    report_text=st.session_state.report,
                    findings=findings.to_dict(),
                )
            except Exception as e:
                st.warning(f"PDF generation failed: {e}")

        try:
            st.session_state.saved_location = save_investigation(
                target=st.session_state.target,
                report=st.session_state.report,
                findings=findings.to_dict(),
            )
        except Exception as e:
            st.warning(f"Save failed: {e}")

    st.session_state.findings = findings.to_dict()
    st.session_state.investigation_done = True


# ---------------------------------------------------------------------------
# Results dashboard
# ---------------------------------------------------------------------------

if st.session_state.investigation_done:
    st.markdown("---")
    st.markdown(
        '<div class="classified">CLASSIFIED · EYES ONLY</div>',
        unsafe_allow_html=True,
    )

    # Top-line metrics
    findings_dict = st.session_state.findings or {}
    n_sources   = len(findings_dict.get("sources", []))
    n_sentiment = len(findings_dict.get("sentiment", []))
    n_breaches  = len(findings_dict.get("breaches", []))
    n_snapshots = len(findings_dict.get("snapshots", []))
    n_entities  = len(findings_dict.get("entities", []))

    st.markdown(
        f"""
        <div class="ge-card" data-label="OPERATIONS SUMMARY">
          <div class="ge-metric"><span class="label">Target</span>
            <span class="value" style="font-size:18px">{st.session_state.target}</span></div>
          <div class="ge-metric"><span class="label">Sources</span>
            <span class="value">{n_sources}</span></div>
          <div class="ge-metric"><span class="label">Sentiment samples</span>
            <span class="value">{n_sentiment}</span></div>
          <div class="ge-metric"><span class="label">Breach checks</span>
            <span class="value">{n_breaches}</span></div>
          <div class="ge-metric"><span class="label">Archive snapshots</span>
            <span class="value">{n_snapshots}</span></div>
          <div class="ge-metric"><span class="label">Graph relations</span>
            <span class="value">{n_entities}</span></div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # PDF + storage actions
    cols = st.columns([2, 2, 4])
    with cols[0]:
        if st.session_state.pdf_bytes:
            st.download_button(
                "⬇  DOWNLOAD PDF DOSSIER",
                data=st.session_state.pdf_bytes,
                file_name=f"ghost_eye_{st.session_state.target[:30]}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )
        else:
            st.button("⬇  DOWNLOAD PDF DOSSIER", disabled=True, use_container_width=True)
    with cols[1]:
        if st.session_state.saved_location:
            st.caption(f"💾 Saved: `{st.session_state.saved_location}`")

    # Tabs
    tab_report, tab_graph, tab_sources, tab_sentiment, tab_breach = st.tabs([
        "📜 REPORT", "🕸️ KNOWLEDGE GRAPH", "🔍 SOURCES",
        "📊 SENTIMENT", "🛡️ BREACH & ARCHIVE",
    ])

    # ----- REPORT -----
    with tab_report:
        st.markdown(
            f'<div class="ge-card" data-label="INTEL REPORT">{st.session_state.report}</div>',
            unsafe_allow_html=True,
        )

    # ----- KNOWLEDGE GRAPH -----
    with tab_graph:
        if st.session_state.graph_html:
            components.html(st.session_state.graph_html, height=560, scrolling=False)
        else:
            st.info("No knowledge graph was generated for this investigation.")

    # ----- SOURCES -----
    with tab_sources:
        sources = findings_dict.get("sources", [])
        if not sources:
            st.info("No sources collected.")
        else:
            for i, src in enumerate(sources, 1):
                with st.expander(f"[{i}] {src.get('title','(untitled)')}", expanded=False):
                    st.markdown(f"**URL:** {src.get('url','')}")
                    st.markdown(f"**Query:** `{src.get('query','')}`")
                    st.markdown(src.get("content", ""))

    # ----- SENTIMENT -----
    with tab_sentiment:
        sentiment = findings_dict.get("sentiment", [])
        if not sentiment:
            st.info("No sentiment analysis was performed.")
        else:
            for i, rec in enumerate(sentiment, 1):
                label = rec["label"].lower()
                st.markdown(
                    f'<div class="ge-card" data-label="SAMPLE {i:02d}">'
                    f'<span class="sentiment-pill sentiment-{label}">{rec["label"]}</span>'
                    f'&nbsp;&nbsp;polarity <b>{rec["polarity"]:+.3f}</b>'
                    f'&nbsp;|&nbsp; subjectivity <b>{rec["subjectivity"]:.3f}</b>'
                    f'<p style="margin-top:10px">{rec.get("text_sample","")}</p>'
                    f'</div>',
                    unsafe_allow_html=True,
                )

    # ----- BREACH & ARCHIVE -----
    with tab_breach:
        breaches = findings_dict.get("breaches", [])
        snapshots = findings_dict.get("snapshots", [])

        st.markdown("#### Breach exposure")
        if not breaches:
            st.caption("No breach checks performed.")
        else:
            for b in breaches:
                result = b.get("result")
                if isinstance(result, dict) and result.get("breached"):
                    names = ", ".join(br.get("Name", "?") for br in result.get("breaches", [])[:6])
                    st.error(f"⚠ {b['target']} found in: {names}")
                elif isinstance(result, dict) and result.get("pwned"):
                    st.error(f"⚠ Password compromised: seen {result['count']:,} times.")
                elif result == "unavailable":
                    st.warning(f"○ {b['target']}: HIBP key not configured — skipped.")
                else:
                    st.success(f"✓ {b['target']}: clean.")

        st.markdown("#### Wayback snapshots")
        if not snapshots:
            st.caption("No archive lookups performed.")
        else:
            for s in snapshots:
                if s.get("available"):
                    st.markdown(
                        f"**{s['url']}** — captured {s['timestamp']} → "
                        f"[view snapshot]({s['snapshot_url']})"
                    )
                else:
                    st.markdown(f"**{s['url']}** — no snapshot available")

else:
    if not submitted:
        st.markdown(
            '<div class="ge-card" data-label="STANDBY">'
            '<p>System idle. Enter a target above to begin reconnaissance.</p>'
            '<p style="opacity:0.65;font-size:12px">'
            'GHOST-EYE will deploy its agent toolkit — deep web search, sentiment '
            'analysis, breach exposure check, archive lookup, and knowledge graph '
            'extraction — then synthesise an intelligence report and a downloadable '
            'PDF dossier.</p></div>',
            unsafe_allow_html=True,
        )
