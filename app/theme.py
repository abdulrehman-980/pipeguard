"""PIPEGUARD visual layer: colours, CSS, page furniture, number formatting and the Plotly template.

Presentation only. No engineering calculation lives in this file, so the look of the
application can be changed without touching the validated calculation core.
"""

from __future__ import annotations

import html
import math

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# --- colours ------------------------------------------------------------------
# Interface: pipeline-steel navy, coating teal, anode-copper accent.
NAVY, NAVY_2, STEEL, LINE, PAPER = "#0c1f33", "#163a5c", "#52606e", "#d5dde6", "#f4f6f9"
COPPER, TEAL = "#c0692a", "#0f8b8d"
# Charts: validated categorical palette (order fixed) and status colours.
BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
GOOD, WARNING, SERIOUS, CRITICAL = "#0aac23", "#fbb315", "#f18a59", "#dc3c3d"
GREY = "#8a8a8a"
FONT = '"Source Sans Pro", "Source Sans 3", "Segoe UI", Roboto, Helvetica, Arial, sans-serif'
MINUS = "−"

_ICON_PATHS = {
    # pipe cross-section with protective shield = the brand
    "logo": '<path d="M12 2.5 4.5 5.5v6c0 4.7 3.2 8.6 7.5 10 4.3-1.4 7.5-5.3 7.5-10v-6z"/>'
            '<circle cx="12" cy="11.5" r="4.2"/><circle cx="12" cy="11.5" r="2.1"/>',
    "overview": '<rect x="3" y="3" width="7.5" height="7.5" rx="1.5"/><rect x="13.5" y="3" width="7.5" '
                'height="7.5" rx="1.5"/><rect x="3" y="13.5" width="7.5" height="7.5" rx="1.5"/>'
                '<rect x="13.5" y="13.5" width="7.5" height="7.5" rx="1.5"/>',
    # sacrificial anode feeding current into the pipe
    "anode": '<path d="M13 2 6 13h5l-1 9 7-11h-5z"/>',
    # pipe-to-soil potential: voltmeter dial
    "gauge": '<path d="M4.5 17.5a8.5 8.5 0 1 1 15 0"/><path d="M12 13.5 15.5 8"/><circle cx="12" cy="14" r="1.3"/>'
             '<path d="M7 18.5h10"/>',
    # corrosion pit in a wall section
    "corrosion": '<path d="M3 7h18"/><path d="M3 17h5.5c.8 0 1.2-.6 1.5-1.3l.8-2.2c.4-1 1.9-1 2.3 0l.8 2.2'
                 'c.3.7.7 1.3 1.5 1.3H21"/><path d="M7 11.2v.01M12 10v.01M17 11.5v.01"/>',
    # pipe with defect and an hourglass = remaining life
    "life": '<path d="M7 3h10M7 21h10"/><path d="M8 3c0 4 4 5.5 4 9s-4 5-4 9M16 3c0 4-4 5.5-4 9s4 5 4 9"/>'
            '<path d="M10 18.5h4"/>',
    # Weibull/normal curve with exceedance tail
    "prob": '<path d="M3 20h18"/><path d="M3.5 19c3 0 4-13 8.5-13s5.5 13 8.5 13"/><path d="M16 19v-5.5M18 19v-3"/>',
    "check": '<path d="M12 2.5 4.5 5.5v6c0 4.7 3.2 8.6 7.5 10 4.3-1.4 7.5-5.3 7.5-10v-6z"/><path d="m8.5 12 2.5 2.5 4.5-5"/>',
    "history": '<path d="M3.5 12a8.5 8.5 0 1 0 2.5-6"/><path d="M3.5 3.5V8H8"/><path d="M12 7.5V12l3 2"/>',
    "warn": '<path d="M12 3 2.5 20h19z"/><path d="M12 10v4.5M12 17.2v.01"/>',
    "ok": '<circle cx="12" cy="12" r="9"/><path d="m8 12.3 2.8 2.7L16 9.5"/>',
    "bad": '<circle cx="12" cy="12" r="9"/><path d="m9 9 6 6M15 9l-6 6"/>',
    "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v5.5M12 7.8v.01"/>',
}


def icon(name: str, size: int = 22, color: str = "currentColor", width: float = 1.8) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" '
            f'fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{_ICON_PATHS[name]}</svg>')


# --- number formatting ----------------------------------------------------------
def num(x: float, nd: int = 2, sign: bool = False) -> str:
    """Fixed decimals, thousands separator, true minus sign, ∞ for unbounded results."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    if isinstance(x, float) and math.isinf(x):
        return "∞" if x > 0 else MINUS + "∞"
    s = f"{x:+,.{nd}f}" if sign else f"{x:,.{nd}f}"
    return s.replace("-", MINUS)


def sig(x: float, n: int = 3) -> str:
    """n significant figures (no scientific notation for ordinary engineering magnitudes)."""
    if x is None or (isinstance(x, float) and (math.isnan(x) or math.isinf(x))):
        return num(x)
    if x == 0:
        return "0"
    nd = max(n - 1 - int(math.floor(math.log10(abs(x)))), 0)
    return num(round(x, nd), nd)


def sci(x: float) -> str:
    """Probability-style scientific notation: 1×10⁻³."""
    if x <= 0:
        return "0"
    e = int(math.floor(math.log10(x)))
    m = x / 10 ** e
    sup = str(e).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))
    return (f"{m:.0f}×10{sup}" if abs(m - round(m)) < 1e-9 else f"{m:.1f}×10{sup}")


def mv(x: float) -> str:
    """Potential in mV: no thousands separator (−1200, not −1,200)."""
    return f"{x:.0f}".replace("-", MINUS)


# --- module catalogue (keys must equal the navigation option values) -------------
MODULES = {
    "Overview": dict(num="", icon="overview", area="", title="Overview", scope="", basis=[]),
    "1 · CP current requirement": dict(
        num="M1", icon="anode", area="Cathodic protection", title="CP current requirement",
        scope="Current demand over the design life; galvanic anode or impressed-current groundbed and "
              "rectifier sizing.",
        basis=["DNV-RP-B401", "DNV-RP-F103", "ISO 15589-1/-2"]),
    "2 · CP potential assessment": dict(
        num="M2", icon="gauge", area="Cathodic protection", title="CP potential assessment",
        scope="Protection criteria, CIPS / test-post survey compliance, IR drop, attenuation and "
              "drain-point reach.",
        basis=["NACE SP0169", "ISO 15589-1"]),
    "3 · Corrosion rate": dict(
        num="M3", icon="corrosion", area="Corrosion", title="Corrosion rate",
        scope="Wall-loss rate from repeat inspections, electrochemical measurements, mass-loss coupons "
              "or service age.",
        basis=["ASTM G102", "ASTM G1", "NACE SP0775"]),
    "4 · Remaining-life screening": dict(
        num="M4", icon="life", area="Integrity", title="Remaining-life screening",
        scope="Failure pressure, safe operating pressure and remaining life of a single metal-loss defect.",
        basis=["ASME B31G", "Modified B31G", "DNV-RP-F101"]),
    "5 · Probabilistic remaining life": dict(
        num="M5", icon="prob", area="Integrity", title="Probabilistic remaining life",
        scope="Monte Carlo reliability analysis of the burst and leak limit states; probability of "
              "failure versus time.",
        basis=["Monte Carlo simulation", "CSA Z662 Annex O approach"]),
    "Validation": dict(num="QA", icon="check", area="Quality assurance", title="Validation",
                       scope="Reproduction of published worked examples and independent hand calculations.",
                       basis=["ASME B31G-1991 Part 4", "pytest suite"]),
    "Run history": dict(num="DB", icon="history", area="Records", title="Run history",
                        scope="Saved analyses with their inputs and results (local SQLite database).",
                        basis=["sqlite3"]),
}

# --- Plotly template --------------------------------------------------------------
_tpl = go.layout.Template(pio.templates["plotly_white"])
_tpl.layout.update(
    font=dict(family=FONT, size=12.5, color="#243444"),
    title=dict(font=dict(size=14, color=NAVY), x=0.012, xanchor="left"),
    colorway=[BLUE, ORANGE, AQUA, VIOLET, GREY],
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#ffffff",
    hoverlabel=dict(bgcolor="#ffffff", bordercolor=LINE, font=dict(family=FONT, color=NAVY)),
    xaxis=dict(gridcolor="#edf1f5", linecolor="#aab6c2", ticks="outside", tickcolor="#aab6c2",
               zeroline=False),
    yaxis=dict(gridcolor="#edf1f5", linecolor="#aab6c2", ticks="outside", tickcolor="#aab6c2",
               zeroline=False),
)
pio.templates["pipeguard"] = _tpl

PLOT_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
               "toImageButtonOptions": {"format": "png", "scale": 2}}


def fig_layout(fig: go.Figure, title: str, x: str, y: str, height: int = 420) -> go.Figure:
    # room for the legend above the plot: about three entries per row on a half-width chart
    n_leg = sum(1 for tr in fig.data if tr.name and tr.showlegend is not False)
    top = 50 + 21 * math.ceil(n_leg / 3) if n_leg > 1 else 50
    fig.update_layout(
        template="pipeguard", height=height, hovermode="x unified",
        title=dict(text=f"<b>{title}</b>", yref="container", y=1, yanchor="top", pad=dict(t=13)),
        xaxis_title=x, yaxis_title=y, margin=dict(l=18, r=22, t=top, b=18),
        legend=dict(orientation="h", yanchor="bottom", y=1.015, xanchor="left", x=0, font=dict(size=11.5),
                    bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(showline=True, mirror=True, showgrid=True, title_font=dict(size=12.5, color=STEEL))
    fig.update_yaxes(showline=True, mirror=True, showgrid=True, title_font=dict(size=12.5, color=STEEL))
    # keep reference-line labels (MAOP, Ep, d/t = 0.8 ...) inside the plot area
    fig.update_annotations(xanchor="right", font=dict(size=11, color=STEEL), bgcolor="rgba(255,255,255,.8)")
    return fig


# --- CSS ----------------------------------------------------------------------------
_CSS = f"""
<style>
[data-testid="stAppViewContainer"] {{
  background-color:{PAPER};
  background-image: linear-gradient(rgba(22,58,92,.03) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(22,58,92,.03) 1px, transparent 1px);
  background-size: 24px 24px; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stDecoration"], [data-testid="stAppDeployButton"] {{ display:none; }}
[data-testid="stMainBlockContainer"], .block-container {{ padding-top: 2rem; max-width: 1440px; }}
h1, h2, h3, h4 {{ color:{NAVY}; }}
[data-testid="stCaptionContainer"] p {{ color:{STEEL}; }}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] {{ background:{NAVY} !important; border-right: 2px solid {COPPER}; }}
[data-testid="stSidebar"][aria-expanded="true"] {{ min-width:320px !important; max-width:320px !important; }}
[data-testid="stSidebar"] * {{ color:#d6e0e9; }}
[data-testid="stSidebarHeader"] {{ height: .6rem; padding-top: .6rem; }}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {{ padding-top: .3rem; }}
.pg-brand {{ display:flex; gap:.7rem; align-items:center; padding:.1rem 0 .85rem 0;
  border-bottom:1px solid rgba(255,255,255,.10); margin-bottom:.55rem; }}
.pg-brand-mark {{ width:42px; height:42px; border-radius:8px; display:flex; align-items:center;
  justify-content:center; background:{COPPER}; }}
.pg-brand-name {{ font-size:1.28rem; font-weight:700; letter-spacing:.12em; color:#fff !important; line-height:1.1; }}
.pg-brand-sub {{ font-size:.76rem; color:#93a8bc !important; white-space:nowrap; }}
.pg-side-h {{ font-size:.68rem; font-weight:700; letter-spacing:.1em; text-transform:uppercase;
  color:#8aa0b5 !important; margin:.35rem 0 .3rem 0; }}

[data-testid="stSidebar"] [data-testid="stRadio"] > label {{ display:none; }}
[data-testid="stSidebar"] [data-testid="stRadio"], [data-testid="stSidebar"] .stRadio {{ width:100% !important; }}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has([data-testid="stRadio"]) {{ width:100% !important; }}
[data-testid="stSidebar"] [role="radiogroup"] {{ gap:1px; width:100%; display:flex; flex-direction:column; }}
[data-testid="stSidebar"] [role="radiogroup"] > div {{ width:100%; }}
[data-testid="stSidebar"] [role="radiogroup"] label {{
  width:100%; margin:0; padding:.38rem .7rem; border-radius:5px; border-left:3px solid transparent;
  cursor:pointer; box-sizing:border-box; display:flex !important; }}
[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child,
[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child {{ display:none; }}
[data-testid="stSidebar"] [role="radiogroup"] label p {{ font-size:.92rem; color:#c4d1dd; }}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {{ background: rgba(255,255,255,.06); }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{
  background: rgba(192,105,42,.20); border-left-color:{COPPER}; }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {{ color:#fff; font-weight:600; }}
[data-testid="stSidebar"] hr {{ margin: .55rem 0 !important; border-color: rgba(255,255,255,.10); }}
[data-testid="stSidebar"] [data-baseweb="select"] > div, [data-testid="stSidebar"] [data-baseweb="input"],
[data-testid="stSidebar"] [data-testid="stNumberInputContainer"] {{
  background:#15314b !important; border-color:#294865 !important; }}
[data-testid="stSidebar"] input {{ color:#fff !important; -webkit-text-fill-color:#fff; }}
[data-testid="stSidebar"] button {{ background:#15314b !important; }}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{ color:#a6b8c9; font-size:.84rem; }}
.pg-pipe-card {{ background: rgba(255,255,255,.035); border:1px solid rgba(255,255,255,.10); border-radius:6px;
  padding:.6rem .75rem; display:flex; gap:.8rem; align-items:center; margin-top:.25rem; }}
.pg-pipe-card table {{ border:none; margin:0; font-size:.8rem; }}
.pg-pipe-card td {{ border:none; padding:1px 8px 1px 0; color:#a6b8c9; white-space:nowrap; }}
.pg-pipe-card td.v {{ color:#fff; font-weight:600; font-variant-numeric: tabular-nums; }}
.pg-side-foot {{ font-size:.72rem; color:#7d93a8 !important; margin-top:.9rem; line-height:1.45; }}

/* ---------- page furniture ---------- */
.pg-hero {{ position:relative; overflow:hidden; border-radius:6px; padding:1.5rem 1.8rem; margin-bottom:1.1rem;
  background:{NAVY}; border-bottom:3px solid {COPPER}; }}
.pg-hero .t {{ color:#fff; font-size:2rem; font-weight:700; letter-spacing:.1em; line-height:1.15; }}
.pg-hero .s {{ color:#c9d6e2; font-size:1.02rem; margin-top:.25rem; }}
.pg-hero .b {{ color:#8fa6bb; font-size:.86rem; margin-top:.9rem; max-width:64%; }}
.pg-hero svg.pg-hero-art {{ position:absolute; right:1.8rem; top:50%; transform:translateY(-50%); }}
.pg-head {{ display:flex; gap:1rem; align-items:center; background:#fff; border:1px solid {LINE};
  border-left:4px solid {COPPER}; border-radius:6px; padding:.85rem 1.15rem; margin-bottom:1rem; }}
.pg-head-icon {{ flex:0 0 46px; height:46px; border-radius:6px; display:flex; align-items:center;
  justify-content:center; background:{NAVY}; color:#fff; }}
.pg-crumb {{ font-size:.78rem; color:{STEEL}; }}
.pg-crumb b {{ color:{COPPER}; font-weight:700; margin-right:.35rem; }}
.pg-head h1 {{ font-size:1.55rem; font-weight:700; margin:.05rem 0 .1rem 0; padding:0; }}
.pg-head .scope {{ color:{STEEL}; font-size:.92rem; margin:0; }}
.pg-head .basis {{ margin-left:auto; text-align:right; font-size:.78rem; color:{STEEL}; min-width:190px; }}
.pg-head .basis div {{ color:{NAVY_2}; font-weight:600; font-size:.82rem; line-height:1.5; }}
.pg-section {{ display:flex; align-items:center; gap:.5rem; font-size:.74rem; font-weight:700; letter-spacing:.09em;
  text-transform:uppercase; color:{NAVY_2}; margin:.9rem 0 .5rem 0; }}
.pg-section::after {{ content:""; flex:1; height:1px; background:{LINE}; }}

/* ---------- KPI tiles ---------- */
.pg-kpis {{ display:grid; gap:.65rem; margin:.25rem 0 .9rem 0; }}
.pg-kpi {{ background:#fff; border:1px solid {LINE}; border-radius:6px; padding:.65rem .9rem .6rem .9rem;
  border-top:3px solid #9aabbc; min-width:0; }}
.pg-kpi .l {{ font-size:.8rem; font-weight:600; color:{STEEL}; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.pg-kpi .v {{ font-size:1.6rem; font-weight:700; color:{NAVY}; line-height:1.25; font-variant-numeric: tabular-nums;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.pg-kpi .v span {{ font-size:.9rem; font-weight:600; color:{STEEL}; margin-left:.25rem; }}
.pg-kpi .s {{ font-size:.77rem; color:{STEEL}; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.pg-kpi.ok {{ border-top-color:{GOOD}; }} .pg-kpi.ok .v {{ color:#08731b; }}
.pg-kpi.warn {{ border-top-color:{WARNING}; }}
.pg-kpi.bad {{ border-top-color:{CRITICAL}; }} .pg-kpi.bad .v {{ color:#b42a2b; }}
.pg-kpi.accent {{ border-top-color:{COPPER}; }}

/* ---------- verdict banner ---------- */
.pg-verdict {{ display:flex; gap:.8rem; align-items:center; border-radius:6px; padding:.7rem 1rem;
  margin:.15rem 0 .9rem 0; border:1px solid; border-left-width:4px; }}
.pg-verdict .t {{ font-weight:700; font-size:1rem; }}
.pg-verdict .d {{ font-size:.88rem; opacity:.95; }}
.pg-verdict .badge {{ margin-left:auto; font-size:.72rem; font-weight:700; letter-spacing:.08em; padding:.22rem .6rem;
  border-radius:4px; color:#fff; white-space:nowrap; }}
.pg-verdict.ok   {{ background:#f0f9f1; border-color:#b8dfbf; border-left-color:#0a8f20; color:#0b5d19; }} .pg-verdict.ok .badge {{ background:#0a8f20; }}
.pg-verdict.warn {{ background:#fff8e8; border-color:#f0d394; border-left-color:#c98a06; color:#6e4700; }} .pg-verdict.warn .badge {{ background:#c98a06; }}
.pg-verdict.bad  {{ background:#fdf0f0; border-color:#efbcbc; border-left-color:#c23233; color:#8f1d1e; }} .pg-verdict.bad .badge {{ background:#c23233; }}
.pg-verdict.info {{ background:#f0f5fb; border-color:#c3d6ea; border-left-color:{NAVY_2}; color:#123f69; }} .pg-verdict.info .badge {{ background:{NAVY_2}; }}

/* ---------- overview ---------- */
.pg-mod {{ display:flex; gap:.85rem; align-items:center; }}
.pg-mod .ic {{ flex:0 0 40px; height:40px; border-radius:6px; display:flex; align-items:center; justify-content:center;
  background:{NAVY}; color:#fff; }}
.pg-mod .n {{ font-size:.75rem; font-weight:700; color:{COPPER}; }}
.pg-mod .h {{ font-size:1rem; font-weight:700; color:{NAVY}; line-height:1.25; }}
.pg-mod .p {{ font-size:.86rem; color:#44566a; }}
.pg-basis {{ font-size:.8rem; color:{STEEL}; line-height:1.5; }}
.pg-flow {{ display:flex; gap:0; margin:.3rem 0 1rem 0; flex-wrap:wrap; }}
.pg-flow .st {{ flex:1; min-width:150px; background:#fff; border:1px solid {LINE}; margin-left:-1px; padding:.6rem .8rem;
  font-size:.82rem; color:#44566a; }}
.pg-flow .st:first-child {{ border-radius:6px 0 0 6px; margin-left:0; }} .pg-flow .st:last-child {{ border-radius:0 6px 6px 0; }}
.pg-flow .st b {{ display:block; color:{NAVY}; font-size:.9rem; }}
.pg-flow .st i {{ font-style:normal; color:{COPPER}; font-weight:700; font-size:.72rem; }}
.pg-note {{ border:1px solid #ead9b0; border-left:4px solid {WARNING}; background:#fffbf1; padding:.6rem .9rem; border-radius:6px;
  font-size:.86rem; color:#5d4a1c; margin-top:.9rem; }}
.pg-footer {{ margin-top:2rem; padding-top:.7rem; border-top:1px solid {LINE}; font-size:.75rem; color:{STEEL};
  display:flex; justify-content:space-between; flex-wrap:wrap; gap:.5rem; }}

/* ---------- native widgets ---------- */
[data-testid="stPlotlyChart"] {{ background:#fff; border:1px solid {LINE}; border-radius:6px; padding:0; overflow:hidden; }}
[data-testid="stDataFrame"] {{ border-radius:6px; }}
[data-testid="stTabs"] [role="tab"] {{ background:#e6ecf2; border-radius:5px 5px 0 0; padding:.4rem .95rem !important; }}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {{ background:{NAVY_2}; }}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p {{ color:#fff; font-weight:600; }}
[data-testid="stTabs"] [role="tablist"] {{ gap:.25rem; border-bottom:2px solid {LINE}; }}
[data-testid="stExpander"] details {{ background:#fff; border-radius:6px; }}
.stButton > button, .stDownloadButton > button {{ border-radius:5px; font-weight:600; }}
[data-testid="stBaseButton-primary"], .stDownloadButton > button[kind="primary"], .stButton > button[kind="primary"] {{
  background:{COPPER}; border-color:{COPPER}; color:#fff; }}
[data-testid="stBaseButton-primary"]:hover, .stDownloadButton > button[kind="primary"]:hover, .stButton > button[kind="primary"]:hover {{
  background:#a95a22; border-color:#a95a22; color:#fff; }}
[data-testid="stVerticalBlockBorderWrapper"], [data-testid="stColumn"] > div[data-testid="stVerticalBlock"] {{ border-radius:6px; }}
</style>
"""


def inject_css() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def _md(s: str) -> None:
    # one line: Markdown would turn indented HTML into a code block
    st.markdown(" ".join(line.strip() for line in s.splitlines()), unsafe_allow_html=True)


def _e(x) -> str:
    return html.escape(str(x))


# --- sidebar ------------------------------------------------------------------------
def sidebar_brand(version: str) -> None:
    _md(f"""<div class="pg-brand"><div class="pg-brand-mark">{icon("logo", 26, "#fff", 1.9)}</div>
        <div><div class="pg-brand-name">PIPEGUARD</div>
        <div class="pg-brand-sub">Pipeline CP &amp; integrity · {_e(version)}</div></div></div>
        <div class="pg-side-h">Modules</div>""")


def side_heading(text: str) -> None:
    _md(f'<div class="pg-side-h">{_e(text)}</div>')


def pipe_section_svg(D: float, t: float, size: int = 80) -> str:
    """Pipe cross-section with the real D/t ratio (wall drawn 3x thicker so it stays visible)."""
    c = size / 2
    r_out = size / 2 - 6
    r_in = max(r_out * (1 - min(3 * 2 * t / D, 0.85)), 4)
    r_mid = (r_out + r_in) / 2
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg">'
            f'<circle cx="{c}" cy="{c}" r="{r_out + 3}" fill="none" stroke="{TEAL}" stroke-width="3" opacity=".85"/>'
            f'<circle cx="{c}" cy="{c}" r="{r_mid}" fill="none" stroke="#9fb1c2" stroke-width="{r_out - r_in}"/>'
            f'<circle cx="{c}" cy="{c}" r="{r_in}" fill="#0a1a29" stroke="#6f8599" stroke-width=".8"/>'
            f'<text x="{c}" y="{c + 4}" font-size="10" text-anchor="middle" fill="#8fa6bb" '
            f'font-family="sans-serif">D/t {D / t:.0f}</text></svg>')


def pipe_card(grade: str, D: float, t: float, smys: float, smts: float) -> None:
    rows = [("Grade", f"API 5L {grade}"), ("OD", f"{num(D, 1)} mm"), ("WT", f"{num(t, 2)} mm"),
            ("SMYS", f"{smys:.0f} MPa"), ("SMTS", f"{smts:.0f} MPa")]
    trs = "".join(f'<tr><td>{a}</td><td class="v">{_e(b)}</td></tr>' for a, b in rows)
    _md(f'<div class="pg-pipe-card">{pipe_section_svg(D, t)}<table>{trs}</table></div>')


def sidebar_footer() -> None:
    _md('<div class="pg-side-foot">For academic screening only. Verify tabulated values against the '
        'current licensed editions of the referenced standards.</div>')


# --- page furniture -------------------------------------------------------------------
_HERO_ART = f"""<svg class="pg-hero-art" width="210" height="120" viewBox="0 0 210 120" xmlns="http://www.w3.org/2000/svg">
<defs><linearGradient id="pgsteel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#c9d5e1"/>
<stop offset=".5" stop-color="#8ea3b8"/><stop offset="1" stop-color="#4d6378"/></linearGradient></defs>
<rect x="0" y="34" width="132" height="50" fill="url(#pgsteel)"/>
<rect x="0" y="30" width="132" height="4" fill="{TEAL}"/><rect x="0" y="84" width="132" height="4" fill="{TEAL}"/>
<path d="M62 34 q7 8 14 0" fill="#6f3a16" stroke="{COPPER}" stroke-width="1.4"/>
<ellipse cx="132" cy="59" rx="13" ry="29" fill="#4d6378" stroke="#c9d5e1" stroke-width="1.4"/>
<circle cx="168" cy="59" r="31" fill="none" stroke="{TEAL}" stroke-width="3"/>
<circle cx="168" cy="59" r="26.5" fill="none" stroke="#b4c3d1" stroke-width="6.5"/>
<circle cx="168" cy="59" r="22.5" fill="{NAVY}"/>
<rect x="38" y="104" width="34" height="12" rx="2" fill="{COPPER}"/>
<path d="M55 104 V92" stroke="{COPPER}" stroke-width="1.6" stroke-dasharray="3 3"/>
</svg>"""


def hero(title: str, subtitle: str, basis: list[str]) -> None:
    b = " · ".join(f'<span style="white-space:nowrap">{_e(x)}</span>' for x in basis)
    _md(f"""<div class="pg-hero">{_HERO_ART}<div class="t">{_e(title)}</div><div class="s">{_e(subtitle)}</div>
        <div class="b">{b}</div></div>""")


def page_header(page: str) -> None:
    m = MODULES[page]
    basis = "".join(f"<div>{_e(c)}</div>" for c in m["basis"])
    _md(f"""<div class="pg-head"><div class="pg-head-icon">{icon(m["icon"], 26, "#fff", 1.7)}</div>
        <div><div class="pg-crumb"><b>{_e(m["num"])}</b>{_e(m["area"])}</div><h1>{_e(m["title"])}</h1>
        <p class="scope">{_e(m["scope"])}</p></div>
        <div class="basis">Basis{basis}</div></div>""")


def section(text: str) -> None:
    _md(f'<div class="pg-section">{_e(text)}</div>')


def kpis(items: list[dict]) -> None:
    """Row of result tiles. Item keys: label, value, unit, sub, status (ok|warn|bad|accent), help."""
    cells = []
    for it in items:
        unit = f'<span>{_e(it["unit"])}</span>' if it.get("unit") else ""
        sub = f'<div class="s">{_e(it["sub"])}</div>' if it.get("sub") else '<div class="s">&nbsp;</div>'
        tip = f' title="{_e(it["help"])}"' if it.get("help") else ""
        cells.append(f'<div class="pg-kpi {it.get("status", "")}"{tip}><div class="l">{_e(it["label"])}</div>'
                     f'<div class="v">{_e(it["value"])}{unit}</div>{sub}</div>')
    _md(f'<div class="pg-kpis" style="grid-template-columns:repeat({len(items)},minmax(0,1fr))">'
        f'{"".join(cells)}</div>')


_BADGE = {"ok": "PASS", "warn": "REVIEW", "bad": "FAIL", "info": "RESULT"}


def verdict(status: str, title: str, detail: str = "", badge: str | None = None) -> None:
    d = f'<div class="d">{_e(detail)}</div>' if detail else ""
    _md(f'<div class="pg-verdict {status}">{icon(status, 26, "currentColor", 2)}<div><div class="t">{_e(title)}</div>{d}</div>'
        f'<span class="badge">{_e(badge or _BADGE[status])}</span></div>')


def module_row(page: str) -> None:
    m = MODULES[page]
    _md(f'<div class="pg-mod"><div class="ic">{icon(m["icon"], 22, "#fff", 1.8)}</div><div>'
        f'<div class="n">{_e(m["num"])} · {_e(m["area"])}</div><div class="h">{_e(m["title"])}</div>'
        f'<div class="p">{_e(m["scope"])}</div></div></div>')


def basis_list(page: str) -> None:
    _md('<div class="pg-basis">' + "<br>".join(_e(b) for b in MODULES[page]["basis"]) + "</div>")


def flow(steps: list[tuple[str, str, str]]) -> None:
    cells = "".join(f'<div class="st"><i>{_e(n)}</i><b>{_e(a)}</b>{_e(b)}</div>' for n, a, b in steps)
    _md(f'<div class="pg-flow">{cells}</div>')


def note(text_html: str) -> None:
    _md(f'<div class="pg-note">{text_html}</div>')


def footer(version: str) -> None:
    _md(f'<div class="pg-footer"><span><b>PIPEGUARD</b> {_e(version)} · Pipeline cathodic protection and '
        f'integrity assessment</span><span>CSC-214 · Metallurgy &amp; Materials Engineering · Academic use</span></div>')
