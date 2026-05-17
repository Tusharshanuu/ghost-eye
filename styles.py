"""
GHOST-EYE — styles module.

All custom HTML/CSS for the cyber-terminal aesthetic lives here.
Imported by app.py and injected via st.markdown(..., unsafe_allow_html=True).
"""


def get_css() -> str:
    """Return the full cyber-terminal stylesheet as one string."""
    return """
    <style>
    /* ===================================================================
       GHOST-EYE  ::  Cyber Terminal aesthetic
       Neon-green-on-black, monospace, CRT scanlines, glitch headers
       =================================================================== */

    @import url('https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@300;400;500;700&family=Share+Tech+Mono&display=swap');

    /* ---------- Reset Streamlit chrome ---------- */
    #MainMenu, header[data-testid="stHeader"], footer { visibility: hidden; }
    .stDeployButton { display: none !important; }
    [data-testid="stToolbar"] { display: none !important; }

    /* ---------- Global background ---------- */
    .stApp {
        background: #050807;
        color: #00ff9f;
        font-family: 'JetBrains Mono', 'Share Tech Mono', monospace;
    }

    /* Subtle scanline overlay for that CRT feel */
    .stApp::before {
        content: "";
        position: fixed;
        inset: 0;
        background: repeating-linear-gradient(
            0deg,
            rgba(0, 255, 159, 0.03) 0px,
            rgba(0, 255, 159, 0.03) 1px,
            transparent 1px,
            transparent 3px
        );
        pointer-events: none;
        z-index: 1;
    }

    /* Faint vignette */
    .stApp::after {
        content: "";
        position: fixed;
        inset: 0;
        background: radial-gradient(ellipse at center, transparent 40%, rgba(0,0,0,0.65) 100%);
        pointer-events: none;
        z-index: 1;
    }

    .main .block-container {
        padding-top: 1.5rem;
        padding-bottom: 3rem;
        max-width: 1200px;
        position: relative;
        z-index: 2;
    }

    /* ---------- Headings ---------- */
    h1, h2, h3, h4, h5 {
        color: #00ff9f !important;
        font-family: 'Share Tech Mono', monospace !important;
        letter-spacing: 0.05em;
        text-shadow: 0 0 10px rgba(0, 255, 159, 0.5);
    }
    h1 { font-size: 2.4rem !important; }

    /* ---------- The masthead banner ---------- */
    .ge-banner {
        border: 1px solid #00ff9f;
        padding: 18px 24px;
        margin-bottom: 24px;
        background: linear-gradient(90deg, rgba(0,255,159,0.05) 0%, transparent 100%);
        position: relative;
    }
    .ge-banner::before {
        content: "● REC";
        position: absolute;
        top: 8px; right: 14px;
        color: #ff4757;
        font-size: 11px;
        letter-spacing: 0.1em;
        animation: rec-blink 1.5s ease-in-out infinite;
    }
    @keyframes rec-blink {
        0%, 100% { opacity: 1; }
        50%      { opacity: 0.2; }
    }
    .ge-banner-title {
        font-family: 'Share Tech Mono', monospace;
        font-size: 32px;
        font-weight: 700;
        color: #00ff9f;
        letter-spacing: 0.1em;
        margin: 0;
        text-shadow: 0 0 14px rgba(0,255,159,0.6);
    }
    .ge-banner-subtitle {
        color: #5cffc4;
        font-size: 12px;
        letter-spacing: 0.18em;
        margin-top: 6px;
        opacity: 0.7;
    }
    .ge-banner-meta {
        display: flex; gap: 18px;
        margin-top: 12px;
        font-size: 11px;
        color: #5cffc4;
        opacity: 0.7;
        letter-spacing: 0.1em;
    }
    .ge-banner-meta span { display: flex; align-items: center; gap: 6px; }
    .ge-banner-meta .dot {
        width: 6px; height: 6px;
        background: #00ff9f;
        border-radius: 50%;
        box-shadow: 0 0 6px #00ff9f;
        animation: pulse 2s ease-in-out infinite;
    }
    @keyframes pulse {
        0%, 100% { opacity: 1; transform: scale(1); }
        50%      { opacity: 0.4; transform: scale(0.8); }
    }

    /* ---------- Glitch effect (used by app.py for the title) ---------- */
    .glitch {
        position: relative;
        display: inline-block;
    }
    .glitch::before, .glitch::after {
        content: attr(data-text);
        position: absolute;
        left: 0; top: 0;
        width: 100%;
        overflow: hidden;
    }
    .glitch::before {
        color: #ff007a;
        animation: glitch-1 3s infinite linear alternate-reverse;
        clip-path: inset(0 0 70% 0);
    }
    .glitch::after {
        color: #00d4ff;
        animation: glitch-2 2.4s infinite linear alternate-reverse;
        clip-path: inset(70% 0 0 0);
    }
    @keyframes glitch-1 {
        0%, 100% { transform: translate(0); }
        20%      { transform: translate(-2px, 1px); }
        40%      { transform: translate(-1px, -1px); }
        60%      { transform: translate(1px, 2px); }
        80%      { transform: translate(2px, -1px); }
    }
    @keyframes glitch-2 {
        0%, 100% { transform: translate(0); }
        20%      { transform: translate(2px, -1px); }
        40%      { transform: translate(1px, 1px); }
        60%      { transform: translate(-1px, -2px); }
        80%      { transform: translate(-2px, 1px); }
    }

    /* ---------- Input box ---------- */
    .stTextInput input,
    .stTextArea textarea,
    .stSelectbox > div > div {
        background: #0a1410 !important;
        border: 1px solid #00ff9f !important;
        border-radius: 0 !important;
        color: #00ff9f !important;
        font-family: 'JetBrains Mono', monospace !important;
        caret-color: #00ff9f;
    }
    .stTextInput input:focus,
    .stTextArea textarea:focus {
        box-shadow: 0 0 12px rgba(0,255,159,0.4) !important;
        outline: none !important;
    }
    .stTextInput label,
    .stTextArea label,
    .stSelectbox label,
    .stRadio label {
        color: #5cffc4 !important;
        font-size: 11px !important;
        letter-spacing: 0.2em;
        text-transform: uppercase;
    }

    /* ---------- Buttons ---------- */
    .stButton > button {
        background: transparent !important;
        color: #00ff9f !important;
        border: 1px solid #00ff9f !important;
        border-radius: 0 !important;
        font-family: 'Share Tech Mono', monospace !important;
        font-weight: 500 !important;
        letter-spacing: 0.18em !important;
        text-transform: uppercase !important;
        padding: 12px 28px !important;
        transition: all 0.15s ease !important;
        position: relative;
    }
    .stButton > button:hover {
        background: #00ff9f !important;
        color: #050807 !important;
        box-shadow: 0 0 22px rgba(0,255,159,0.7) !important;
    }
    .stButton > button:active { transform: scale(0.98); }

    .stDownloadButton > button {
        background: transparent !important;
        color: #ffb84d !important;
        border: 1px solid #ffb84d !important;
        border-radius: 0 !important;
        font-family: 'Share Tech Mono', monospace !important;
        letter-spacing: 0.15em !important;
        text-transform: uppercase !important;
    }
    .stDownloadButton > button:hover {
        background: #ffb84d !important;
        color: #050807 !important;
    }

    /* ---------- Sidebar ---------- */
    section[data-testid="stSidebar"] {
        background: #030504 !important;
        border-right: 1px solid #00ff9f33;
    }
    section[data-testid="stSidebar"] * { color: #00ff9f !important; }

    /* ---------- Terminal log box ---------- */
    .terminal-window {
        background: #020403;
        border: 1px solid #00ff9f;
        padding: 0;
        margin: 16px 0;
        font-family: 'JetBrains Mono', monospace;
        font-size: 13px;
        min-height: 320px;
        max-height: 520px;
        overflow-y: auto;
    }
    .terminal-titlebar {
        background: #0a1410;
        border-bottom: 1px solid #00ff9f33;
        padding: 6px 14px;
        display: flex;
        align-items: center;
        gap: 8px;
        position: sticky;
        top: 0;
        z-index: 5;
    }
    .terminal-titlebar .dot {
        width: 10px; height: 10px; border-radius: 50%;
    }
    .terminal-titlebar .dot.r { background: #ff5f56; }
    .terminal-titlebar .dot.y { background: #ffbd2e; }
    .terminal-titlebar .dot.g { background: #27c93f; }
    .terminal-titlebar .title {
        margin-left: 10px;
        font-size: 11px;
        color: #5cffc4;
        letter-spacing: 0.15em;
    }
    .terminal-body { padding: 14px 18px; }
    .terminal-line {
        margin: 2px 0;
        line-height: 1.5;
        white-space: pre-wrap;
        word-break: break-word;
        animation: line-in 0.2s ease both;
    }
    @keyframes line-in {
        from { opacity: 0; transform: translateX(-4px); }
        to   { opacity: 1; transform: translateX(0); }
    }
    .terminal-line .ts    { color: #5cffc4; opacity: 0.55; }
    .terminal-line .tag   { color: #ffb84d; font-weight: 700; }
    .terminal-line .tag-system { color: #5cffc4; }
    .terminal-line .tag-agent  { color: #00d4ff; }
    .terminal-line .tag-tool   { color: #ff7eb3; }
    .terminal-line .tag-result { color: #00ff9f; }
    .terminal-line .tag-error  { color: #ff4757; }
    .terminal-line .tag-done   { color: #ffd700; }
    .terminal-cursor {
        display: inline-block;
        width: 8px; height: 14px;
        background: #00ff9f;
        animation: blink 1s steps(2) infinite;
        vertical-align: middle;
    }
    @keyframes blink { 0%, 50% { opacity: 1; } 51%, 100% { opacity: 0; } }

    .terminal-window::-webkit-scrollbar { width: 8px; }
    .terminal-window::-webkit-scrollbar-track { background: #020403; }
    .terminal-window::-webkit-scrollbar-thumb { background: #00ff9f44; }

    /* ---------- Dashboard cards ---------- */
    .ge-card {
        border: 1px solid #00ff9f44;
        background: rgba(0, 255, 159, 0.02);
        padding: 18px 22px;
        margin-bottom: 14px;
        position: relative;
    }
    .ge-card::before {
        content: "[" attr(data-label) "]";
        position: absolute;
        top: -10px; left: 14px;
        background: #050807;
        padding: 0 8px;
        font-size: 10px;
        color: #5cffc4;
        letter-spacing: 0.2em;
    }
    .ge-card h4 {
        margin: 0 0 12px 0 !important;
        font-size: 15px !important;
        color: #00ff9f !important;
    }
    .ge-card p, .ge-card li { color: #c2ffe8; font-size: 13px; line-height: 1.55; }
    .ge-card a { color: #00d4ff; text-decoration: underline dotted; }

    .ge-metric {
        display: inline-block;
        margin-right: 28px;
        margin-bottom: 8px;
    }
    .ge-metric .label {
        font-size: 10px;
        color: #5cffc4;
        letter-spacing: 0.18em;
        text-transform: uppercase;
        display: block;
    }
    .ge-metric .value {
        font-family: 'Share Tech Mono', monospace;
        font-size: 28px;
        color: #00ff9f;
        text-shadow: 0 0 8px rgba(0,255,159,0.4);
    }

    /* ---------- Sentiment badge ---------- */
    .sentiment-pill {
        display: inline-block;
        padding: 4px 14px;
        border: 1px solid currentColor;
        font-size: 12px;
        letter-spacing: 0.15em;
        text-transform: uppercase;
    }
    .sentiment-positive { color: #00ff9f; }
    .sentiment-neutral  { color: #ffd700; }
    .sentiment-negative { color: #ff4757; }

    /* ---------- Classified stamp ---------- */
    .classified {
        display: inline-block;
        border: 2px solid #ff4757;
        color: #ff4757;
        padding: 4px 14px;
        font-family: 'Share Tech Mono', monospace;
        letter-spacing: 0.3em;
        font-size: 12px;
        transform: rotate(-2deg);
        margin-bottom: 16px;
    }

    /* ---------- Tabs ---------- */
    .stTabs [data-baseweb="tab-list"] {
        gap: 0;
        background: transparent;
        border-bottom: 1px solid #00ff9f33;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent !important;
        border: 1px solid transparent !important;
        border-bottom: none !important;
        border-radius: 0 !important;
        color: #5cffc4 !important;
        font-family: 'Share Tech Mono', monospace !important;
        letter-spacing: 0.12em !important;
        padding: 10px 22px !important;
    }
    .stTabs [aria-selected="true"] {
        color: #00ff9f !important;
        border-color: #00ff9f !important;
        background: rgba(0,255,159,0.05) !important;
    }

    /* ---------- Expander ---------- */
    .streamlit-expanderHeader,
    [data-testid="stExpander"] summary {
        background: transparent !important;
        border: 1px solid #00ff9f44 !important;
        border-radius: 0 !important;
        color: #00ff9f !important;
        font-family: 'JetBrains Mono', monospace !important;
    }

    /* ---------- Progress bar (scanning) ---------- */
    .scan-bar {
        height: 4px;
        background: #0a1410;
        border: 1px solid #00ff9f44;
        position: relative;
        overflow: hidden;
        margin: 12px 0 20px;
    }
    .scan-bar::after {
        content: "";
        position: absolute;
        top: 0; left: -30%;
        width: 30%; height: 100%;
        background: linear-gradient(90deg, transparent 0%, #00ff9f 50%, transparent 100%);
        animation: scan-sweep 1.6s linear infinite;
    }
    @keyframes scan-sweep {
        to { left: 100%; }
    }

    /* Mute alerts to match aesthetic */
    .stAlert {
        background: rgba(0,255,159,0.05) !important;
        border: 1px solid #00ff9f !important;
        color: #c2ffe8 !important;
    }
    </style>
    """


def banner_html() -> str:
    """The top GHOST-EYE banner. Drop into st.markdown()."""
    return """
    <div class="ge-banner">
        <div class="ge-banner-title">
            <span class="glitch" data-text="GHOST-EYE">GHOST-EYE</span>
        </div>
        <div class="ge-banner-subtitle">
            AUTONOMOUS OSINT INTELLIGENCE AGENT &nbsp;//&nbsp; v1.0
        </div>
        <div class="ge-banner-meta">
            <span><span class="dot"></span>SYSTEM ONLINE</span>
            <span>ENCRYPTION: AES-256</span>
            <span>CLEARANCE: AUTHORIZED</span>
        </div>
    </div>
    """


def terminal_header() -> str:
    """Open the terminal window — call before streaming lines."""
    return """
    <div class="terminal-window">
        <div class="terminal-titlebar">
            <span class="dot r"></span>
            <span class="dot y"></span>
            <span class="dot g"></span>
            <span class="title">ghost-eye@operations:~/investigation</span>
        </div>
        <div class="terminal-body">
    """


def terminal_footer(show_cursor: bool = True) -> str:
    """Close the terminal window."""
    cursor = '<span class="terminal-cursor"></span>' if show_cursor else ""
    return f"""<div class="terminal-line">{cursor}</div></div></div>"""


def render_line(tag: str, message: str, timestamp: str) -> str:
    """Render one terminal line. `tag` ∈ system|agent|tool|result|error|done."""
    css_class = f"tag-{tag.lower()}"
    escaped = (message
               .replace("&", "&amp;")
               .replace("<", "&lt;")
               .replace(">", "&gt;"))
    return (
        f'<div class="terminal-line">'
        f'<span class="ts">[{timestamp}]</span> '
        f'<span class="tag {css_class}">[{tag.upper()}]</span> '
        f'{escaped}</div>'
    )
