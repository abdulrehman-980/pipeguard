"""PDF engineering reports (ReportLab + matplotlib).

Each ``report_*`` function takes the result objects of one module and returns
the PDF as bytes, ready for a Streamlit download button or to write to disk.
"""

from __future__ import annotations

import io
import math
from pathlib import Path
from datetime import datetime

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from reportlab.lib import colors  # noqa: E402
from reportlab.lib.pagesizes import A4  # noqa: E402
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet  # noqa: E402
from reportlab.lib.units import mm  # noqa: E402
from reportlab.platypus import (Image, KeepTogether, Paragraph, SimpleDocTemplate,  # noqa: E402
                                Spacer, Table, TableStyle)

from . import __version__  # noqa: E402

LOGO = Path(__file__).resolve().parent / "assets" / "logo.png"

BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
GOOD, SERIOUS, CRITICAL, GREY = "#0aac23", "#f18a59", "#dc3c3d", "#8a8a8a"
INK = colors.HexColor("#191919")
HEAD_BG = colors.HexColor("#eef4fc")

plt.rcParams.update({
    "font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": "#e6e6e6", "grid.linewidth": 0.6,
    "axes.edgecolor": "#9a9a9a", "legend.frameon": False, "lines.linewidth": 2.0,
})

DISCLAIMER = ("Academic screening tool. Standard values are transcribed for teaching and must be "
              "verified against the licensed edition of each standard before any engineering decision.")


def _fmt(v, nd=3):
    if isinstance(v, float):
        if math.isinf(v):
            return "∞"
        if math.isnan(v):
            return "–"
        if v.is_integer() and abs(v) < 1e7:
            return f"{v:,.0f}"
        if v != 0 and (abs(v) >= 1e5 or abs(v) < 1e-3):
            return f"{v:.3e}"
        return f"{v:,.{nd}f}"
    return str(v)


class Report:
    """Minimal report builder: headings, paragraphs, tables and figures."""

    def __init__(self, title: str, module: str):
        self.title = title
        self.module = module
        ss = getSampleStyleSheet()
        self.h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=17, textColor=INK, spaceAfter=4)
        self.h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=12, textColor=INK,
                                 spaceBefore=10, spaceAfter=4, keepWithNext=1)
        self.body = ParagraphStyle("b", parent=ss["BodyText"], fontSize=9, leading=12)
        self.small = ParagraphStyle("s", parent=self.body, fontSize=7.5, leading=9.5,
                                    textColor=colors.HexColor("#666666"))
        self.cell = ParagraphStyle("c", parent=self.body, fontSize=8, leading=10)
        head = [Paragraph(f"PIPEGUARD - {title}", self.h1),
                Paragraph(f"{module} · generated {datetime.now():%Y-%m-%d %H:%M} · PIPEGUARD v{__version__}",
                          self.small)]
        if LOGO.exists():
            tbl = Table([[Image(str(LOGO), width=14 * mm, height=14 * mm), head]],
                        colWidths=[17 * mm, None], hAlign="LEFT")
            tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                                     ("LEFTPADDING", (0, 0), (-1, -1), 0)]))
            head = [tbl]
        self.story: list = head + [Spacer(1, 6)]

    def heading(self, text: str):
        self.story.append(Paragraph(text, self.h2))

    def text(self, text: str, small: bool = False):
        self.story.append(Paragraph(text, self.small if small else self.body))

    def bullets(self, items):
        for it in items:
            self.story.append(Paragraph("• " + it, self.body))

    def table(self, rows, header=None, col_widths=None):
        data = []
        if header:
            data.append([Paragraph(f"<b>{h}</b>", self.cell) for h in header])
        for r in rows:
            data.append([Paragraph(_fmt(c), self.cell) for c in r])
        tbl = Table(data, colWidths=col_widths, hAlign="LEFT", repeatRows=1 if header else 0)
        style = [("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#d0d0d0")),
                 ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                 ("TOPPADDING", (0, 0), (-1, -1), 2), ("BOTTOMPADDING", (0, 0), (-1, -1), 2)]
        if header:
            style.append(("BACKGROUND", (0, 0), (-1, 0), HEAD_BG))
        tbl.setStyle(TableStyle(style))
        self.story.append(tbl)
        self.story.append(Spacer(1, 4))

    def kv(self, pairs: dict, title: str | None = None):
        if title:
            self.heading(title)
        rows = [[k, v] for k, v in pairs.items()]
        self.table(rows, header=["Quantity", "Value"], col_widths=[85 * mm, 85 * mm])

    def figure(self, fig, width_mm: float = 170, caption: str | None = None):
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=170, bbox_inches="tight")
        plt.close(fig)
        buf.seek(0)
        w, h = fig.get_size_inches()
        img = Image(buf, width=width_mm * mm, height=width_mm * mm * h / w)
        items = [img]
        if caption:
            items.append(Paragraph(caption, self.small))
        self.story.append(KeepTogether(items))
        self.story.append(Spacer(1, 6))

    def build(self) -> bytes:
        self.story += [Spacer(1, 10), Paragraph(DISCLAIMER, self.small)]
        buf = io.BytesIO()

        def footer(canvas, doc):
            canvas.saveState()
            canvas.setFont("Helvetica", 7)
            canvas.setFillColor(colors.HexColor("#888888"))
            canvas.drawString(18 * mm, 10 * mm, f"PIPEGUARD · {self.title}")
            canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
            canvas.restoreState()

        doc = SimpleDocTemplate(buf, pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm,
                                topMargin=16 * mm, bottomMargin=18 * mm, title=f"PIPEGUARD - {self.title}",
                                author="PIPEGUARD")
        doc.build(self.story, onFirstPage=footer, onLaterPages=footer)
        return buf.getvalue()


def _pipe_section(r: Report, pipe: dict):
    r.kv({"API 5L grade": pipe["grade"], "Outside diameter D": f"{pipe['D']:.1f} mm",
          "Wall thickness t": f"{pipe['t']:.2f} mm", "SMYS / SMTS": f"{pipe['smys']:.0f} / {pipe['smts']:.0f} MPa",
          "D/t": f"{pipe['D'] / pipe['t']:.1f}"}, "Pipe data")


# ---------------------------------------------------------------------------
# Module 1
# ---------------------------------------------------------------------------
def report_galvanic(pipe: dict, inputs: dict, g) -> bytes:
    from .cp_current import demand_profile
    d = g.demand
    r = Report("Galvanic CP design", "Module 1 · CP current requirement (DNV-RP-B401)")
    _pipe_section(r, pipe)
    r.kv({k: v for k, v in inputs.items()}, "Design inputs")
    r.heading("Current demand  (Ic = Ac · fc · ic)")
    r.table([["Initial", d.fc_initial, d.i_initial, d.I_initial],
             ["Mean", d.fc_mean, d.i_mean, d.I_mean],
             ["Final", d.fc_final, d.i_final, d.I_final]],
            header=["Phase", "Coating breakdown fc", "Current density (A/m²)", "Current (A)"])
    r.heading("Anode sizing")
    r.table([["Mass (M = Icm·tf·8760/(u·ε))", g.n_by_mass],
             ["Initial current output", g.n_by_initial_current],
             ["Final current output", g.n_by_final_current]],
            header=["Criterion", "Anodes required"])
    r.kv({"Total net anode mass": f"{g.total_net_mass_kg:,.0f} kg",
          "Anodes selected": f"{g.n_anodes} (governed by {g.governing})",
          "Installed anode mass": f"{g.installed_mass_kg:,.0f} kg",
          "Anode resistance initial / final": f"{g.anode_R_initial:.4f} / {g.anode_R_final:.4f} Ω",
          "Output per anode initial / final": f"{g.Ia_initial:.3f} / {g.Ia_final:.3f} A",
          "Anode spacing": f"{g.spacing_m:,.0f} m" if g.spacing_m else "–"})
    yrs, Iy = demand_profile(d.area_m2, d.i_mean, inputs["a"], inputs["b"], d.design_life_y)
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.plot(yrs, Iy, color=BLUE, label="A·fc(t)·i_mean")
    ax.scatter([0], [d.I_initial], color=VIOLET, zorder=3, label="Initial demand")
    ax.scatter([d.design_life_y], [d.I_final], color=ORANGE, marker="D", zorder=3, label="Final demand")
    ax.axhline(g.n_anodes * g.Ia_final, color=AQUA, ls="--", lw=1.5, label="Anode output, end of life")
    ax.set_xlabel("Years in service"); ax.set_ylabel("Current (A)"); ax.legend(fontsize=8)
    r.figure(fig, caption="Current demand rises as the coating breaks down; the installed anodes must "
                          "exceed the final demand.")
    if g.notes:
        r.heading("Notes"); r.bullets(g.notes)
    return r.build()


def report_iccp(pipe: dict, inputs: dict, res, rho_s, La, da, Sa) -> bytes:
    from .cp_current import r_vertical_groundbed
    r = Report("Impressed-current CP design", "Module 1 · CP current requirement (ISO 15589-1)")
    _pipe_section(r, pipe)
    r.kv(inputs, "Design inputs")
    r.kv({"Design current": f"{res.I_design:.2f} A", "Anodes": res.n_anodes,
          "Groundbed resistance (Sunde)": f"{res.R_groundbed:.3f} Ω",
          "Pipe-to-earth resistance": f"{res.R_pipe_to_earth:.4f} Ω",
          "Total circuit resistance": f"{res.R_total:.3f} Ω",
          "Rectifier output voltage": f"{res.V_rectifier:.1f} V",
          "DC power": f"{res.P_dc_W:,.0f} W",
          "Rectifier rating": f"{res.rectifier_V_rating:.0f} V / {res.rectifier_A_rating:.0f} A",
          "Anode life": f"{_fmt(res.anode_life_y, 1)} years"}, "Results")
    ns = np.arange(1, 31)
    fig, ax = plt.subplots(figsize=(7, 3.0))
    ax.plot(ns, [r_vertical_groundbed(rho_s, int(n), La, da, Sa) for n in ns], color=BLUE)
    ax.axhline(1.0, color=GREY, ls=":", lw=1)
    ax.scatter([res.n_anodes], [res.R_groundbed], color=ORANGE, marker="D", zorder=3, label="Selected")
    ax.set_xlabel("Number of anodes"); ax.set_ylabel("Groundbed resistance (Ω)"); ax.legend()
    r.figure(fig, caption="Groundbed resistance versus number of anodes (Sunde). Dotted line: 1 Ω target.")
    if res.notes:
        r.heading("Notes"); r.bullets(res.notes)
    return r.build()


# ---------------------------------------------------------------------------
# Module 2
# ---------------------------------------------------------------------------
def report_cp_potential(pipe: dict, crit, assessed, summary: dict, att=None, att_inputs=None) -> bytes:
    from .cp_potential import STATUS_OVER, STATUS_PROTECTED, STATUS_PROTECTED_100, STATUS_UNDER, attenuation_profile
    r = Report("CP potential assessment", "Module 2 · NACE SP0169 / ISO 15589-1")
    _pipe_section(r, pipe)
    r.heading("Criteria applied")
    r.bullets(crit.basis + [f"Protection potential Ep = {crit.protection_potential:.0f} mV CSE; "
                            f"limiting potential El = {crit.limiting_potential:.0f} mV CSE."])
    r.kv({"Test points": summary["points"], "Compliance": f"{summary['compliance_pct']:.1f} %",
          "Non-compliant length": f"{summary['noncompliant_length_km']:.2f} km",
          "Mean / max IR drop": f"{summary['mean_ir_drop_mV']:.0f} / {summary['max_ir_drop_mV']:.0f} mV",
          **{f"Points: {k}": v for k, v in summary["counts"].items()}}, "Survey summary")
    fig, ax = plt.subplots(figsize=(7.2, 3.6))
    a = assessed
    ax.plot(a.chainage_km, a.on_mV, color=GREY, lw=1.2, label="ON")
    ax.plot(a.chainage_km, a.off_mV, color=BLUE, lw=1.8, label="Instant-OFF")
    if a.native_mV.notna().any():
        ax.plot(a.chainage_km, a.native_mV, color=VIOLET, lw=1.2, ls=":", label="Native")
    for st, col, mk in ((STATUS_PROTECTED, GOOD, "o"), (STATUS_PROTECTED_100, AQUA, "D"),
                        (STATUS_UNDER, CRITICAL, "x"), (STATUS_OVER, SERIOUS, "v")):
        s = a[a.status == st]
        if len(s):
            ax.scatter(s.chainage_km, s.off_mV, color=col, marker=mk, s=16, zorder=3, label=st)
    ax.axhline(crit.protection_potential, color=CRITICAL, ls="--", lw=1)
    ax.axhline(crit.limiting_potential, color=SERIOUS, ls="--", lw=1)
    ax.invert_yaxis()
    ax.set_xlabel("Chainage (km)"); ax.set_ylabel("Potential (mV vs CSE)")
    ax.legend(fontsize=7, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.18))
    r.figure(fig, caption="Pipe-to-soil potential profile; more negative plotted upward. Dashed lines: Ep and El.")
    bad = a[a.status.isin([STATUS_UNDER, STATUS_OVER])]
    if len(bad):
        r.heading(f"Non-compliant points ({len(bad)})")
        r.table(bad[["chainage_km", "on_mV", "off_mV", "native_mV", "ir_drop_mV", "shift_mV", "status"]]
                .head(60).values.tolist(),
                header=["KP (km)", "ON", "OFF", "Native", "IR drop", "Shift", "Status"])
    if att is not None:
        r.heading("Attenuation and drain-point reach")
        r.kv({**(att_inputs or {}), "Attenuation constant α": f"{att.alpha_per_km:.4f} /km",
              "Characteristic resistance Rk": f"{att.Rk_ohm:.4f} Ω",
              "Protected reach each side": f"{att.max_reach_km:.2f} km",
              "Drain current": f"{att.drain_current_A:.3f} A", "Model": att.reach_type})
    return r.build()


# ---------------------------------------------------------------------------
# Module 3
# ---------------------------------------------------------------------------
def report_corrosion(pipe: dict, method: str, inputs: dict, rate: float) -> bytes:
    from .corrosion import mpy_from_mm_y, severity_class
    r = Report("Corrosion rate", "Module 3 · ASTM G102 / G1 / NACE SP0775")
    _pipe_section(r, pipe)
    r.kv({"Data source": method, **inputs}, "Inputs")
    r.kv({"Corrosion rate": f"{rate:.4f} mm/y ({mpy_from_mm_y(rate):.2f} mpy)",
          "NACE SP0775 category": severity_class(rate),
          "Years to lose 80 % of wall (uniform)": _fmt(0.8 * pipe["t"] / rate, 1) if rate > 0 else "∞"},
         "Result")
    yrs = np.linspace(0, 30, 61)
    fig, ax = plt.subplots(figsize=(7, 2.8))
    ax.plot(yrs, pipe["t"] - rate * yrs, color=BLUE)
    ax.axhline(0.2 * pipe["t"], color=CRITICAL, ls="--", lw=1)
    ax.set_xlabel("Years from now"); ax.set_ylabel("Remaining wall (mm)")
    r.figure(fig, caption="Remaining wall under uniform loss at this rate. Dashed: 20 % of nominal wall.")
    return r.build()


# ---------------------------------------------------------------------------
# Module 4
# ---------------------------------------------------------------------------
def report_remaining_life(pipe: dict, inputs: dict, rows: list[dict], lives: dict, curves: dict,
                          maop: float) -> bytes:
    r = Report("Corroded-pipe remaining life", "Module 4 · ASME B31G / DNV-RP-F101")
    _pipe_section(r, pipe)
    r.kv(inputs, "Defect, operation and growth")
    r.heading("Results by method")
    r.table([[x["Method"], x["Pf"], x["P_safe"], x["ERF"], x["Acceptable"], x["Life"], x["Reinspect"], x["Limit"]]
             for x in rows],
            header=["Method", "Pf (MPa)", "P_safe (MPa)", "ERF", "OK now", "Life (y)", "Re-inspect (y)", "Limited by"])
    cmap = {"B31G original": ORANGE, "B31G modified": BLUE, "DNV-RP-F101": AQUA}
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.4))
    for m, rl in lives.items():
        a1.plot(rl.t_series, rl.P_safe_series, color=cmap[m], label=m)
    a1.axhline(maop, color=CRITICAL, ls="--", lw=1)
    a1.set_xlabel("Years from now"); a1.set_ylabel("P_safe (MPa)"); a1.legend(fontsize=7)
    for m, (Ls, dts) in curves.items():
        a2.plot(Ls, dts, color=cmap[m], label=m)
    a2.scatter([inputs["L (mm)"]], [inputs["d (mm)"] / pipe["t"]], color="#191919", marker="x", s=40, zorder=3)
    a2.axhline(0.8, color=CRITICAL, ls="--", lw=1)
    a2.set_ylim(0, 1); a2.set_xlabel("Defect length L (mm)"); a2.set_ylabel("d/t")
    fig.tight_layout()
    r.figure(fig, caption="Left: safe pressure vs time (dashed MAOP). Right: acceptance curves at MAOP; "
                          "× marks the defect today.")
    r.text("Level-1 methods for single, isolated, axially oriented metal loss under internal pressure only.", small=True)
    return r.build()


# ---------------------------------------------------------------------------
# Module 5
# ---------------------------------------------------------------------------
def report_probabilistic(pipe: dict, inp, res, det_years: float, target: float) -> bytes:
    s = res.summary(target)
    r = Report("Probabilistic remaining life", "Module 5 · Monte Carlo reliability analysis")
    _pipe_section(r, pipe)
    r.heading("Random variables")
    r.table([["Reported depth d0", "Normal", f"{inp.d0:.2f} mm", f"σ = {inp.d0_sd:.3f} mm"],
             ["Reported length L0", "Normal", f"{inp.L0:.1f} mm", f"σ = {inp.L0_sd:.2f} mm"],
             ["Wall thickness", "Normal", f"{inp.t:.2f} mm", f"COV {inp.t_cov:.3f}"],
             ["Yield strength", "Normal", f"{inp.sy_bias:.2f} × SMYS", f"COV {inp.sy_cov:.3f}"],
             ["Tensile strength", "Normal", f"{inp.su_bias:.2f} × SMTS", f"COV {inp.su_cov:.3f}"],
             ["Depth growth rate", "Lognormal", f"{inp.rate_mean:.4f} mm/y", f"COV {inp.rate_cov:.2f}"],
             ["Operating pressure", "Normal", f"{inp.p_mean:.2f} MPa", f"COV {inp.p_cov:.3f}"],
             ["Model error", "Normal", f"{inp.model_mean:.2f}", f"COV {inp.model_cov:.3f}"]],
            header=["Variable", "Distribution", "Mean", "Scatter"])
    r.kv({"Burst model": inp.method, "Samples N": f"{inp.n:,}", "Seed": inp.seed,
          f"Years to PoF {target:.0e}": _fmt(s["years_to_target"], 2),
          "Deterministic life (SF 1.39, module 4)": _fmt(det_years, 2),
          "Median failure year": _fmt(s["median_failure_year"], 2),
          f"PoF at {inp.horizon_y:.0f} y": f"{s['pof_at_horizon']:.4f}",
          "Share of failures that burst": _fmt(s["burst_share_of_failures"], 3)}, "Results")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9, 3.4))
    a1.semilogy(res.years, np.maximum(res.pof_total, 1e-9), color=BLUE, label="Total")
    a1.semilogy(res.years, np.maximum(res.pof_burst, 1e-9), color=ORANGE, lw=1.5, label="Burst")
    a1.semilogy(res.years, np.maximum(res.pof_leak, 1e-9), color=AQUA, lw=1.5, ls="--", label="Leak")
    a1.axhline(target, color=CRITICAL, ls="--", lw=1)
    if math.isfinite(det_years):
        a1.axvline(det_years, color=GREY, ls=":", lw=1)
    a1.set_ylim(max(0.5 / inp.n, 1e-6), 1.2)
    a1.set_xlabel("Years from now"); a1.set_ylabel("Cumulative PoF"); a1.legend(fontsize=7)
    sens = res.sensitivity
    a2.barh(list(sens.index[::-1]), list(sens.values[::-1]), color=BLUE)
    a2.axvline(0, color=GREY, lw=0.8); a2.set_xlim(-1, 1)
    a2.set_xlabel("Spearman ρ with failure time")
    fig.tight_layout()
    r.figure(fig, caption="Left: probability of failure vs time (dashed: target; dotted: deterministic life). "
                          "Right: sensitivity; negative ρ = larger value → earlier failure.")
    r.heading("Notes"); r.bullets(res.notes)
    return r.build()
