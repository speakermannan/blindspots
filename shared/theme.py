"""
Unified Theme for Blindspots Suite

Design principles:
- Dark theme (CTO-demo ready, reduces eye strain)
- WCAG AA compliant contrast ratios
- CSS custom properties for consistency
- Minimal, professional aesthetic
"""

import streamlit as st

# Theme configuration constants
THEME = {
    # Colors
    "bg_base": "#0e1117",
    "bg_elevated": "#1a1d24",
    "bg_card": "#21262d",
    "bg_hover": "#2d333b",

    # Text
    "text_primary": "#f0f2f5",
    "text_secondary": "#9ca3af",
    "text_muted": "#6b7280",

    # Accents
    "accent_blue": "#60a5fa",
    "accent_green": "#4ade80",
    "accent_amber": "#fbbf24",
    "accent_orange": "#fb923c",
    "accent_red": "#f87171",
    "accent_purple": "#a78bfa",

    # Navigation
    "nav_active": "#3b82f6",
    "nav_inactive": "#6b7280",
}


def inject_theme():
    """Inject the unified CSS theme into the Streamlit app."""
    st.markdown("""
<style>
    /* ========================================
       BLINDSPOTS UNIFIED DESIGN SYSTEM
       ======================================== */

    /* CSS Custom Properties */
    :root {
        /* Surfaces */
        --surface-base: #0e1117;
        --surface-elevated: #1a1d24;
        --surface-card: #21262d;
        --surface-hover: #2d333b;
        --surface-overlay: rgba(0, 0, 0, 0.5);

        /* Text - WCAG AA compliant */
        --text-primary: #f0f2f5;
        --text-secondary: #9ca3af;
        --text-muted: #6b7280;

        /* Semantic Colors */
        --accent-blue: #60a5fa;
        --accent-green: #4ade80;
        --accent-amber: #fbbf24;
        --accent-orange: #fb923c;
        --accent-red: #f87171;
        --accent-purple: #a78bfa;

        /* Semantic Surfaces */
        --surface-info: rgba(59, 130, 246, 0.12);
        --surface-success: rgba(34, 197, 94, 0.12);
        --surface-warning: rgba(245, 158, 11, 0.12);
        --surface-error: rgba(239, 68, 68, 0.12);

        /* Borders */
        --border-subtle: #30363d;
        --border-default: #3d444d;
        --border-focus: #60a5fa;

        /* Spacing */
        --space-xs: 0.25rem;
        --space-sm: 0.5rem;
        --space-md: 1rem;
        --space-lg: 1.5rem;
        --space-xl: 2rem;
        --space-2xl: 3rem;

        /* Typography */
        --font-xs: 0.75rem;
        --font-sm: 0.875rem;
        --font-base: 1rem;
        --font-lg: 1.125rem;
        --font-xl: 1.25rem;
        --font-2xl: 1.5rem;
        --font-3xl: 2rem;

        /* Radii */
        --radius-sm: 4px;
        --radius-md: 6px;
        --radius-lg: 8px;
        --radius-xl: 12px;

        /* Shadows */
        --shadow-sm: 0 1px 2px rgba(0, 0, 0, 0.2);
        --shadow-md: 0 4px 6px rgba(0, 0, 0, 0.3);
        --shadow-lg: 0 10px 15px rgba(0, 0, 0, 0.4);
    }

    /* ========================================
       BASE STYLES
       ======================================== */

    .stApp {
        background-color: var(--surface-base);
    }

    /* Hide default Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Main container */
    .main .block-container {
        padding-top: var(--space-lg);
        padding-bottom: var(--space-2xl);
        max-width: 1400px;
    }

    /* ========================================
       TYPOGRAPHY
       ======================================== */

    h1, h2, h3, h4, h5, h6 {
        color: var(--text-primary) !important;
        font-weight: 600;
        letter-spacing: -0.01em;
    }

    h1 { font-size: var(--font-3xl) !important; }
    h2 { font-size: var(--font-2xl) !important; }
    h3 { font-size: var(--font-xl) !important; }

    p, span, div, label {
        color: var(--text-secondary);
    }

    /* ========================================
       SIDEBAR
       ======================================== */

    [data-testid="stSidebar"] {
        background-color: var(--surface-elevated);
        border-right: 1px solid var(--border-subtle);
    }

    [data-testid="stSidebar"] h1,
    [data-testid="stSidebar"] h2,
    [data-testid="stSidebar"] h3 {
        color: var(--text-primary) !important;
    }

    /* ========================================
       NAVIGATION TABS
       ======================================== */

    .stTabs [data-baseweb="tab-list"] {
        gap: var(--space-xs);
        background-color: var(--surface-elevated);
        padding: var(--space-xs);
        border-radius: var(--radius-lg);
        border: 1px solid var(--border-subtle);
    }

    .stTabs [data-baseweb="tab"] {
        background-color: transparent;
        color: var(--text-muted);
        border-radius: var(--radius-md);
        padding: var(--space-sm) var(--space-lg);
        font-weight: 500;
        border: none;
    }

    .stTabs [data-baseweb="tab"]:hover {
        background-color: var(--surface-hover);
        color: var(--text-primary);
    }

    .stTabs [aria-selected="true"] {
        background-color: var(--surface-card) !important;
        color: var(--text-primary) !important;
        border: 1px solid var(--border-default) !important;
    }

    .stTabs [data-baseweb="tab-highlight"] {
        display: none;
    }

    .stTabs [data-baseweb="tab-border"] {
        display: none;
    }

    /* ========================================
       CARDS & CONTAINERS
       ======================================== */

    .metric-card {
        background-color: var(--surface-card);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-lg);
        padding: var(--space-md);
    }

    .stMetric {
        background-color: var(--surface-card);
        padding: var(--space-md);
        border-radius: var(--radius-lg);
        border: 1px solid var(--border-subtle);
    }

    .stMetric label {
        color: var(--text-muted) !important;
        font-size: var(--font-sm) !important;
        text-transform: uppercase;
        letter-spacing: 0.05em;
    }

    .stMetric [data-testid="stMetricValue"] {
        color: var(--text-primary) !important;
        font-size: var(--font-2xl) !important;
        font-weight: 600;
    }

    /* ========================================
       EXPANDERS
       ======================================== */

    .streamlit-expanderHeader {
        background-color: var(--surface-card);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-md);
        color: var(--text-primary);
        font-weight: 500;
    }

    .streamlit-expanderContent {
        background-color: var(--surface-elevated);
        border: 1px solid var(--border-subtle);
        border-top: none;
        border-radius: 0 0 var(--radius-md) var(--radius-md);
    }

    /* ========================================
       BUTTONS
       ======================================== */

    .stButton > button {
        background-color: var(--accent-blue);
        color: white;
        border: none;
        border-radius: var(--radius-md);
        padding: var(--space-sm) var(--space-lg);
        font-weight: 500;
        transition: all 0.15s ease;
    }

    .stButton > button:hover {
        background-color: #3b82f6;
        transform: translateY(-1px);
    }

    .stButton > button:active {
        transform: translateY(0);
    }

    /* Secondary button style */
    .stButton > button[kind="secondary"] {
        background-color: var(--surface-card);
        color: var(--text-primary);
        border: 1px solid var(--border-default);
    }

    /* ========================================
       INPUTS
       ======================================== */

    .stTextInput > div > div > input,
    .stTextArea > div > div > textarea,
    .stSelectbox > div > div > div {
        background-color: var(--surface-card);
        color: var(--text-primary);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-md);
    }

    .stTextInput > div > div > input:focus,
    .stTextArea > div > div > textarea:focus {
        border-color: var(--border-focus);
        box-shadow: 0 0 0 2px rgba(96, 165, 250, 0.2);
    }

    /* ========================================
       TABLES
       ======================================== */

    .stDataFrame {
        background-color: var(--surface-card);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-lg);
    }

    .stDataFrame thead th {
        background-color: var(--surface-elevated) !important;
        color: var(--text-primary) !important;
        font-weight: 600;
        text-transform: uppercase;
        font-size: var(--font-xs);
        letter-spacing: 0.05em;
    }

    .stDataFrame tbody td {
        color: var(--text-secondary) !important;
        border-color: var(--border-subtle) !important;
    }

    /* ========================================
       ALERTS & NOTICES
       ======================================== */

    .governance-notice {
        background-color: var(--surface-info);
        border: 1px solid rgba(96, 165, 250, 0.3);
        border-left: 4px solid var(--accent-blue);
        border-radius: 0 var(--radius-md) var(--radius-md) 0;
        padding: var(--space-md) var(--space-lg);
        margin: var(--space-md) 0 var(--space-xl) 0;
    }

    .governance-notice-title {
        color: var(--accent-blue);
        font-weight: 600;
        font-size: var(--font-base);
        margin-bottom: var(--space-xs);
        display: flex;
        align-items: center;
        gap: var(--space-sm);
    }

    .governance-notice-content {
        color: var(--text-secondary);
        font-size: var(--font-sm);
        line-height: 1.6;
        margin: 0;
    }

    .governance-notice-content strong {
        color: var(--text-primary);
    }

    /* ========================================
       STATUS INDICATORS
       ======================================== */

    .status-badge {
        display: inline-flex;
        align-items: center;
        gap: var(--space-xs);
        padding: var(--space-xs) var(--space-sm);
        border-radius: var(--radius-sm);
        font-size: var(--font-xs);
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }

    .status-enabled {
        background-color: var(--surface-success);
        color: var(--accent-green);
    }

    .status-disabled {
        background-color: var(--surface-card);
        color: var(--text-muted);
    }

    .status-warning {
        background-color: var(--surface-warning);
        color: var(--accent-amber);
    }

    .status-error {
        background-color: var(--surface-error);
        color: var(--accent-red);
    }

    /* ========================================
       RISK INDICATORS
       ======================================== */

    .risk-low { color: var(--accent-green); font-weight: 600; }
    .risk-medium { color: var(--accent-amber); font-weight: 600; }
    .risk-high { color: var(--accent-orange); font-weight: 600; }
    .risk-critical { color: var(--accent-red); font-weight: 600; }

    /* ========================================
       SECTION HEADERS
       ======================================== */

    .section-label {
        color: var(--text-muted);
        font-size: var(--font-xs);
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: var(--space-sm);
        padding-bottom: var(--space-xs);
        border-bottom: 1px solid var(--border-subtle);
    }

    /* ========================================
       AUDIT TRAIL
       ======================================== */

    .audit-section {
        background-color: var(--surface-elevated);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-lg);
        padding: var(--space-md);
        font-family: 'Monaco', 'Menlo', monospace;
        font-size: var(--font-sm);
    }

    .audit-section code {
        background-color: var(--surface-card);
        padding: var(--space-xs) var(--space-sm);
        border-radius: var(--radius-sm);
        color: var(--accent-purple);
    }

    /* ========================================
       AI NARRATIVE SECTION
       ======================================== */

    .ai-narrative {
        background-color: rgba(167, 139, 250, 0.08);
        border: 1px solid rgba(167, 139, 250, 0.2);
        border-left: 4px solid var(--accent-purple);
        border-radius: 0 var(--radius-md) var(--radius-md) 0;
        padding: var(--space-md);
        margin-top: var(--space-md);
    }

    .ai-narrative-label {
        color: var(--accent-purple);
        font-size: var(--font-xs);
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.08em;
        margin-bottom: var(--space-sm);
    }

    .ai-narrative-content {
        color: var(--text-secondary);
        font-size: var(--font-sm);
        line-height: 1.7;
    }

    /* ========================================
       CONFIDENCE INDICATOR
       ======================================== */

    .confidence-bar {
        height: 8px;
        background-color: var(--surface-card);
        border-radius: var(--radius-sm);
        overflow: hidden;
        margin-top: var(--space-xs);
    }

    .confidence-fill {
        height: 100%;
        border-radius: var(--radius-sm);
        transition: width 0.3s ease;
    }

    .confidence-high { background-color: var(--accent-green); }
    .confidence-medium { background-color: var(--accent-amber); }
    .confidence-low { background-color: var(--accent-red); }

    /* ========================================
       SAMPLE DATA SELECTOR
       ======================================== */

    .sample-card {
        background-color: var(--surface-card);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-lg);
        padding: var(--space-md);
        cursor: pointer;
        transition: all 0.15s ease;
    }

    .sample-card:hover {
        border-color: var(--accent-blue);
        background-color: var(--surface-hover);
    }

    .sample-card-selected {
        border-color: var(--accent-blue);
        background-color: var(--surface-info);
    }

    /* ========================================
       OVERVIEW PAGE
       ======================================== */

    .overview-hero {
        background: linear-gradient(135deg,
            rgba(59, 130, 246, 0.1) 0%,
            rgba(167, 139, 250, 0.1) 100%);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-xl);
        padding: var(--space-2xl);
        text-align: center;
        margin-bottom: var(--space-xl);
    }

    .overview-hero h1 {
        font-size: var(--font-3xl) !important;
        margin-bottom: var(--space-md);
    }

    .overview-hero p {
        color: var(--text-secondary);
        font-size: var(--font-lg);
        max-width: 600px;
        margin: 0 auto;
    }

    .module-card {
        background-color: var(--surface-card);
        border: 1px solid var(--border-subtle);
        border-radius: var(--radius-lg);
        padding: var(--space-lg);
        height: 100%;
        transition: all 0.15s ease;
    }

    .module-card:hover {
        border-color: var(--border-default);
        transform: translateY(-2px);
    }

    .module-card h3 {
        margin-bottom: var(--space-sm);
    }

    .module-card p {
        color: var(--text-secondary);
        font-size: var(--font-sm);
        line-height: 1.6;
    }

    .module-tag {
        display: inline-block;
        background-color: var(--surface-info);
        color: var(--accent-blue);
        font-size: var(--font-xs);
        font-weight: 500;
        padding: var(--space-xs) var(--space-sm);
        border-radius: var(--radius-sm);
        margin-bottom: var(--space-sm);
    }

    /* ========================================
       SCROLLBAR STYLING
       ======================================== */

    ::-webkit-scrollbar {
        width: 8px;
        height: 8px;
    }

    ::-webkit-scrollbar-track {
        background: var(--surface-elevated);
    }

    ::-webkit-scrollbar-thumb {
        background: var(--border-default);
        border-radius: 4px;
    }

    ::-webkit-scrollbar-thumb:hover {
        background: var(--text-muted);
    }
</style>
""", unsafe_allow_html=True)
