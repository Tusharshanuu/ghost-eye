"""
GHOST-EYE — reporting module.

Generates a "CONFIDENTIAL" PDF dossier from an investigation's findings.
"""

from __future__ import annotations

import io
from datetime import datetime
from typing import Any

import matplotlib

matplotlib.use("Agg")  # headless backend — important for server use
import matplotlib.pyplot as plt
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)


# ---------------------------------------------------------------------------
# Styles
# ---------------------------------------------------------------------------

NEON_GREEN = colors.HexColor("#00ff9f")
DARK_BG    = colors.HexColor("#0a1410")
ALERT_RED  = colors.HexColor("#ff4757")
GOLD       = colors.HexColor("#ffb84d")
MUTED      = colors.HexColor("#5c8576")


def _styles() -> dict:
    base = getSampleStyleSheet()
    return {
        "classified": ParagraphStyle(
            "classified",
            parent=base["Normal"],
            fontName="Helvetica-Bold",
            fontSize=14,
            textColor=ALERT_RED,
            alignment=1,  # center
            spaceAfter=4,
        ),
        "h1": ParagraphStyle(
            "h1",
            parent=base["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=26,
            textColor=NEON_GREEN,
            alignment=1,
            spaceAfter=8,
        ),
        "h2": ParagraphStyle(
            "h2",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=14,
            textColor=NEON_GREEN,
            spaceBefore=14,
            spaceAfter=8,
            borderPadding=4,
        ),
        "body": ParagraphStyle(
            "body",
            parent=base["BodyText"],
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=colors.black,
            spaceAfter=6,
        ),
        "muted": ParagraphStyle(
            "muted",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=9,
            textColor=MUTED,
        ),
        "source": ParagraphStyle(
            "source",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.black,
            spaceAfter=4,
            leftIndent=12,
        ),
    }


# ---------------------------------------------------------------------------
# Sentiment chart
# ---------------------------------------------------------------------------

def _sentiment_chart_png(sentiment_records: list[dict[str, Any]]) -> bytes | None:
    if not sentiment_records:
        return None

    polarities = [s["polarity"] for s in sentiment_records]
    labels = [f"#{i+1}" for i in range(len(polarities))]

    fig, ax = plt.subplots(figsize=(6, 2.6), dpi=140)
    bar_colors = ["#00ff9f" if p > 0.15 else "#ff4757" if p < -0.15 else "#ffd700"
                  for p in polarities]
    ax.bar(labels, polarities, color=bar_colors, edgecolor="#0a1410")
    ax.axhline(0, color="#888", linewidth=0.8)
    ax.set_ylim(-1, 1)
    ax.set_ylabel("Polarity")
    ax.set_title("Sentiment Polarity by Sample", color="#0a1410", fontsize=11)
    ax.set_facecolor("#fafafa")
    fig.patch.set_facecolor("#ffffff")
    plt.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return buf.read()


# ---------------------------------------------------------------------------
# Page chrome
# ---------------------------------------------------------------------------

def _header_footer(canvas, doc):
    canvas.saveState()
    # Footer
    canvas.setFont("Helvetica-Oblique", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        2 * cm, 1.3 * cm,
        f"GHOST-EYE Intelligence Dossier · Page {doc.page} · "
        f"Generated {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"
    )
    # Top bar
    canvas.setStrokeColor(NEON_GREEN)
    canvas.setLineWidth(2)
    canvas.line(2 * cm, A4[1] - 1.3 * cm, A4[0] - 2 * cm, A4[1] - 1.3 * cm)
    canvas.setFillColor(ALERT_RED)
    canvas.setFont("Helvetica-Bold", 8)
    canvas.drawRightString(
        A4[0] - 2 * cm, A4[1] - 1.1 * cm,
        "CONFIDENTIAL · INTERNAL USE ONLY",
    )
    canvas.restoreState()


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def generate_pdf(
    target: str,
    report_text: str,
    findings: dict[str, Any],
) -> bytes:
    """Render a PDF dossier and return its bytes."""
    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=2 * cm, rightMargin=2 * cm,
        topMargin=2.2 * cm, bottomMargin=2 * cm,
        title="GHOST-EYE Intelligence Dossier",
        author="GHOST-EYE Autonomous OSINT Agent",
    )

    s = _styles()
    story = []

    # ---------- Cover ----------
    story.append(Spacer(1, 4 * cm))
    story.append(Paragraph("◤ CONFIDENTIAL ◢", s["classified"]))
    story.append(Spacer(1, 0.4 * cm))
    story.append(Paragraph("GHOST-EYE", s["h1"]))
    story.append(Paragraph("Intelligence Dossier", s["h1"]))
    story.append(Spacer(1, 1 * cm))

    meta_data = [
        ["Target:",        target],
        ["Generated:",     datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")],
        ["Sources used:",  str(len(findings.get("sources", [])))],
        ["Tools called:",  ", ".join(_tools_used(findings)) or "n/a"],
    ]
    t = Table(meta_data, colWidths=[4 * cm, 11 * cm])
    t.setStyle(TableStyle([
        ("FONTNAME",   (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE",   (0, 0), (-1, -1), 10),
        ("TEXTCOLOR",  (0, 0), (0, -1), MUTED),
        ("TEXTCOLOR",  (1, 0), (1, -1), colors.black),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
        ("LINEBELOW",  (0, 0), (-1, -1), 0.5, colors.HexColor("#dddddd")),
    ]))
    story.append(t)
    story.append(PageBreak())

    # ---------- Executive report ----------
    story.append(Paragraph("Executive Report", s["h2"]))
    for paragraph in report_text.split("\n\n"):
        line = paragraph.strip()
        if not line:
            continue
        # Render markdown-ish bold/headers naively
        if line.startswith("**") and line.endswith("**"):
            story.append(Paragraph(line.strip("*"), s["h2"]))
        elif line.startswith("#"):
            story.append(Paragraph(line.lstrip("# ").strip(), s["h2"]))
        else:
            story.append(Paragraph(_md_to_html(line), s["body"]))

    # ---------- Sentiment chart ----------
    sentiment_records = findings.get("sentiment", [])
    if sentiment_records:
        story.append(PageBreak())
        story.append(Paragraph("Sentiment Analysis", s["h2"]))
        png = _sentiment_chart_png(sentiment_records)
        if png:
            img = Image(io.BytesIO(png), width=16 * cm, height=7 * cm)
            story.append(img)
            story.append(Spacer(1, 0.3 * cm))
        for i, rec in enumerate(sentiment_records, 1):
            story.append(Paragraph(
                f"<b>#{i} {rec['label']}</b> "
                f"(polarity {rec['polarity']:+.2f}, subjectivity {rec['subjectivity']:.2f})",
                s["body"],
            ))
            story.append(Paragraph(_md_to_html(rec.get("text_sample", "")), s["source"]))

    # ---------- Breach exposure ----------
    breaches = findings.get("breaches", [])
    if breaches:
        story.append(PageBreak())
        story.append(Paragraph("Breach Exposure", s["h2"]))
        for b in breaches:
            target_label = b.get("target", "(unknown)")
            result = b.get("result")
            if isinstance(result, dict) and result.get("breached"):
                lines = [f"<b>{target_label}</b>: exposed in:"]
                for br in result.get("breaches", [])[:8]:
                    lines.append(
                        f"&nbsp;&nbsp;• <b>{br.get('Name')}</b> "
                        f"({br.get('BreachDate')}, "
                        f"{br.get('PwnCount', 0):,} accounts)"
                    )
                story.append(Paragraph("<br/>".join(lines), s["body"]))
            elif isinstance(result, dict) and result.get("pwned"):
                story.append(Paragraph(
                    f"Password seen {result.get('count', 0):,} times in known breaches.",
                    s["body"],
                ))
            else:
                story.append(Paragraph(
                    f"<b>{target_label}</b>: no breach record found "
                    f"(or check unavailable).",
                    s["body"],
                ))

    # ---------- Wayback snapshots ----------
    snapshots = findings.get("snapshots", [])
    if snapshots:
        story.append(Paragraph("Historical Snapshots (Wayback)", s["h2"]))
        for snap in snapshots:
            if snap.get("available"):
                story.append(Paragraph(
                    f"<b>{snap['url']}</b><br/>Captured: {snap['timestamp']}<br/>"
                    f"<font color='#1a73e8'>{snap['snapshot_url']}</font>",
                    s["source"],
                ))
            else:
                story.append(Paragraph(
                    f"<b>{snap['url']}</b> — no snapshot available.",
                    s["source"],
                ))

    # ---------- Sources ----------
    sources = findings.get("sources", [])
    if sources:
        story.append(PageBreak())
        story.append(Paragraph("Sources", s["h2"]))
        for i, src in enumerate(sources, 1):
            story.append(Paragraph(
                f"<b>[{i}]</b> {src.get('title','(untitled)')}<br/>"
                f"<font color='#1a73e8'>{src.get('url','')}</font>",
                s["source"],
            ))

    # Build
    doc.build(story, onFirstPage=_header_footer, onLaterPages=_header_footer)
    buf.seek(0)
    return buf.read()


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _tools_used(findings: dict[str, Any]) -> list[str]:
    used = []
    if findings.get("sources"):   used.append("deep_web_search")
    if findings.get("sentiment"): used.append("analyze_sentiment")
    if findings.get("breaches"):  used.append("check_breach_exposure")
    if findings.get("snapshots"): used.append("wayback_snapshot")
    if findings.get("entities"):  used.append("knowledge_graph")
    return used


def _md_to_html(text: str) -> str:
    """Tiny markdown → ReportLab-compatible inline HTML."""
    out = text
    # Bold
    while "**" in out:
        out = out.replace("**", "<b>", 1)
        if "**" in out:
            out = out.replace("**", "</b>", 1)
    # Italic
    while "_" in out and out.count("_") >= 2:
        out = out.replace("_", "<i>", 1)
        out = out.replace("_", "</i>", 1)
    return out
