"""PIPEGUARD visual theme: CSS, branding, icons, KPI tiles, verdict banners and the Plotly template.

Everything here is presentation only. No engineering calculation lives in this file, so the
look of the app can be changed without touching the validated calculation core.
"""

from __future__ import annotations

import html
import math

import plotly.graph_objects as go
import plotly.io as pio
import streamlit as st

# --- colours ----------------------------------------------------------------
# Interface ("chrome") colours: pipeline steel navy, coating teal and an anode-copper accent.
NAVY, NAVY_2, STEEL, LINE, PAPER = "#0c1f33", "#163a5c", "#5a6b7d", "#d8dfe7", "#f3f6f9"
COPPER, TEAL = "#c8742f", "#0f8b8d"
# Chart colours (validated reference palette: categorical order + status). Kept unchanged.
BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
GOOD, WARNING, SERIOUS, CRITICAL = "#0aac23", "#fbb315", "#f18a59", "#dc3c3d"
GREY = "#8a8a8a"
FONT = '"Source Sans Pro", "Source Sans 3", "Segoe UI", Roboto, Helvetica, Arial, sans-serif'
MINUS = "−"
# chart ink/panel colours used by the screens for markers and fills
S = dict(plot_ink="#1b2733", panel="#ffffff")


def rgba(hex_colour: str, alpha: float) -> str:
    h = hex_colour.lstrip("#")
    return f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},{alpha})"


def num(x: float, nd: int = 2, sign: bool = False) -> str:
    """Fixed decimals, thousands separator, true minus sign, ∞ for unbounded results."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    if isinstance(x, float) and math.isinf(x):
        return "∞" if x > 0 else MINUS + "∞"
    s = f"{x:+,.{nd}f}" if sign else f"{x:,.{nd}f}"
    return s.replace("-", MINUS)


def sig(x: float, n: int = 3) -> str:
    """n significant figures."""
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


# --- icons (24 x 24 stroke icons, drawn for PIPEGUARD) ------------------------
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


def logo_svg(size: int = 48, uid: str = "s") -> str:
    """PIPEGUARD mark: copper shield, coated pipe section, CP current bolt."""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="{size}" height="{size}" '
            f'aria-label="PIPEGUARD"><defs>'
            f'<linearGradient id="pga{uid}" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#e08a45"/>'
            f'<stop offset="1" stop-color="#a9521c"/></linearGradient>'
            f'<linearGradient id="pgb{uid}" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#eef3f7"/>'
            f'<stop offset="1" stop-color="#9fb2c4"/></linearGradient></defs>'
            f'<path d="M32 3 L56 11 V30 C56 45 46 55.5 32 61 C18 55.5 8 45 8 30 V11 Z" fill="url(#pga{uid})"/>'
            f'<path d="M32 3 L56 11 V30 C56 45 46 55.5 32 61 C18 55.5 8 45 8 30 V11 Z" fill="none" '
            f'stroke="#ffffff" stroke-opacity=".25" stroke-width="1.2"/>'
            f'<circle cx="32" cy="30" r="15.5" fill="none" stroke="#14b3b5" stroke-width="2.6"/>'
            f'<circle cx="32" cy="30" r="11.6" fill="none" stroke="url(#pgb{uid})" stroke-width="5.2"/>'
            f'<circle cx="32" cy="30" r="8.8" fill="#0c1f33"/>'
            f'<path d="M33.6 23.5 28.2 31.2h4.1l-1.6 6 5.6-8.2h-4.2z" fill="#f3b37a"/></svg>')


def icon(name: str, size: int = 22, color: str = "currentColor", width: float = 1.8) -> str:
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" viewBox="0 0 24 24" '
            f'fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{_ICON_PATHS[name]}</svg>')


# --- module catalogue (labels must stay identical to the sidebar radio options) --
MODULES = {
    "Overview": dict(num="", icon="overview", kicker="Pipeline integrity workbench",
                     title="PIPEGUARD", q="", stds=[]),
    "1 · CP current requirement": dict(
        num="01", icon="anode", kicker="Cathodic protection design", title="CP current requirement",
        q="Current demand over the design life; galvanic anode or impressed-current groundbed and rectifier sizing.",
        stds=["DNV-RP-B401", "DNV-RP-F103", "ISO 15589-1/-2"]),
    "2 · CP potential assessment": dict(
        num="02", icon="gauge", kicker="Cathodic protection survey", title="CP potential assessment",
        q="Protection criteria, CIPS / test-post survey compliance, IR drop, attenuation and drain-point reach.",
        stds=["NACE SP0169", "ISO 15589-1"]),
    "3 · Corrosion rate": dict(
        num="03", icon="corrosion", kicker="Corrosion kinetics", title="Corrosion rate",
        q="Wall-loss rate from repeat inspections, electrochemical measurements, mass-loss coupons or service age.",
        stds=["ASTM G102", "ASTM G1", "NACE SP0775"]),
    "4 · Remaining-life screening": dict(
        num="04", icon="life", kicker="Fitness-for-service", title="Remaining-life screening",
        q="Failure pressure, safe operating pressure and remaining life of a single metal-loss defect.",
        stds=["ASME B31G", "Modified B31G", "DNV-RP-F101"]),
    "5 · Probabilistic remaining life": dict(
        num="05", icon="prob", kicker="Structural reliability", title="Probabilistic remaining life",
        q="Monte Carlo reliability analysis of burst and leak limit states; probability of failure versus time.",
        stds=["Monte Carlo", "CSA Z662 Annex O"]),
    "Validation": dict(num="QA", icon="check", kicker="Verification & validation",
                       title="Validation",
                       q="Reproduction of published worked examples and independent hand calculations.",
                       stds=["ASME B31G-1991 Part 4", "pytest suite"]),
    "Run history": dict(num="DB", icon="history", kicker="Traceability", title="Run history",
                        q="Saved analyses with their inputs and results (local SQLite database).", stds=["sqlite3"]),
}

# --- Plotly template ------------------------------------------------------------
_tpl = go.layout.Template(pio.templates["plotly_white"])
_tpl.layout.update(
    font=dict(family=FONT, size=13, color="#243444"),
    title=dict(font=dict(size=15, color=NAVY), x=0.012, xanchor="left", y=0.975, yanchor="top"),
    colorway=[BLUE, ORANGE, AQUA, VIOLET, GREY],
    paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#ffffff",
    hoverlabel=dict(bgcolor="#ffffff", bordercolor=LINE, font=dict(family=FONT, color=NAVY)),
    xaxis=dict(gridcolor="#e9eef3", linecolor="#b9c4cf", ticks="outside", tickcolor="#b9c4cf",
               zeroline=False, title=dict(font=dict(color=STEEL))),
    yaxis=dict(gridcolor="#e9eef3", linecolor="#b9c4cf", ticks="outside", tickcolor="#b9c4cf",
               zeroline=False, title=dict(font=dict(color=STEEL))),
)
_tpl.layout.shapedefaults = dict(opacity=1, line=dict(width=1.2))
pio.templates["pipeguard"] = _tpl


PLOT_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d"],
               "toImageButtonOptions": {"format": "png", "scale": 3}}


def fig_layout(fig: go.Figure, title: str, x: str, y: str, height: int = 420) -> go.Figure:
    # room for the legend above the plot: about three entries per row on a half-width chart
    n_leg = sum(1 for tr in fig.data if tr.name and tr.showlegend is not False)
    top = 52 + 22 * math.ceil(n_leg / 3) if n_leg > 1 else 52
    fig.update_layout(
        template="pipeguard", height=height, hovermode="x unified",
        title=dict(text=f"<b>{title}</b>", yref="container", y=1, yanchor="top", pad=dict(t=14)),
        xaxis_title=x, yaxis_title=y, margin=dict(l=18, r=22, t=top, b=18),
        legend=dict(orientation="h", yanchor="bottom", y=1.015, xanchor="left", x=0, font=dict(size=12),
                    bgcolor="rgba(0,0,0,0)"),
    )
    fig.update_xaxes(showline=True, mirror=True, showgrid=True, title_font=dict(size=13, color=STEEL))
    fig.update_yaxes(showline=True, mirror=True, showgrid=True, title_font=dict(size=13, color=STEEL))
    # keep reference-line labels (MAOP, Ep, d/t = 0.8 ...) inside the plot area
    fig.update_annotations(xanchor="right", font=dict(size=11, color=STEEL), bgcolor="rgba(255,255,255,.75)")
    fig.update_shapes(opacity=1)
    return fig


# --- CSS ------------------------------------------------------------------------
_CSS = f"""
<style>
:root {{ --pg-navy:{NAVY}; --pg-navy2:{NAVY_2}; --pg-steel:{STEEL}; --pg-line:{LINE};
        --pg-copper:{COPPER}; --pg-teal:{TEAL}; --pg-ok:#0a8f20; --pg-warn:#b7790a; --pg-bad:#c23233; }}
/* page background: light "drawing sheet" with a faint engineering grid */
[data-testid="stAppViewContainer"] {{
  background-color:{PAPER};
  background-image: linear-gradient(rgba(22,58,92,.035) 1px, transparent 1px),
                    linear-gradient(90deg, rgba(22,58,92,.035) 1px, transparent 1px);
  background-size: 28px 28px; }}
[data-testid="stHeader"] {{ background: transparent; }}
[data-testid="stDecoration"] {{ display:none; }}
[data-testid="stAppDeployButton"] {{ display:none; }}
[data-testid="stMainBlockContainer"], .block-container {{ padding-top: 2.2rem; max-width: 1440px; }}
h1, h2, h3 {{ color:{NAVY}; letter-spacing:-.01em; }}

/* ---------- sidebar ---------- */
[data-testid="stSidebar"] {{
  background: linear-gradient(180deg, {NAVY} 0%, #10283f 55%, #0b1b2b 100%) !important;
  border-right: 3px solid {COPPER}; }}
[data-testid="stSidebar"] * {{ color:#dbe5ee; }}
[data-testid="stSidebar"][aria-expanded="true"] {{ min-width:320px !important; max-width:320px !important; }}
.pg-pipe-card td, .pg-brand-sub {{ white-space:nowrap; }}
[data-testid="stSidebarHeader"] {{ height: .6rem; padding-top: .6rem; }}
[data-testid="stSidebar"] [data-testid="stSidebarUserContent"] {{ padding-top: .4rem; }}
.pg-brand {{ display:flex; gap:.7rem; align-items:center; padding:.2rem 0 .9rem 0;
  border-bottom:1px solid rgba(255,255,255,.10); margin-bottom:.6rem; }}
.pg-brand-mark {{ flex:0 0 50px; height:54px; display:flex; align-items:center; justify-content:center;
  filter: drop-shadow(0 4px 10px rgba(200,116,47,.35)); }}
.pg-brand-name {{ font-size:1.35rem; font-weight:800; letter-spacing:.14em; color:#fff !important; line-height:1.1; }}
.pg-brand-sub {{ font-size:.72rem; letter-spacing:.06em; text-transform:uppercase; color:#8fa6bb !important; }}
.pg-side-h {{ font-size:.68rem; font-weight:700; letter-spacing:.14em; text-transform:uppercase;
  color:#8fa6bb !important; margin:.4rem 0 .35rem 0; }}

/* navigation radio -> menu (selectors cover both the older BaseWeb and the newer radio markup) */
[data-testid="stSidebar"] [data-testid="stRadio"] > label {{ display:none; }}
[data-testid="stSidebar"] [data-testid="stRadio"], [data-testid="stSidebar"] .stRadio {{ width:100% !important; }}
[data-testid="stSidebar"] [role="radiogroup"] {{ gap:2px; width:100%; display:flex; flex-direction:column; }}
[data-testid="stSidebar"] [role="radiogroup"] > div {{ width:100%; }}
[data-testid="stSidebar"] [data-testid="stElementContainer"]:has([data-testid="stRadio"]) {{ width:100% !important; }}
[data-testid="stSidebar"] [role="radiogroup"] label {{
  width:100%; margin:0; padding:.42rem .7rem; border-radius:8px; border-left:3px solid transparent;
  transition: background .15s; cursor:pointer; box-sizing:border-box; display:flex !important; }}
[data-testid="stSidebar"] [role="radiogroup"] > label > div:first-child,
[data-testid="stSidebar"] label[data-testid="stRadioOption"] > div > div:first-child {{ display:none; }}
[data-testid="stSidebar"] [role="radiogroup"] label p {{ font-size:.93rem; color:#c9d6e2; }}
[data-testid="stSidebar"] [role="radiogroup"] label:hover {{ background: rgba(255,255,255,.06); }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {{
  background: rgba(200,116,47,.18); border-left-color:{COPPER}; }}
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p {{ color:#fff; font-weight:700; }}
[data-testid="stSidebar"] hr {{ margin: .6rem 0 !important; }}

/* sidebar inputs on dark */
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-baseweb="input"],
[data-testid="stSidebar"] [data-testid="stNumberInputContainer"] {{
  background:#16324d !important; border-color:#2a4a69 !important; }}
[data-testid="stSidebar"] input {{ color:#fff !important; -webkit-text-fill-color:#fff; }}
[data-testid="stSidebar"] button {{ background:#16324d !important; }}
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {{ color:#a9bccd; font-size:.84rem; }}
[data-testid="stSidebar"] hr {{ border-color: rgba(255,255,255,.10); }}
.pg-pipe-card {{ background: rgba(255,255,255,.04); border:1px solid rgba(255,255,255,.10); border-radius:12px;
  padding:.7rem .8rem; display:flex; gap:.8rem; align-items:center; margin-top:.3rem; }}
.pg-pipe-card table {{ border:none; margin:0; font-size:.8rem; }}
.pg-pipe-card td {{ border:none; padding:1px 6px 1px 0; color:#c9d6e2; }}
.pg-pipe-card td.v {{ color:#fff; font-weight:700; font-variant-numeric: tabular-nums; }}
.pg-side-foot {{ font-size:.7rem; color:#7f95aa !important; margin-top:1rem; line-height:1.45; }}

/* ---------- headers ---------- */
.pg-hero {{ position:relative; overflow:hidden; border-radius:18px; padding:1.9rem 2.1rem 1.7rem 2.1rem;
  color:#fff; margin-bottom:1.2rem;
  background:
    radial-gradient(circle at 88% 30%, rgba(200,116,47,.30), transparent 38%),
    linear-gradient(rgba(255,255,255,.045) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255,255,255,.045) 1px, transparent 1px),
    linear-gradient(120deg, {NAVY} 0%, {NAVY_2} 70%, #1d4d74 100%);
  background-size: auto, 24px 24px, 24px 24px, auto;
  box-shadow: 0 10px 30px rgba(12,31,51,.18); }}
.pg-hero h1 {{ color:#fff; font-size:2.6rem; font-weight:800; letter-spacing:.12em; margin:0; padding:0; }}
.pg-hero .pg-kicker {{ color:#f3b47e; }}
.pg-hero p {{ color:#cfdbe6; font-size:1.06rem; max-width:62%; margin:.4rem 0 0 0; }}
.pg-hero svg.pg-hero-art {{ position:absolute; right:2.2rem; top:50%; transform:translateY(-50%); opacity:.95; }}
.pg-kicker {{ font-size:.74rem; font-weight:700; letter-spacing:.16em; text-transform:uppercase; color:{COPPER}; }}
.pg-head {{ display:flex; gap:1.1rem; align-items:center; background:#fff; border:1px solid {LINE};
  border-left:6px solid {COPPER}; border-radius:14px; padding:1rem 1.3rem; margin-bottom:1.1rem;
  box-shadow: 0 2px 10px rgba(12,31,51,.05); }}
.pg-head-icon {{ flex:0 0 58px; height:58px; border-radius:14px; display:flex; align-items:center;
  justify-content:center; background: linear-gradient(135deg, {NAVY}, {NAVY_2}); color:#fff; }}
.pg-head-num {{ font-size:.72rem; font-weight:800; color:#fff; background:{COPPER}; border-radius:6px;
  padding:1px 7px; margin-right:.5rem; letter-spacing:.08em; }}
.pg-head h1 {{ font-size:1.75rem; font-weight:800; margin:.1rem 0 .1rem 0; padding:0; }}
.pg-head .q {{ color:{STEEL}; font-size:.98rem; margin:0; }}
.pg-head .pg-chips {{ margin-left:auto; display:flex; flex-wrap:nowrap; gap:.35rem; justify-content:flex-end; flex-shrink:0; align-self:flex-start; padding-top:.2rem; }}
.pg-chip {{ font-size:.74rem; font-weight:600; padding:.18rem .6rem; border-radius:999px; white-space:nowrap;
  border:1px solid #c9d6e2; color:{NAVY_2}; background:#f1f5f9; }}
.pg-hero .pg-chip {{ background: rgba(255,255,255,.08); border-color: rgba(255,255,255,.25); color:#e6eef5; }}
.pg-section {{ display:flex; align-items:center; gap:.5rem; font-size:.78rem; font-weight:800; letter-spacing:.13em;
  text-transform:uppercase; color:{NAVY_2}; margin:1.4rem 0 .6rem 0; }}
.pg-section::after {{ content:""; flex:1; height:1px; background:{LINE}; }}
.pg-section .dot {{ width:8px; height:8px; border-radius:2px; background:{COPPER}; }}

/* ---------- KPI tiles ---------- */
.pg-kpis {{ display:grid; gap:.75rem; margin:.3rem 0 1rem 0; }}
.pg-kpi {{ background:#fff; border:1px solid {LINE}; border-radius:12px; padding:.75rem .95rem .7rem .95rem;
  border-top:4px solid {NAVY_2}; box-shadow: 0 2px 8px rgba(12,31,51,.05); min-width:0; }}
.pg-kpi .l {{ font-size:.8rem; font-weight:700; letter-spacing:.02em; color:{STEEL};
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.pg-kpi .v {{ font-size:1.75rem; font-weight:800; color:{NAVY}; line-height:1.2; font-variant-numeric: tabular-nums;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.pg-kpi .v span {{ font-size:.95rem; font-weight:600; color:{STEEL}; margin-left:.25rem; }}
.pg-kpi .s {{ font-size:.78rem; color:{STEEL}; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }}
.pg-kpi.ok   {{ border-top-color:{GOOD}; }}    .pg-kpi.ok .v {{ color:#08731b; }}
.pg-kpi.warn {{ border-top-color:{WARNING}; }}
.pg-kpi.bad  {{ border-top-color:{CRITICAL}; }} .pg-kpi.bad .v {{ color:#b42a2b; }}
.pg-kpi.accent {{ border-top-color:{COPPER}; }}

/* ---------- verdict banner ---------- */
.pg-verdict {{ display:flex; gap:.85rem; align-items:center; border-radius:12px; padding:.8rem 1.05rem;
  margin:.2rem 0 1rem 0; border:1px solid; }}
.pg-verdict .t {{ font-weight:800; font-size:1.02rem; }}
.pg-verdict .d {{ font-size:.9rem; opacity:.92; }}
.pg-verdict .badge {{ margin-left:auto; font-size:.72rem; font-weight:800; letter-spacing:.12em; padding:.25rem .65rem;
  border-radius:6px; color:#fff; white-space:nowrap; }}
.pg-verdict.ok   {{ background:#ecf8ee; border-color:#b5e2bd; color:#0b5d19; }} .pg-verdict.ok .badge {{ background:#0a8f20; }}
.pg-verdict.warn {{ background:#fff7e6; border-color:#f4d58f; color:#7a4f00; }} .pg-verdict.warn .badge {{ background:#c98a06; }}
.pg-verdict.bad  {{ background:#fdeeee; border-color:#f2b9b9; color:#8f1d1e; }} .pg-verdict.bad .badge {{ background:#c23233; }}
.pg-verdict.info {{ background:#eef5fc; border-color:#bcd6ef; color:#123f69; }} .pg-verdict.info .badge {{ background:{NAVY_2}; }}

/* ---------- overview cards ---------- */
.pg-grid {{ display:grid; grid-template-columns: repeat(auto-fill, minmax(255px, 1fr)); gap:.9rem; }}
.pg-card {{ background:#fff; border:1px solid {LINE}; border-radius:14px; padding:1rem 1.1rem;
  box-shadow: 0 2px 10px rgba(12,31,51,.05); position:relative; display:flex; flex-direction:column; }}
.pg-card .chips {{ margin-top:auto; display:flex; flex-wrap:wrap; gap:.3rem; }}
.pg-card .ic {{ width:44px; height:44px; border-radius:11px; display:flex; align-items:center; justify-content:center;
  background: linear-gradient(135deg, {NAVY}, {NAVY_2}); color:#fff; margin-bottom:.55rem; }}
.pg-card .n {{ position:absolute; right:1rem; top:.9rem; font-size:1.6rem; font-weight:800; color:#e3e9ef; }}
.pg-card h4 {{ margin:0 0 .25rem 0; padding:0; color:{NAVY}; font-size:1.05rem; }}
.pg-card p {{ margin:0 0 .6rem 0; font-size:.9rem; color:#3f5163; }}
.pg-flow {{ display:flex; align-items:stretch; gap:0; margin:.4rem 0 1rem 0; flex-wrap:wrap; }}
.pg-flow .st {{ flex:1; min-width:150px; background:#fff; border:1px solid {LINE}; padding:.65rem .8rem; font-size:.85rem; color:#3f5163; }}
.pg-flow .st:first-child {{ border-radius:12px 0 0 12px; }} .pg-flow .st:last-child {{ border-radius:0 12px 12px 0; }}
.pg-flow .st b {{ display:block; color:{NAVY}; font-size:.92rem; }}
.pg-flow .st i {{ font-style:normal; color:{COPPER}; font-weight:800; font-size:.72rem; letter-spacing:.1em; }}
.pg-note {{ border-left:4px solid {WARNING}; background:#fffaf0; padding:.7rem 1rem; border-radius:0 10px 10px 0;
  font-size:.9rem; color:#5d4a1c; margin-top:1rem; }}
.pg-footer {{ margin-top:2.2rem; padding-top:.8rem; border-top:1px solid {LINE}; font-size:.76rem; color:{STEEL};
  display:flex; justify-content:space-between; flex-wrap:wrap; gap:.5rem; }}

/* ---------- native widgets ---------- */
[data-testid="stMetric"] {{ background:#fff; border:1px solid {LINE}; border-top:4px solid {NAVY_2}; border-radius:12px;
  padding:.65rem .9rem; box-shadow: 0 2px 8px rgba(12,31,51,.05); }}
[data-testid="stMetricLabel"] p {{ font-size:.8rem; font-weight:700; color:{STEEL}; }}
[data-testid="stMetricValue"] {{ font-weight:800; color:{NAVY}; }}
[data-testid="stPlotlyChart"] {{ background:#fff; border:1px solid {LINE}; border-radius:14px; padding:0; overflow:hidden;
  box-shadow: 0 2px 10px rgba(12,31,51,.05); }}
[data-testid="stDataFrame"] {{ border-radius:10px; box-shadow: 0 2px 8px rgba(12,31,51,.05); }}
[data-testid="stTabs"] [role="tab"] {{ background:#e8eef4; border-radius:9px 9px 0 0; padding:.45rem 1rem !important; }}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] {{ background:{NAVY_2}; }}
[data-testid="stTabs"] [role="tab"][aria-selected="true"] p {{ color:#fff; font-weight:700; }}
[data-testid="stTabs"] [role="tablist"] {{ gap:.3rem; border-bottom:2px solid {LINE}; }}
[data-testid="stTabs"] button[role="tab"] {{ background:#e8eef4; border-radius:9px 9px 0 0; padding:.45rem 1rem !important; }}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] {{ background:{NAVY_2}; }}
[data-testid="stTabs"] button[role="tab"][aria-selected="true"] p {{ color:#fff; font-weight:700; }}
[data-testid="stExpander"] details {{ background:#fff; border-radius:12px; }}
.stButton > button, .stDownloadButton > button {{ border-radius:9px; font-weight:600; }}
[data-testid="stBaseButton-primary"], .stDownloadButton > button[kind="primary"], .stButton > button[kind="primary"] {{
  background: linear-gradient(135deg, {COPPER}, #a85a20); border-color:#a85a20; color:#fff; }}
[data-testid="stBaseButton-primary"]:hover, .stDownloadButton > button[kind="primary"]:hover {{ filter: brightness(1.07); color:#fff; }}
[data-testid="stBaseButton-primary"] * {{ color:#fff !important; }}
</style>
"""


def inject_css() -> None:
    st.markdown(_CSS, unsafe_allow_html=True)


def _md(s: str) -> None:
    # single line: Markdown would turn indented HTML into a code block
    st.markdown(" ".join(line.strip() for line in s.splitlines()), unsafe_allow_html=True)


def _e(x) -> str:
    return html.escape(str(x))


# --- sidebar pieces -----------------------------------------------------------------
def sidebar_brand(version: str) -> None:
    _md(f"""<div class="pg-brand"><div class="pg-brand-mark">{logo_svg(50)}</div>
        <div><div class="pg-brand-name">PIPEGUARD</div>
        <div class="pg-brand-sub">CP &amp; integrity suite · v{_e(version)}</div></div></div>
        <div class="pg-side-h">Modules</div>""")


def side_heading(text: str) -> None:
    _md(f'<div class="pg-side-h">{_e(text)}</div>')


def pipe_section_svg(D: float, t: float, size: int = 84) -> str:
    """Pipe cross-section drawn with the real D/t ratio (wall exaggerated x3 so it stays visible)."""
    c = size / 2
    r_out = size / 2 - 6
    r_in = max(r_out * (1 - min(3 * 2 * t / D, 0.85)), 4)
    r_mid = (r_out + r_in) / 2
    return (f'<svg width="{size}" height="{size}" viewBox="0 0 {size} {size}" xmlns="http://www.w3.org/2000/svg">'
            f'<circle cx="{c}" cy="{c}" r="{r_out + 3}" fill="none" stroke="{TEAL}" stroke-width="3" opacity=".85"/>'
            f'<circle cx="{c}" cy="{c}" r="{r_mid}" fill="none" stroke="#9fb1c2" stroke-width="{r_out - r_in}"/>'
            f'<circle cx="{c}" cy="{c}" r="{r_in}" fill="#0b1b2b" stroke="#6f8599" stroke-width=".8"/>'
            f'<path d="M{c} {c - r_out} v-5 M{c} {c + r_out} v5" stroke="{COPPER}" stroke-width="1.2"/>'
            f'<text x="{c}" y="{c + 4}" font-size="10" text-anchor="middle" fill="#8fa6bb" '
            f'font-family="sans-serif">D/t {D / t:.0f}</text></svg>')


def pipe_card(grade: str, D: float, t: float, smys: float, smts: float) -> None:
    rows = [("Grade", f"API 5L {grade}"), ("OD", f"{num(D, 1)} mm"), ("WT", f"{num(t, 2)} mm"),
            ("SMYS", f"{smys:.0f} MPa"), ("SMTS", f"{smts:.0f} MPa")]
    trs = "".join(f'<tr><td>{a}</td><td class="v">{_e(b)}</td></tr>' for a, b in rows)
    _md(f'<div class="pg-pipe-card">{pipe_section_svg(D, t)}<table>{trs}</table></div>')


def sidebar_footer() -> None:
    _md('<div class="pg-side-foot">CSC-214 · MatEIS · Metallurgy &amp; Materials Engineering<br>'
        'Academic screening tool. Check standard values against the licensed edition.</div>')


# --- page pieces -------------------------------------------------------------------
_HERO_ART = f"""<svg class="pg-hero-art" width="230" height="170" viewBox="0 0 230 170" xmlns="http://www.w3.org/2000/svg">
<defs><linearGradient id="pgsteel" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#d6e0ea"/>
<stop offset=".5" stop-color="#8ea3b8"/><stop offset="1" stop-color="#4d6378"/></linearGradient></defs>
<rect x="0" y="58" width="150" height="54" fill="url(#pgsteel)"/>
<rect x="0" y="54" width="150" height="4" fill="{TEAL}"/><rect x="0" y="112" width="150" height="4" fill="{TEAL}"/>
<path d="M70 58 q8 9 16 0" fill="#7a3f17" stroke="#c8742f" stroke-width="1.5"/>
<ellipse cx="150" cy="85" rx="15" ry="31" fill="#4d6378" stroke="#d6e0ea" stroke-width="1.5"/>
<circle cx="182" cy="85" r="34" fill="none" stroke="{TEAL}" stroke-width="3"/>
<circle cx="182" cy="85" r="29" fill="none" stroke="#b9c8d6" stroke-width="7"/>
<circle cx="182" cy="85" r="24.5" fill="#0c1f33"/>
<rect x="40" y="140" width="38" height="14" rx="3" fill="{COPPER}"/>
<path d="M59 140 V118" stroke="{COPPER}" stroke-width="2" stroke-dasharray="3 3"/>
<path d="M52 128 l7 -7 l7 7" fill="none" stroke="#f3b47e" stroke-width="2"/>
<text x="84" y="151" fill="#f3b47e" font-size="10" font-family="sans-serif" letter-spacing="1">ANODE</text>
<text x="160" y="140" fill="#9fb6cb" font-size="10" font-family="sans-serif" letter-spacing="1">D × t</text>
</svg>"""


def hero(subtitle: str, chips: list[str]) -> None:
    ch = "".join(f'<span class="pg-chip">{_e(c)}</span>' for c in chips)
    _md(f"""<div class="pg-hero">{_HERO_ART}<div class="pg-kicker">Pipeline integrity workbench</div>
        <h1>PIPEGUARD</h1><p>{_e(subtitle)}</p>
        <div style="display:flex;gap:.4rem;flex-wrap:wrap;margin-top:1rem;max-width:72%">{ch}</div></div>""")


def page_header(page: str) -> None:
    m = MODULES[page]
    ch = "".join(f'<span class="pg-chip">{_e(c)}</span>' for c in m["stds"])
    num = f'<span class="pg-head-num">{_e(m["num"])}</span>' if m["num"] else ""
    _md(f"""<div class="pg-head"><div class="pg-head-icon">{icon(m["icon"], 30, "#fff", 1.7)}</div>
        <div><div class="pg-kicker">{num}{_e(m["kicker"])}</div><h1>{_e(m["title"])}</h1>
        <p class="q">{_e(m["q"])}</p></div><div class="pg-chips">{ch}</div></div>""")


def section(text: str) -> None:
    _md(f'<div class="pg-section"><span class="dot"></span>{_e(text)}</div>')


def kpis(items: list[dict]) -> None:
    """Row of KPI tiles. Each item: label, value, unit (opt), sub (opt), status ok|warn|bad|accent (opt), help."""
    cells = []
    for it in items:
        unit = f'<span>{_e(it["unit"])}</span>' if it.get("unit") else ""
        sub = f'<div class="s">{_e(it["sub"])}</div>' if it.get("sub") else '<div class="s">&nbsp;</div>'
        tip = f' title="{_e(it["help"])}"' if it.get("help") else ""
        cells.append(f'<div class="pg-kpi {it.get("status", "")}"{tip}><div class="l">{_e(it["label"])}</div>'
                     f'<div class="v">{_e(it["value"])}{unit}</div>{sub}</div>')
    _md(f'<div class="pg-kpis" style="grid-template-columns:repeat({len(items)},minmax(0,1fr))">'
        f'{"".join(cells)}</div>')


_BADGE = {"ok": "PASS", "warn": "CHECK", "bad": "FAIL", "info": "RESULT"}


def verdict(status: str, title: str, detail: str = "", badge: str | None = None) -> None:
    ic = {"ok": "ok", "warn": "warn", "bad": "bad", "info": "info"}[status]
    d = f'<div class="d">{_e(detail)}</div>' if detail else ""
    _md(f'<div class="pg-verdict {status}">{icon(ic, 30, "currentColor", 2)}<div><div class="t">{_e(title)}</div>{d}</div>'
        f'<span class="badge">{_e(badge or _BADGE[status])}</span></div>')


def module_cards(pages: list[str]) -> None:
    cards = []
    for p in pages:
        m = MODULES[p]
        ch = "".join(f'<span class="pg-chip">{_e(c)}</span>' for c in m["stds"])
        cards.append(f'<div class="pg-card"><div class="n">{_e(m["num"])}</div>'
                     f'<div class="ic">{icon(m["icon"], 24, "#fff", 1.8)}</div>'
                     f'<div class="pg-kicker">{_e(m["kicker"])}</div><h4>{_e(m["title"])}</h4>'
                     f'<p>{_e(m["q"])}</p><div class="chips">{ch}</div></div>')
    _md(f'<div class="pg-grid">{"".join(cards)}</div>')


def flow(steps: list[tuple[str, str]]) -> None:
    cells = "".join(f'<div class="st"><i>STEP {i + 1}</i><b>{_e(a)}</b>{_e(b)}</div>'
                    for i, (a, b) in enumerate(steps))
    _md(f'<div class="pg-flow">{cells}</div>')


def note(text_html: str) -> None:
    _md(f'<div class="pg-note">{text_html}</div>')


def footer(version: str) -> None:
    _md(f'<div class="pg-footer"><span><b>PIPEGUARD</b> v{_e(version)} · Cathodic protection &amp; '
        f'corroded-pipeline integrity screening</span><span>CSC-214 MatEIS · Metallurgy &amp; Materials '
        f'Engineering · for academic use</span></div>')


def fmt_life(x: float, nd: int = 1) -> str:
    return "∞" if isinstance(x, float) and math.isinf(x) else f"{x:,.{nd}f}"
