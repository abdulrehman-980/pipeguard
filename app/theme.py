"""PIPEGUARD visual layer: colours, CSS, page furniture, number formatting and the Plotly template.

Presentation only. No engineering calculation lives in this file, so the look of the
application can be changed without touching the validated calculation core.
"""

from __future__ import annotations

import html
import math
import os

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# --- colour schemes ---------------------------------------------------------------
_SCHEMES = {
    # navy sidebar, white work area, copper accent
    "navy": dict(dark=False, bg="#ffffff", panel="#ffffff", ink="#13202d", muted="#5b6875", line="#dde2e8",
                 soft="#f5f7f9", accent="#b85f24", accent_hover="#9c4f1d", head="#0c1f33",
                 side_bg="#0c1f33", side_ink="#e6edf3", side_muted="#8ea2b5", side_line="rgba(255,255,255,.09)",
                 side_input="#132b44", side_input_line="#25425e", side_sel="rgba(255,255,255,.07)",
                 plot_ink="#1b2733", plot_axis="#3b4652", plot_grid="#eef1f4",
                 colorway=["#1f5a96", "#c8553d", "#2a8c82", "#6e58a8", "#8b949c"]),
    # all-light technical document style
    "paper": dict(dark=False, bg="#ffffff", panel="#ffffff", ink="#111111", muted="#5f6368", line="#e1e3e6",
                  soft="#f6f7f8", accent="#1d4f91", accent_hover="#163d71", head="#111111",
                  side_bg="#f6f7f8", side_ink="#1d1d1f", side_muted="#6b7076", side_line="#e1e3e6",
                  side_input="#ffffff", side_input_line="#d5d8dc", side_sel="#e6eaf0",
                  plot_ink="#111111", plot_axis="#222222", plot_grid="#f0f0f0",
                  colorway=["#1d4f91", "#c0392b", "#16866f", "#7d5ba6", "#7f7f7f"]),
    # dark control-room style
    "slate": dict(dark=True, bg="#0f161d", panel="#151e27", ink="#e4e9ee", muted="#93a0ad", line="#26323e",
                  soft="#18222c", accent="#e08a3c", accent_hover="#c97730", head="#ffffff",
                  side_bg="#0a1015", side_ink="#e4e9ee", side_muted="#7f8c99", side_line="#1e2933",
                  side_input="#151e27", side_input_line="#2a3743", side_sel="rgba(255,255,255,.06)",
                  plot_ink="#d5dce3", plot_axis="#8592a0", plot_grid="#1f2a35",
                  colorway=["#5aa9e6", "#f08a4b", "#3fc1b0", "#b39ddb", "#9aa5b1"]),
}
STYLE = os.environ.get("PG_STYLE", "navy")
S = _SCHEMES.get(STYLE, _SCHEMES["navy"])

# names used by the screens
NAVY, STEEL, LINE, COPPER = S["head"], S["muted"], S["line"], S["accent"]
BLUE, ORANGE, AQUA, VIOLET, GREY = S["colorway"]
GOOD, WARNING, SERIOUS, CRITICAL = ("#2e9e44", "#d99a12", "#e0784a", "#d23f3f")
def rgba(hex_colour: str, alpha: float) -> str:
    h = hex_colour.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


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

# --- Plotly template: journal-figure look (boxed axes, inward ticks, faint grid) -------
_tpl = go.layout.Template(pio.templates["simple_white"])
_axis = dict(showline=True, linecolor=S["plot_axis"], linewidth=1, mirror="ticks", ticks="inside", ticklen=4,
             tickcolor=S["plot_axis"], showgrid=True, gridcolor=S["plot_grid"], gridwidth=1, zeroline=False,
             title=dict(font=dict(size=12.5, color=S["plot_ink"])), automargin=True)
_tpl.layout.update(
    font=dict(family=FONT, size=12, color=S["plot_ink"]),
    title=dict(font=dict(size=13.5, color=S["plot_ink"]), x=0, xanchor="left", xref="paper"),
    colorway=S["colorway"],
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor=S["panel"],
    hoverlabel=dict(bgcolor=S["panel"], bordercolor=S["line"], font=dict(family=FONT, size=12, color=S["plot_ink"])),
    xaxis=_axis, yaxis=_axis,
)
_tpl.layout.shapedefaults = dict(opacity=1, line=dict(width=1.2))
_tpl.data.scatter = [go.Scatter(line=dict(width=1.8), marker=dict(size=6))]
pio.templates["pipeguard"] = _tpl

PLOT_CONFIG = {"displaylogo": False, "displayModeBar": "hover",
               "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d", "zoomIn2d", "zoomOut2d"],
               "toImageButtonOptions": {"format": "png", "scale": 3}}


def fig_layout(fig: go.Figure, title: str, x: str, y: str, height: int = 400) -> go.Figure:
    n_leg = sum(1 for tr in fig.data if tr.name and tr.showlegend is not False)
    top = 44 + 19 * math.ceil(n_leg / 3) if n_leg > 1 else 44
    fig.update_layout(
        template="pipeguard", height=height, hovermode="x unified",
        title=dict(text=title, xref="container", x=0, yref="container", y=1, yanchor="top", pad=dict(t=8, l=6)),
        xaxis_title=x, yaxis_title=y, margin=dict(l=8, r=14, t=top, b=8),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0, font=dict(size=11.5),
                    bgcolor="rgba(0,0,0,0)", itemwidth=30, tracegroupgap=0),
    )
    # reference-line labels (MAOP, Ep, d/t = 0.8 ...) stay inside the plot area
    fig.update_annotations(xanchor="right", font=dict(size=11, color=S["muted"]), bgcolor="rgba(0,0,0,0)")
    fig.update_shapes(opacity=1)
    return fig


# --- CSS ------------------------------------------------------------------------------
_CSS = """
<style>
[data-testid="stAppViewContainer"] { background:%(bg)s; }
[data-testid="stHeader"] { background: transparent; }
[data-testid="stDecoration"], [data-testid="stAppDeployButton"] { display:none; }
[data-testid="stMainBlockContainer"], .block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1320px; }
h1, h2, h3, h4 { color:%(head)s; }
[data-testid="stCaptionContainer"] p { color:%(muted)s; }
hr { border-color:%(line)s !important; }

/* sidebar */
[data-testid="stSidebar"] { background:%(side_bg)s !important; border-right:1px solid %(side_line)s; }
[data-testid="stSidebar"][aria-expanded="true"] { min-width:292px !important; max-width:292px !important; }
[data-testid="stSidebar"] * { color:%(side_ink)s; }
[data-testid="stSidebarHeader"] { height:.5rem; padding-top:.5rem; }
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] { padding-top:.2rem; }
.pg-brand { display:flex; gap:.6rem; align-items:center; padding:.1rem 0 1rem .15rem; }
.pg-brand-mark { width:30px; height:30px; border-radius:6px; display:flex; align-items:center; justify-content:center;
  background:%(accent)s; }
.pg-brand-name { font-size:1.08rem; font-weight:700; letter-spacing:.14em; color:%(side_ink)s !important; line-height:1.1; }
.pg-brand-sub { font-size:.72rem; color:%(side_muted)s !important; white-space:nowrap; letter-spacing:.02em; }
.pg-side-h { font-size:.66rem; font-weight:600; letter-spacing:.11em; text-transform:uppercase;
  color:%(side_muted)s !important; margin:.2rem 0 .3rem .15rem; }
[data-testid="stSidebar"] [data-testid="stRadio"] > label { display:none; }
[data-testid="stSidebar"] [data-testid="stRadio"], [data-testid="stSidebar"] .stRadio { width:100%% !important; }
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has([data-testid="stRadio"]) { width:100%% !important; }
[data-testid="stSidebar"] [role="radiogroup"] { gap:0; width:100%%; display:flex; flex-direction:column; }
[data-testid="stSidebar"] [role="radiogroup"] > div { width:100%%; }
[data-testid="stSidebar"] [role="radiogroup"] label { width:100%%; margin:0; padding:.36rem .6rem; border-radius:4px;
  cursor:pointer; box-sizing:border-box; display:flex !important; position:relative; }
[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child,
[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child { display:none; }
[data-testid="stSidebar"] [role="radiogroup"] label p { font-size:.9rem; color:%(side_muted)s; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover p { color:%(side_ink)s; }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background:%(side_sel)s; }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked)::before { content:""; position:absolute; left:0;
  top:.45rem; bottom:.45rem; width:2px; background:%(accent)s; border-radius:1px; }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color:%(side_ink)s; font-weight:600; }
[data-testid="stSidebar"] hr { margin:.7rem 0 !important; border-color:%(side_line)s !important; }
[data-testid="stSidebar"] [data-baseweb="select"] > div, [data-testid="stSidebar"] [data-baseweb="input"],
[data-testid="stSidebar"] [data-testid="stNumberInputContainer"] {
  background:%(side_input)s !important; border-color:%(side_input_line)s !important; }
[data-testid="stSidebar"] input { color:%(side_ink)s !important; -webkit-text-fill-color:%(side_ink)s; }
[data-testid="stSidebar"] button { background:%(side_input)s !important; }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p { color:%(side_muted)s; font-size:.82rem; }
.pg-props { display:grid; grid-template-columns:auto 1fr; gap:.15rem .9rem; font-size:.8rem; margin:.35rem .15rem 0 .15rem; }
.pg-props span { color:%(side_muted)s !important; }
.pg-props b { color:%(side_ink)s !important; font-weight:600; text-align:right; font-variant-numeric:tabular-nums; }

/* page header */
.pg-head { display:flex; align-items:flex-end; gap:1.5rem; padding:0 0 .9rem 0; margin-bottom:1.1rem;
  border-bottom:1px solid %(line)s; }
.pg-crumb { font-size:.72rem; font-weight:600; letter-spacing:.1em; text-transform:uppercase; color:%(accent)s; }
.pg-head h1 { font-size:1.65rem; font-weight:700; margin:.1rem 0 .15rem 0; padding:0; letter-spacing:-.01em; }
.pg-head .scope { color:%(muted)s; font-size:.93rem; margin:0; }
.pg-head .basis { margin-left:auto; text-align:right; font-size:.8rem; color:%(muted)s; white-space:nowrap; }
.pg-section { font-size:.7rem; font-weight:600; letter-spacing:.11em; text-transform:uppercase; color:%(muted)s;
  margin:1.3rem 0 .55rem 0; }

/* result figures */
.pg-kpis { display:grid; gap:0; margin:.2rem 0 1rem 0; border:1px solid %(line)s; border-radius:6px; background:%(panel)s; }
.pg-kpi { padding:.7rem 1rem .65rem 1rem; min-width:0; border-left:1px solid %(line)s; }
.pg-kpi:first-child { border-left:none; }
.pg-kpi .l { font-size:.78rem; color:%(muted)s; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.pg-kpi .v { font-size:1.55rem; font-weight:600; color:%(head)s; line-height:1.3; font-variant-numeric:tabular-nums;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; letter-spacing:-.01em; }
.pg-kpi .v span { font-size:.85rem; font-weight:500; color:%(muted)s; margin-left:.25rem; }
.pg-kpi .s { font-size:.75rem; color:%(muted)s; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.pg-kpi.ok .v { color:%(ok)s; } .pg-kpi.bad .v { color:%(bad)s; } .pg-kpi.warn .v { color:%(warn)s; }

/* verdict line */
.pg-verdict { display:flex; gap:.75rem; align-items:center; padding:.65rem .9rem; margin:.1rem 0 .9rem 0;
  border-radius:6px; border:1px solid %(line)s; border-left:3px solid; background:%(panel)s; }
.pg-verdict svg { flex:0 0 auto; }
.pg-verdict .t { font-weight:600; font-size:.98rem; color:%(head)s; }
.pg-verdict .d { font-size:.86rem; color:%(muted)s; }
.pg-verdict .badge { margin-left:auto; font-size:.7rem; font-weight:700; letter-spacing:.09em; white-space:nowrap; }
.pg-verdict.ok { border-left-color:%(ok)s; } .pg-verdict.ok svg, .pg-verdict.ok .badge { color:%(ok)s; }
.pg-verdict.warn { border-left-color:%(warn)s; } .pg-verdict.warn svg, .pg-verdict.warn .badge { color:%(warn)s; }
.pg-verdict.bad { border-left-color:%(bad)s; } .pg-verdict.bad svg, .pg-verdict.bad .badge { color:%(bad)s; }
.pg-verdict.info { border-left-color:%(accent)s; } .pg-verdict.info svg, .pg-verdict.info .badge { color:%(accent)s; }

/* overview */
.pg-hero { padding:.4rem 0 1.1rem 0; margin-bottom:.4rem; border-bottom:1px solid %(line)s; }
.pg-hero .t { color:%(head)s; font-size:1.9rem; font-weight:700; letter-spacing:.12em; line-height:1.15; }
.pg-hero .s { color:%(muted)s; font-size:1rem; margin-top:.2rem; }
.pg-mod .n { font-size:.7rem; font-weight:600; letter-spacing:.1em; text-transform:uppercase; color:%(accent)s; }
.pg-mod .h { font-size:1rem; font-weight:600; color:%(head)s; line-height:1.3; }
.pg-mod .p { font-size:.86rem; color:%(muted)s; }
.pg-basis { font-size:.8rem; color:%(muted)s; line-height:1.5; }
.pg-rule { height:1px; background:%(line)s; margin:.15rem -1rem; }
.pg-note { font-size:.82rem; color:%(muted)s; margin-top:1.2rem; padding-top:.7rem; border-top:1px solid %(line)s; }

/* native widgets */
[data-testid="stPlotlyChart"] { background:%(panel)s; }
[data-testid="stTabs"] [role="tablist"] { gap:1.2rem; border-bottom:1px solid %(line)s; }
[data-testid="stTabs"] [role="tab"] { padding:.35rem 0 !important; background:transparent; }
[data-testid="stTabs"] [role="tab"] p { color:%(muted)s; }
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p { color:%(head)s; font-weight:600; }
[data-baseweb="tab-highlight"] { background-color:%(accent)s !important; }
[data-testid="stVerticalBlockBorderWrapper"] { border-color:%(line)s !important; background:%(panel)s; }
.stButton > button, .stDownloadButton > button { border-radius:5px; font-weight:500; }
[data-testid="stBaseButton-primary"], .stDownloadButton > button[kind="primary"], .stButton > button[kind="primary"] {
  background:%(accent)s; border-color:%(accent)s; color:#fff; }
[data-testid="stBaseButton-primary"]:hover, .stDownloadButton > button[kind="primary"]:hover,
.stButton > button[kind="primary"]:hover { background:%(accent_hover)s; border-color:%(accent_hover)s; color:#fff; }
[data-testid="stBaseButton-primary"] * { color:#fff !important; }
</style>
""" % dict(S, ok="#2e9e44" if S["dark"] else "#1e7d32", warn="#d99a12" if S["dark"] else "#a86d00",
           bad="#ef5350" if S["dark"] else "#c62828")


def inject_css() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def _md(s: str) -> None:
    # one line: Markdown would turn indented HTML into a code block
    st.markdown(" ".join(line.strip() for line in s.splitlines()), unsafe_allow_html=True)


def _e(x) -> str:
    return html.escape(str(x))


# --- sidebar ------------------------------------------------------------------------
def sidebar_brand(version: str) -> None:
    _md(f"""<div class="pg-brand"><div class="pg-brand-mark">{icon("logo", 19, "#fff", 2)}</div>
        <div><div class="pg-brand-name">PIPEGUARD</div>
        <div class="pg-brand-sub">Pipeline CP &amp; integrity · {_e(version)}</div></div></div>""")


def side_heading(text: str) -> None:
    _md(f'<div class="pg-side-h">{_e(text)}</div>')


def pipe_card(grade: str, D: float, t: float, smys: float, smts: float) -> None:
    rows = [("SMYS", f"{smys:.0f} MPa"), ("SMTS", f"{smts:.0f} MPa"), ("D/t", num(D / t, 1))]
    _md('<div class="pg-props">' + "".join(f"<span>{a}</span><b>{_e(b)}</b>" for a, b in rows) + "</div>")


def sidebar_footer() -> None:
    return None


# --- page furniture -------------------------------------------------------------------
def hero(title: str, subtitle: str, basis: list[str]) -> None:
    _md(f'<div class="pg-hero"><div class="t">{_e(title)}</div><div class="s">{_e(subtitle)}</div></div>')


def page_header(page: str) -> None:
    m = MODULES[page]
    _md(f"""<div class="pg-head"><div><div class="pg-crumb">{_e(m["num"])} · {_e(m["area"])}</div>
        <h1>{_e(m["title"])}</h1><p class="scope">{_e(m["scope"])}</p></div>
        <div class="basis">{" · ".join(_e(c) for c in m["basis"])}</div></div>""")


def section(text: str) -> None:
    _md(f'<div class="pg-section">{_e(text)}</div>')


def kpis(items: list[dict]) -> None:
    """Row of result figures. Item keys: label, value, unit, sub, status (ok|warn|bad|accent), help."""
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
    _md(f'<div class="pg-verdict {status}">{icon(status, 20, "currentColor", 2)}<div><div class="t">{_e(title)}</div>{d}</div>'
        f'<span class="badge">{_e(badge or _BADGE[status])}</span></div>')


def module_row(page: str) -> None:
    m = MODULES[page]
    _md(f'<div class="pg-mod"><div class="n">{_e(m["num"])} · {_e(m["area"])}</div>'
        f'<div class="h">{_e(m["title"])}</div><div class="p">{_e(m["scope"])}</div></div>')


def basis_list(page: str) -> None:
    _md('<div class="pg-basis">' + "<br>".join(_e(b) for b in MODULES[page]["basis"]) + "</div>")


def flow(steps: list[tuple[str, str, str]]) -> None:
    return None


def rule() -> None:
    _md('<div class="pg-rule"></div>')


def note(text_html: str) -> None:
    _md(f'<div class="pg-note">{text_html}</div>')


def footer(version: str) -> None:
    return None
