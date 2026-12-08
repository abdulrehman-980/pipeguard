"""PIPEGUARD - interactive Streamlit front end.

Run:  streamlit run app/streamlit_app.py
"""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from statistics import NormalDist

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeguard import __version__  # noqa: E402
from pipeguard import cp_current as C  # noqa: E402
from pipeguard import cp_potential as P  # noqa: E402
from pipeguard import corrosion as K  # noqa: E402
from pipeguard import history as H  # noqa: E402
from pipeguard import integrity as I  # noqa: E402
from pipeguard import probabilistic as MC  # noqa: E402
from pipeguard import reports as R  # noqa: E402
from pipeguard import data as DATA  # noqa: E402

# --- palette (validated reference palette: categorical order + status) -----
BLUE, ORANGE, AQUA, VIOLET = "#257de0", "#f47230", "#00b894", "#6a4ce2"
GOOD, WARNING, SERIOUS, CRITICAL = "#0aac23", "#fbb315", "#f18a59", "#dc3c3d"
GREY = "#8a8a8a"
STATUS_STYLE = {
    P.STATUS_PROTECTED: (GOOD, "circle"),
    P.STATUS_PROTECTED_100: (AQUA, "diamond"),
    P.STATUS_UNDER: (CRITICAL, "x"),
    P.STATUS_OVER: (SERIOUS, "triangle-down"),
    P.STATUS_NO_DATA: (GREY, "circle-open"),
}

st.set_page_config(page_title="PIPEGUARD", page_icon="🛡️", layout="wide")


def fig_layout(fig: go.Figure, title: str, x: str, y: str, height: int = 420) -> go.Figure:
    fig.update_layout(
        title=dict(text=title, x=0, font=dict(size=16)),
        xaxis_title=x, yaxis_title=y, height=height, hovermode="x unified",
        margin=dict(l=10, r=10, t=50, b=10), template="plotly_white",
        legend=dict(orientation="h", yanchor="top", y=-0.18, xanchor="left", x=0),
    )
    fig.update_xaxes(showgrid=True, gridcolor="#ececec", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="#ececec", zeroline=False)
    return fig


def save_button(module: str, inputs: dict, outputs: dict, key: str) -> None:
    c1, c2, c3 = st.columns([2, 1, 1])
    label = c1.text_input("Run label (optional)", key=f"lbl_{key}")
    if c2.button("💾 Save to history", key=f"save_{key}"):
        rid = H.save_run(module, inputs, outputs, label)
        st.success(f"Saved as run #{rid}")
    c3.download_button("⬇️ Download JSON", json.dumps(H._clean({"module": module, "inputs": inputs,
                                                                "outputs": outputs}), indent=2),
                       file_name=f"pipeguard_{module}.json", mime="application/json", key=f"dl_{key}")


def pdf_button(make_pdf, filename: str, key: str) -> None:
    """One-click PDF engineering report for the current analysis."""
    try:
        data = make_pdf()
    except Exception as e:  # report generation must never break the page
        st.warning(f"PDF report could not be generated: {e}")
        return
    st.download_button("📄 Download PDF report", data, file_name=filename, mime="application/pdf",
                       key=f"pdf_{key}", type="primary")


def fmt(x: float, nd: int = 2) -> str:
    return "∞" if isinstance(x, float) and math.isinf(x) else f"{x:,.{nd}f}"


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
st.sidebar.title("🛡️ PIPEGUARD")
st.sidebar.caption(f"Pipeline CP & integrity screening · v{__version__}")
page = st.sidebar.radio(
    "Module",
    ["Overview", "1 · CP current requirement", "2 · CP potential assessment",
     "3 · Corrosion rate", "4 · Remaining-life screening", "5 · Probabilistic remaining life",
     "Validation", "Run history"],
)
st.sidebar.divider()
st.sidebar.markdown("**Pipe data (shared by all modules)**")
grade = st.sidebar.selectbox("API 5L grade", list(DATA.API5L_GRADES), index=3)
smys, smts = DATA.API5L_GRADES[grade]
D = st.sidebar.number_input("Outside diameter D (mm)", 60.0, 2000.0, 508.0, 0.1)
t = st.sidebar.number_input("Wall thickness t (mm)", 2.0, 60.0, 9.5, 0.1)
PIPE = dict(grade=grade, D=D, t=t, smys=smys, smts=smts)
st.sidebar.caption(f"SMYS {smys:.0f} MPa · SMTS {smts:.0f} MPa · D/t = {D / t:.1f}")
if t >= D / 2:
    st.sidebar.error("Wall thickness must be less than D/2.")
    st.stop()

# ---------------------------------------------------------------------------
if page == "Overview":
    st.title("PIPEGUARD")
    st.subheader("Cathodic protection design, CP potential assessment and corroded-pipeline remaining-life screening")
    st.markdown(
        """
PIPEGUARD links three engineering questions a pipeline integrity engineer asks:

| Module | Question | Basis |
|---|---|---|
| **1 · CP current requirement** | How much protective current, and how many anodes / what rectifier? | DNV-RP-B401, DNV-RP-F103, ISO 15589-1/-2 |
| **2 · CP potential assessment** | Is the pipe actually protected along its length? | NACE SP0169, ISO 15589-1 |
| **3 · Corrosion rate** | How fast is the wall being lost? | ASTM G102, ASTM G1, NACE SP0775 |
| **4 · Remaining-life screening** | How long until a corrosion defect becomes unsafe? | ASME B31G (original & modified), DNV-RP-F101 |
| **5 · Probabilistic remaining life** | What is the probability the defect has failed by year T? | Monte Carlo reliability analysis (CSA Z662 Annex O style) |

Set the pipe geometry and grade in the sidebar; every module uses it.

> ⚠️ **Academic screening tool.** Values from standards are transcribed for teaching
> and must be checked against the licensed edition before any real design decision.
"""
    )
    st.info("Worked examples from ASME B31G-1991 are reproduced on the **Validation** page.")

# ---------------------------------------------------------------------------
elif page == "1 · CP current requirement":
    st.title("1 · CP current requirement")
    route = st.radio("System type", ["Galvanic anodes (submerged / offshore)", "Impressed current (buried / onshore)"],
                     horizontal=True)
    length_km = st.number_input("Protected pipeline length (km)", 0.01, 2000.0, 20.0)
    life = st.number_input("Design life (years)", 1.0, 60.0, 25.0)
    area = C.pipe_surface_area(D, length_km * 1000)
    st.caption(f"External surface area A = π·D·L = **{area:,.0f} m²**")

    if route.startswith("Galvanic"):
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("**Environment** (DNVGL-RP-B401 Tables A-1/A-2)")
            env = st.selectbox("Exposure", ["Seawater", "Buried in sediment"])
            depth = st.selectbox("Water depth", DATA.DEPTH_BANDS)
            climate = st.selectbox("Climatic region", DATA.CLIMATES)
            if env == "Seawater":
                ii, im, iff = DATA.DNV_CURRENT_DENSITY[depth][climate]
            else:
                ii = im = iff = DATA.DNV_SEDIMENT_CURRENT_DENSITY
            st.caption(f"Bare-steel current density i (A/m²): initial {ii}, mean {im}, final {iff}")
            rho = st.number_input("Electrolyte resistivity ρ (Ω·m)", 0.1, 50.0,
                                  0.30 if env == "Seawater" else 1.30)
        with c2:
            st.markdown("**Coating breakdown**  fc = a + b·t")
            presets = ["Pipeline coating (user-defined)"] + list(DATA.DNV_COATING_CONSTANTS)
            cat = st.selectbox("Coating", presets)
            if cat == presets[0]:
                a = st.number_input("a", 0.0, 1.0, 0.01, 0.001, format="%.4f",
                                    help="Take from DNV-RP-F103 / ISO 15589-2 for the linepipe and field-joint coating.")
                b = st.number_input("b (1/year)", 0.0, 0.1, 0.0003, 0.0001, format="%.5f")
            else:
                band = "0-30 m" if depth == "0-30 m" else ">30 m"
                a, b = DATA.DNV_COATING_CONSTANTS[cat][band]
                st.caption(f"a = {a}, b = {b} (depth {band})")
        with c3:
            st.markdown("**Anode**")
            mat = st.selectbox("Anode alloy", list(DATA.ANODE_MATERIALS),
                               index=0 if env == "Seawater" else 1)
            cap, Ea = DATA.ANODE_MATERIALS[mat]
            shape = st.selectbox("Anode type", ["bracelet", "slender", "flush"])
            ufac = {"bracelet": "Short flush-mounted / bracelet (half-shell)",
                    "slender": "Long slender stand-off (L ≥ 4r)",
                    "flush": "Long flush-mounted (L ≥ 4·width)"}[shape]
            u = st.number_input("Utilisation factor u", 0.5, 1.0, DATA.UTILISATION_FACTORS[ufac])
            m_a = st.number_input("Net mass per anode (kg)", 1.0, 2000.0, 100.0)
            if shape == "bracelet":
                dims = {"exposed_area_m2": st.number_input("Exposed area (m²)", 0.01, 20.0, 0.6)}
            elif shape == "slender":
                dims = {"length_m": st.number_input("Length (m)", 0.1, 5.0, 1.5),
                        "radius_m": st.number_input("Equivalent radius (m)", 0.01, 1.0, 0.08)}
            else:
                dims = {"length_m": st.number_input("Length (m)", 0.1, 5.0, 1.0),
                        "width_m": st.number_input("Width (m)", 0.01, 2.0, 0.2)}
            st.caption(f"ε = {cap:.0f} A·h/kg · Ea = {Ea} V Ag/AgCl")
        try:
            dem = C.current_demand(area, life, ii, im, iff, a, b)
            g = C.galvanic_design(dem, m_a, u, cap, Ea, rho, shape, dims,
                                  DATA.DNV_DESIGN_PROTECTIVE_POTENTIAL, length_km * 1000,
                                  DATA.ANODE_DENSITY["Zn" if "Zinc" in mat else "Al"])
        except ValueError as e:
            st.error(str(e))
            st.stop()
        st.divider()
        k = st.columns(5)
        k[0].metric("Initial demand", f"{dem.I_initial:,.1f} A")
        k[1].metric("Mean demand", f"{dem.I_mean:,.1f} A")
        k[2].metric("Final demand", f"{dem.I_final:,.1f} A")
        k[3].metric("Anodes required", f"{g.n_anodes}", help=f"Governed by {g.governing}")
        k[4].metric("Spacing", f"{g.spacing_m:,.0f} m" if g.spacing_m else "–")
        left, right = st.columns([3, 2])
        with left:
            yrs, Iy = C.demand_profile(area, im, a, b, life)
            fig = go.Figure()
            fig.add_scatter(x=yrs, y=Iy, name="A·fc(t)·i_mean", line=dict(color=BLUE, width=2))
            supply = g.n_anodes * g.Ia_final
            fig.add_hline(y=dem.I_mean, line=dict(color=GREY, dash="dot", width=1),
                          annotation_text=f"Mean {dem.I_mean:,.0f} A")
            fig.add_scatter(x=[0], y=[dem.I_initial], mode="markers", name="Initial demand",
                            marker=dict(color=VIOLET, size=10, symbol="circle"))
            fig.add_scatter(x=[life], y=[dem.I_final], mode="markers", name="Final demand",
                            marker=dict(color=ORANGE, size=10, symbol="diamond"))
            fig.add_scatter(x=[0, life], y=[supply, supply], name="Anode output at end of life",
                            line=dict(color=AQUA, width=2, dash="dash"))
            st.plotly_chart(fig_layout(fig, "Current demand grows as the coating breaks down",
                                       "Years in service", "Current (A)"), width="stretch")
        with right:
            st.markdown("**Sizing checks** (number of anodes needed by each criterion)")
            chk = pd.DataFrame({
                "Criterion": ["Mass (mean current × life)", "Initial current output", "Final current output"],
                "Anodes": [g.n_by_mass, g.n_by_initial_current, g.n_by_final_current],
            })
            st.dataframe(chk, hide_index=True, width="stretch")
            st.markdown(
                f"- Total net anode mass **{g.total_net_mass_kg:,.0f} kg** "
                f"(M = Icm·tf·8760 / (u·ε))\n"
                f"- Anode resistance: initial **{g.anode_R_initial:.3f} Ω**, final **{g.anode_R_final:.3f} Ω**\n"
                f"- Output per anode: initial **{g.Ia_initial:.2f} A**, final **{g.Ia_final:.2f} A** "
                f"(ΔE = {DATA.DNV_DESIGN_PROTECTIVE_POTENTIAL - Ea:+.2f} V)\n"
                f"- Coating breakdown: fci {dem.fc_initial:.3f} · fcm {dem.fc_mean:.3f} · fcf {dem.fc_final:.3f}"
            )
            for n in g.notes:
                st.caption("ℹ️ " + n)
        pdf_button(lambda: R.report_galvanic(PIPE, {
            "Pipeline length": f"{length_km} km", "Surface area": f"{area:,.0f} m²", "Design life": f"{life:.0f} y",
            "Environment": f"{env}, {depth}, {climate}", "Resistivity": f"{rho} Ω·m", "a": a, "b": b,
            "Anode": f"{mat}, {shape}", "Net mass per anode": f"{m_a} kg", "Utilisation u": u,
            "Capacity ε / Ea": f"{cap:.0f} A·h/kg / {Ea} V"}, g), "pipeguard_cp_galvanic.pdf", "galv")
        save_button("cp_current_galvanic",
                    dict(D=D, length_km=length_km, life=life, env=env, depth=depth, climate=climate,
                         a=a, b=b, rho=rho, anode=mat, shape=shape, dims=dims, u=u, mass=m_a),
                    g.as_dict(), "galv")
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            st.markdown("**Current demand**")
            soil = st.selectbox("Soil condition", list(DATA.SOIL_BARE_CURRENT_DENSITY_mA), index=1)
            i_bare = st.number_input("Bare-steel current density (mA/m²)", 1.0, 500.0,
                                     DATA.SOIL_BARE_CURRENT_DENSITY_mA[soil])
            fc = st.slider("Coating breakdown at end of life (%)", 0.1, 50.0, 5.0) / 100
            sf = st.number_input("Design safety factor", 1.0, 3.0, 1.25)
        with c2:
            st.markdown("**Groundbed** (vertical anodes in a line)")
            rho_s = st.number_input("Soil resistivity at groundbed ρ (Ω·m)", 1.0, 5000.0, 30.0)
            atype = st.selectbox("Anode type", list(DATA.ICCP_ANODE_TYPES))
            La = st.number_input("Anode (backfill column) length (m)", 0.5, 10.0, 2.1)
            da = st.number_input("Backfill column diameter (m)", 0.05, 1.0, 0.25)
            Sa = st.number_input("Anode spacing (m)", 1.0, 30.0, 5.0)
        with c3:
            st.markdown("**Rectifier & life**")
            imax = st.number_input("Max current per anode (A)", 0.5, 50.0, 3.0)
            wa = st.number_input("Mass per anode (kg)", 0.1, 200.0, 30.0)
            ua = st.number_input("Anode utilisation", 0.3, 1.0, 0.8)
            coat = st.selectbox("Coating (pipe-to-earth resistance)", list(DATA.COATING_RESISTANCE), index=2)
            rcab = st.number_input("Cable resistance (Ω)", 0.0, 5.0, 0.10)
        try:
            Id = C.iccp_current_demand(area, i_bare, fc, sf)
            r = C.iccp_design(Id, rho_s, La, da, Sa, imax, wa, DATA.ICCP_ANODE_TYPES[atype], ua,
                              area, DATA.COATING_RESISTANCE[coat], rcab)
        except ValueError as e:
            st.error(str(e))
            st.stop()
        st.divider()
        k = st.columns(5)
        k[0].metric("Design current", f"{Id:,.2f} A")
        k[1].metric("Anodes", f"{r.n_anodes}")
        k[2].metric("Groundbed R", f"{r.R_groundbed:.3f} Ω")
        k[3].metric("Rectifier", f"{r.rectifier_V_rating:.0f} V / {r.rectifier_A_rating:.0f} A")
        k[4].metric("Anode life", f"{fmt(r.anode_life_y, 1)} y")
        ns = np.arange(1, 31)
        Rn = [C.r_vertical_groundbed(rho_s, int(n), La, da, Sa) for n in ns]
        fig = go.Figure()
        fig.add_scatter(x=ns, y=Rn, name="Groundbed resistance (Sunde)", line=dict(color=BLUE, width=2),
                        hovertemplate="%{x} anodes: %{y:.3f} Ω<extra></extra>")
        fig.add_hline(y=1.0, line=dict(color=GREY, dash="dot"), annotation_text="1 Ω design target")
        fig.add_scatter(x=[r.n_anodes], y=[r.R_groundbed], mode="markers", name="Selected",
                        marker=dict(color=ORANGE, size=11, symbol="diamond"))
        st.plotly_chart(fig_layout(fig, "Adding anodes lowers groundbed resistance with diminishing returns",
                                   "Number of anodes", "Resistance (Ω)"), width="stretch")
        st.markdown(
            f"- Circuit: R_gb {r.R_groundbed:.3f} + R_pipe-earth {r.R_pipe_to_earth:.4f} + R_cable "
            f"{r.R_cable:.3f} = **{r.R_total:.3f} Ω**\n"
            f"- Rectifier output V = I·R + 2 V back-EMF = **{r.V_rectifier:.1f} V**, DC power **{r.P_dc_W:,.0f} W**\n"
            f"- Rating includes ×1.3 margin and is rounded up to a standard size."
        )
        for n in r.notes:
            st.warning(n)
        pdf_button(lambda: R.report_iccp(PIPE, {
            "Pipeline length": f"{length_km} km", "Surface area": f"{area:,.0f} m²",
            "Bare-steel current density": f"{i_bare} mA/m²", "Coating breakdown": f"{fc:.1%}",
            "Safety factor": sf, "Soil resistivity": f"{rho_s} Ω·m", "Anode type": atype,
            "Anode L × d × spacing": f"{La} m × {da} m × {Sa} m", "Coating": coat}, r, rho_s, La, da, Sa),
            "pipeguard_cp_iccp.pdf", "iccp")
        save_button("cp_current_iccp",
                    dict(D=D, length_km=length_km, life=life, i_bare=i_bare, fc=fc, sf=sf, rho=rho_s,
                         anode=atype, La=La, da=da, Sa=Sa, coat=coat), r.as_dict(), "iccp")

# ---------------------------------------------------------------------------
elif page == "2 · CP potential assessment":
    st.title("2 · CP potential assessment")
    c1, c2 = st.columns([1, 2])
    with c1:
        st.markdown("**Site conditions → criteria** (ISO 15589-1 Table 1)")
        temp = st.number_input("Pipe temperature (°C)", -10.0, 120.0, 20.0)
        rs = st.number_input("Soil resistivity (Ω·m)", 1.0, 10000.0, 50.0)
        srb = st.checkbox("Anaerobic / sulfate-reducing bacteria")
        scc = st.checkbox("High-pH SCC susceptible")
        mix = st.checkbox("Mixed metals or stray-current interference")
        crit = P.resolve_criteria(temp, rs, srb, smys, scc, mix)
        st.metric("Protection potential Ep", f"{crit.protection_potential:.0f} mV CSE")
        st.metric("Limiting potential El", f"{crit.limiting_potential:.0f} mV CSE")
        for line in crit.basis:
            st.caption("• " + line)
    with c2:
        tab1, tab2, tab3 = st.tabs(["Survey (CIPS / test posts)", "Attenuation & drain-point reach",
                                    "Reference electrode converter"])
        with tab1:
            up = st.file_uploader("Upload CSV with chainage_km, on_mV, off_mV [, native_mV] (vs CSE)",
                                  type="csv")
            if up is not None:
                df = pd.read_csv(up)
            else:
                df = pd.read_csv(ROOT / "data" / "sample_cips_survey.csv")
                st.caption("Showing the bundled synthetic sample survey (`data/sample_cips_survey.csv`).")
            try:
                res = P.assess_survey(df, crit)
            except ValueError as e:
                st.error(str(e))
                st.stop()
            s = P.survey_summary(res)
            k = st.columns(4)
            k[0].metric("Points", s["points"])
            k[1].metric("Compliant", f"{s['compliance_pct']:.1f} %")
            k[2].metric("Non-compliant length", f"{s['noncompliant_length_km']:.2f} km")
            k[3].metric("Mean IR drop", f"{s['mean_ir_drop_mV']:.0f} mV")
            fig = go.Figure()
            fig.add_scatter(x=res.chainage_km, y=res.on_mV, name="ON potential", mode="lines",
                            line=dict(color=GREY, width=1.5))
            fig.add_scatter(x=res.chainage_km, y=res.off_mV, name="Instant-OFF potential", mode="lines",
                            line=dict(color=BLUE, width=2))
            if res.native_mV.notna().any():
                fig.add_scatter(x=res.chainage_km, y=res.native_mV, name="Native potential", mode="lines",
                                line=dict(color=VIOLET, width=1.5, dash="dot"))
            for stt, (col, sym) in STATUS_STYLE.items():
                sub = res[res.status == stt]
                if len(sub):
                    fig.add_scatter(x=sub.chainage_km, y=sub.off_mV, mode="markers", name=stt,
                                    marker=dict(color=col, symbol=sym, size=8,
                                                line=dict(color="white", width=1)))
            fig.add_hline(y=crit.protection_potential, line=dict(color=CRITICAL, dash="dash", width=1),
                          annotation_text=f"Ep {crit.protection_potential:.0f} mV")
            fig.add_hline(y=crit.limiting_potential, line=dict(color=SERIOUS, dash="dash", width=1),
                          annotation_text=f"El {crit.limiting_potential:.0f} mV")
            fig.update_yaxes(autorange="reversed")
            st.plotly_chart(fig_layout(fig, "Pipe-to-soil potential profile (more negative plotted up)",
                                       "Chainage (km)", "Potential (mV vs CSE)", 500), width="stretch")
            fig2 = go.Figure()
            fig2.add_bar(x=res.chainage_km, y=res.ir_drop_mV, name="IR drop", marker_color=BLUE)
            st.plotly_chart(fig_layout(fig2, "IR drop (OFF − ON): the error an ON-only survey would carry",
                                       "Chainage (km)", "IR drop (mV)", 300), width="stretch")
            bad = res[res.status.isin([P.STATUS_UNDER, P.STATUS_OVER])]
            with st.expander(f"Non-compliant points ({len(bad)})", expanded=len(bad) > 0):
                st.dataframe(bad, hide_index=True, width="stretch")
            st.download_button("⬇️ Download assessed survey (CSV)", res.to_csv(index=False),
                               "pipeguard_cp_assessment.csv", "text/csv")
            save_button("cp_potential", dict(criteria=crit.as_dict(), n_points=len(df)), s, "pot")
            pdf_slot = st.empty()
        with tab2:
            st.markdown("Transmission-line model: ΔE(x) = ΔE₀·e^(−αx), α = √(Rs/Rl)")
            coat = st.selectbox("Coating quality", list(DATA.COATING_RESISTANCE), index=1)
            rc = st.number_input("Specific coating resistance (Ω·m²)", 1.0, 1e8,
                                 float(DATA.COATING_RESISTANCE[coat]), format="%.0f")
            native = st.number_input("Native potential (mV CSE)", -900.0, -300.0, -600.0)
            drain = st.number_input("Polarized potential at drain point (mV CSE)", -1500.0, -500.0,
                                    max(crit.limiting_potential + 50, -1150.0))
            finite = st.checkbox("Finite section with insulating joint at far end")
            dE0 = native - drain
            dEmin = native - crit.protection_potential
            att = None
            try:
                att = P.attenuation(D, t, rc, dE0, dEmin, finite)
            except ValueError as e:
                st.error(f"{e}. The drain potential must be more negative than Ep and native must be more positive than Ep.")
            else:
                k = st.columns(3)
                k[0].metric("Reach each side", f"{att.max_reach_km:,.1f} km")
                k[1].metric("Drain current", f"{att.drain_current_A:.3f} A")
                k[2].metric("α", f"{att.alpha_per_km:.4f} /km")
                x, sh = P.attenuation_profile(att, dE0, finite)
                fig = go.Figure()
                fig.add_scatter(x=x, y=native - sh, name="Polarized potential", line=dict(color=BLUE, width=2))
                fig.add_hline(y=crit.protection_potential, line=dict(color=CRITICAL, dash="dash", width=1),
                              annotation_text="Ep")
                fig.add_vline(x=att.max_reach_km, line=dict(color=GREY, dash="dot"),
                              annotation_text=f"{att.max_reach_km:.1f} km")
                fig.update_yaxes(autorange="reversed")
                st.plotly_chart(fig_layout(fig, "Protection decays with distance from the drain point",
                                           "Distance from drain point (km)", "Potential (mV CSE)"),
                                width="stretch")
                st.caption(f"Rs = {att.Rs_ohm_per_m:.3e} Ω/m · Rl = {att.Rl_ohm_m:,.0f} Ω·m · "
                           f"Rk = {att.Rk_ohm:.3f} Ω · {att.reach_type}")
        with tab3:
            refs = list(DATA.REFERENCE_ELECTRODES_VS_SHE)
            v = st.number_input("Potential (mV)", -3000.0, 3000.0, -800.0)
            fr = st.selectbox("Measured against", refs, index=refs.index("Ag/AgCl (seawater)"))
            to = st.selectbox("Convert to", refs, index=0)
            st.metric("Converted", f"{P.convert_reference(v, fr, to):.0f} mV vs {to}")
    with pdf_slot.container():
        pdf_button(lambda: R.report_cp_potential(
            PIPE, crit, res, s, att, {"Coating resistance": f"{rc:,.0f} Ω·m²", "Native potential": f"{native:.0f} mV",
                                      "Drain-point potential": f"{drain:.0f} mV"}),
            "pipeguard_cp_potential.pdf", "pot")

# ---------------------------------------------------------------------------
elif page == "3 · Corrosion rate":
    st.title("3 · Corrosion rate")
    method = st.radio("Source of data", ["Repeat inspections (ILI)", "Electrochemical (icorr / LPR)",
                                         "Mass-loss coupon", "Pipe age"], horizontal=True)
    metal = st.selectbox("Metal", list(DATA.METALS))
    EW, rho = DATA.METALS[metal]["EW"], DATA.METALS[metal]["rho"]
    try:
        if method.startswith("Repeat"):
            c = st.columns(4)
            d1 = c[0].number_input("Depth at 1st inspection (mm)", 0.0, 50.0, 1.2)
            y1 = c[1].number_input("Year of 1st inspection", 1950.0, 2100.0, 2018.0)
            d2 = c[2].number_input("Depth at 2nd inspection (mm)", 0.0, 50.0, 2.1)
            y2 = c[3].number_input("Year of 2nd inspection", 1950.0, 2100.0, 2024.0)
            cr = K.rate_from_inspections(d1, y1, d2, y2)
        elif method.startswith("Electro"):
            mode = st.radio("Input", ["icorr directly", "Polarization resistance Rp (Stern-Geary)"])
            if mode == "icorr directly":
                icorr = st.number_input("icorr (µA/cm²)", 0.001, 10000.0, 10.0)
            else:
                c = st.columns(3)
                rp = c[0].number_input("Rp (Ω·cm²)", 1.0, 1e8, 2500.0)
                ba = c[1].number_input("βa (mV/dec)", 10.0, 500.0, 120.0)
                bc = c[2].number_input("βc (mV/dec)", 10.0, 500.0, 120.0)
                icorr = K.stern_geary_icorr(rp, ba, bc)
                st.caption(f"icorr = B/Rp = {icorr:.3f} µA/cm²")
            cr = K.rate_from_icorr(icorr, EW, rho)
        elif method.startswith("Mass"):
            c = st.columns(3)
            W = c[0].number_input("Mass loss (g)", 0.0001, 1000.0, 0.35)
            Acm = c[1].number_input("Exposed area (cm²)", 0.1, 1e4, 20.0)
            hrs = c[2].number_input("Exposure (h)", 1.0, 1e6, 2160.0)
            cr = K.rate_from_mass_loss(W, Acm, hrs, rho)
        else:
            c = st.columns(3)
            dd = c[0].number_input("Max pit depth (mm)", 0.0, 50.0, 3.0)
            age = c[1].number_input("Pipe age (y)", 0.1, 150.0, 30.0)
            cl = c[2].number_input("Years of effective coating", 0.0, 100.0, 10.0)
            cr = K.rate_from_age(dd, age, cl)
    except ValueError as e:
        st.error(str(e))
        st.stop()
    k = st.columns(3)
    k[0].metric("Corrosion rate", f"{cr:.4f} mm/y")
    k[1].metric("Corrosion rate (mpy)", f"{K.mpy_from_mm_y(cr):.2f} mpy")
    k[2].metric("NACE SP0775 category", K.severity_class(cr))
    st.session_state["corrosion_rate"] = cr
    st.success("This rate is now pre-filled in module 4 (Remaining-life screening).")
    yrs = np.linspace(0, 30, 61)
    fig = go.Figure()
    fig.add_scatter(x=yrs, y=t - cr * yrs, name="Remaining wall", line=dict(color=BLUE, width=2))
    fig.add_hline(y=0.2 * t, line=dict(color=CRITICAL, dash="dash", width=1),
                  annotation_text="20 % of nominal wall (d/t = 0.8)")
    st.plotly_chart(fig_layout(fig, "Uniform wall loss at this rate", "Years from now", "Wall (mm)"),
                    width="stretch")
    pdf_button(lambda: R.report_corrosion(PIPE, method, {"Metal": metal, "EW / density": f"{EW} g/eq / {rho} g/cm³"},
                                          cr), "pipeguard_corrosion_rate.pdf", "cr")
    save_button("corrosion_rate", dict(method=method, metal=metal), dict(rate_mm_y=cr), "cr")

# ---------------------------------------------------------------------------
elif page == "4 · Remaining-life screening":
    st.title("4 · Remaining-life screening")
    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown("**Defect (from ILI / field measurement)**")
        d0 = st.number_input("Max depth d (mm)", 0.0, float(t) * 0.99, min(3.0, t * 0.5))
        L0 = st.number_input("Axial length L (mm)", 1.0, 10000.0, 150.0)
    with c2:
        st.markdown("**Operation**")
        unit = st.radio("Pressure unit", ["MPa", "bar"], horizontal=True)
        k_u = 10.0 if unit == "bar" else 1.0
        maop = st.number_input(f"MAOP ({unit})", 0.1 * k_u, 40.0 * k_u, 7.0 * k_u) / k_u
        sf = st.number_input("Safety factor SF (P_safe = Pf/SF)", 1.0, 3.0, 1.39,
                             help="1.39 ≈ 1/0.72 design factor (ASME B31G-2012)")
        flow_rule = st.selectbox("Flow stress (modified B31G)", ["SMYS+69", "1.1SMYS", "(SMYS+SMTS)/2"])
    with c3:
        st.markdown("**Growth**")
        cr = st.number_input("Depth growth rate (mm/y)", 0.0, 5.0,
                             float(st.session_state.get("corrosion_rate", 0.20)), format="%.4f")
        crl = st.number_input("Length growth rate (mm/y)", 0.0, 100.0, 0.0)
    design_p = I.design_pressure(D, t, smys)
    st.caption(f"Design pressure (F = 0.72): {design_p * k_u:.2f} {unit} · intact Barlow burst at SMTS: "
               f"{I.barlow_pressure(D, t, smts) * k_u:.2f} {unit}")
    rows, lives = [], {}
    try:
        for m in I.METHODS:
            r = I.assess_defect(m, D, t, d0, L0, smys, smts, maop, sf, flow_rule)
            rl = I.remaining_life(m, D, t, d0, L0, smys, smts, maop, cr, crl, sf, flow_rule)
            lives[m] = rl
            rows.append({"Method": m, f"Pf ({unit})": r.Pf * k_u, f"P_safe ({unit})": r.P_safe * k_u,
                         "ERF": r.ERF, "Acceptable now": "✅ yes" if r.acceptable else "❌ no",
                         "Remaining life (y)": rl.years, "Re-inspect within (y)": rl.reinspection_y,
                         "Limited by": rl.limited_by, "Notes": " ".join(r.messages)})
    except ValueError as e:
        st.error(str(e))
        st.stop()
    tbl = pd.DataFrame(rows)
    gov = min(lives.values(), key=lambda x: x.years)
    k = st.columns(4)
    k[0].metric("d/t", f"{d0 / t:.2f}")
    k[1].metric("z = L²/(Dt)", f"{I.z_param(D, t, L0):.2f}")
    k[2].metric("Shortest remaining life", f"{fmt(gov.years, 1)} y", help=gov.method)
    k[3].metric("Re-inspection interval", f"{fmt(gov.reinspection_y, 1)} y", help="Half-life rule")
    st.dataframe(tbl.style.format({c: "{:.2f}" for c in tbl.columns if tbl[c].dtype.kind == "f"}),
                 hide_index=True, width="stretch")

    left, right = st.columns(2)
    colors = {"B31G original": ORANGE, "B31G modified": BLUE, "DNV-RP-F101": AQUA}
    with left:
        fig = go.Figure()
        for m, rl in lives.items():
            fig.add_scatter(x=rl.t_series, y=np.array(rl.P_safe_series) * k_u, name=m,
                            line=dict(color=colors[m], width=2))
        fig.add_hline(y=maop * k_u, line=dict(color=CRITICAL, dash="dash", width=1), annotation_text="MAOP")
        st.plotly_chart(fig_layout(fig, "Safe pressure falls as the defect grows", "Years from now",
                                   f"P_safe ({unit})"), width="stretch")
    with right:
        fig = go.Figure()
        Lmax = max(L0 * 2.5, 6 * math.sqrt(D * t))
        for m in I.METHODS:
            Ls, dts = I.acceptance_curve(m, D, t, smys, smts, maop, sf, flow_rule, Lmax)
            fig.add_scatter(x=Ls, y=dts, name=m, line=dict(color=colors[m], width=2))
        fig.add_scatter(x=[L0], y=[d0 / t], mode="markers", name="This defect (now)",
                        marker=dict(color="#191919", size=11, symbol="x"))
        rlm = lives["B31G modified"]
        fig.add_scatter(x=rlm.length_series, y=np.array(rlm.depth_series) / t, mode="lines",
                        name="Growth path", line=dict(color=GREY, dash="dot", width=1.5))
        fig.add_hline(y=0.8, line=dict(color=CRITICAL, dash="dash", width=1), annotation_text="d/t = 0.8")
        fig.update_yaxes(range=[0, 1])
        st.plotly_chart(fig_layout(fig, "Acceptance curves at MAOP: defects below a curve are acceptable",
                                   "Defect length L (mm)", "Depth ratio d/t"), width="stretch")
    st.caption("The step in the B31G-original curve is real: the method switches from a parabolic to a "
               "rectangular defect profile at z = L²/(Dt) = 20. ")
    st.caption("Methods apply to single, isolated, axially oriented metal-loss defects under internal "
               "pressure only. Interacting defects, cracks, dents and axial loads need Level 2/3 assessment.")
    curves = {m: I.acceptance_curve(m, D, t, smys, smts, maop, sf, flow_rule, Lmax) for m in I.METHODS}
    pdf_rows = [{"Method": x["Method"], "Pf": x[f"Pf ({unit})"] / k_u, "P_safe": x[f"P_safe ({unit})"] / k_u,
                 "ERF": x["ERF"], "Acceptable": x["Acceptable now"].split()[-1], "Life": x["Remaining life (y)"],
                 "Reinspect": x["Re-inspect within (y)"], "Limit": x["Limited by"]} for x in rows]
    pdf_button(lambda: R.report_remaining_life(PIPE, {
        "d (mm)": d0, "L (mm)": L0, "MAOP (MPa)": maop, "Safety factor": sf, "Flow stress": flow_rule,
        "Depth growth (mm/y)": cr, "Length growth (mm/y)": crl}, pdf_rows, lives, curves, maop),
        "pipeguard_remaining_life.pdf", "rl")
    save_button("remaining_life",
                dict(D=D, t=t, grade=grade, d=d0, L=L0, maop_MPa=maop, sf=sf, flow_rule=flow_rule,
                     cr=cr, crl=crl), {"table": rows}, "rl")

# ---------------------------------------------------------------------------
elif page == "5 · Probabilistic remaining life":
    st.title("5 · Probabilistic remaining life (Monte Carlo)")
    st.markdown("Uncertain inputs are sampled thousands of times. Each sample is one possible *true* state of "
                "the defect; its burst time (Pf = operating pressure) and leak time (d = 0.8t) are solved "
                "exactly. **PoF(T)** is the fraction of samples that have failed by year T.")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown("**Defect & ILI accuracy**")
        d0 = st.number_input("Reported depth d (mm)", 0.0, float(t) * 0.99, min(3.0, t * 0.5), key="mc_d")
        tol_d = st.number_input("Depth tolerance (± % of t)", 0.0, 50.0, 10.0, key="mc_td")
        L0 = st.number_input("Reported length L (mm)", 1.0, 10000.0, 400.0, key="mc_L")
        tol_L = st.number_input("Length tolerance (± mm)", 0.0, 500.0, 20.0, key="mc_tL")
        conf = st.selectbox("Tolerance confidence", [0.80, 0.90, 0.95], key="mc_conf")
    with c2:
        st.markdown("**Growth & loading**")
        rmean = st.number_input("Mean depth growth (mm/y)", 0.0, 5.0,
                                float(st.session_state.get("corrosion_rate", 0.20)), format="%.4f", key="mc_r")
        rcov = st.number_input("Growth-rate COV", 0.0, 2.0, 0.50, key="mc_rc")
        lrate = st.number_input("Length growth (mm/y)", 0.0, 100.0, 0.0, key="mc_lr")
        pmean = st.number_input("Operating pressure (MPa)", 0.1, 40.0, 7.0, key="mc_p")
        pcov = st.number_input("Pressure COV", 0.0, 0.5, 0.03, key="mc_pc")
    with c3:
        st.markdown("**Material & model**")
        sy_b = st.number_input("Yield: mean / SMYS", 0.8, 1.5, 1.10, key="mc_syb")
        sy_c = st.number_input("Yield COV", 0.0, 0.3, 0.035, format="%.3f", key="mc_syc")
        su_b = st.number_input("Tensile: mean / SMTS", 0.8, 1.5, 1.09, key="mc_sub")
        su_c = st.number_input("Tensile COV", 0.0, 0.3, 0.03, key="mc_suc")
        tcov = st.number_input("Wall thickness COV", 0.0, 0.2, 0.01, key="mc_tc")
        mcov = st.number_input("Model-error COV", 0.0, 0.5, 0.0, key="mc_mc",
                               help="Uncertainty of the burst equation itself (mean 1.0). 0 = ignore.")
    with c4:
        st.markdown("**Simulation**")
        method = st.selectbox("Burst model", MC.METHODS, index=1, key="mc_m")
        n = st.select_slider("Samples N", [2000, 5000, 10000, 20000, 50000, 100000], 20000, key="mc_n")
        horizon = st.number_input("Horizon (years)", 1.0, 200.0, 50.0, key="mc_h")
        target = st.select_slider("Target PoF", [1e-2, 5e-3, 1e-3, 5e-4, 1e-4], 1e-3,
                                  format_func=lambda v: f"{v:.0e}", key="mc_tgt")
        seed = st.number_input("Random seed", 0, 10**6, 12345, key="mc_seed")
    try:
        inp = MC.MCInputs(method=method, D=D, t=t, t_cov=tcov, d0=d0,
                          d0_sd=MC.sd_from_tolerance(tol_d / 100 * t, conf), L0=L0,
                          L0_sd=MC.sd_from_tolerance(tol_L, conf), smys=smys, smts=smts,
                          sy_bias=sy_b, sy_cov=sy_c, su_bias=su_b, su_cov=su_c, rate_mean=rmean,
                          rate_cov=rcov, length_rate=lrate, p_mean=pmean, p_cov=pcov, model_cov=mcov,
                          horizon_y=horizon, n=int(n), seed=int(seed))
        res = MC.run_monte_carlo(inp)
        det = I.remaining_life(method, D, t, d0, L0, smys, smts, pmean, rmean, lrate, 1.39,
                               horizon_y=horizon)
    except ValueError as e:
        st.error(str(e))
        st.stop()
    summ = res.summary(target)
    k = st.columns(5)
    k[0].metric(f"Years to PoF {target:.0e}", f"{fmt(summ['years_to_target'], 1)} y")
    k[1].metric("Deterministic life (SF 1.39)", f"{fmt(det.years, 1)} y",
                help="Module 4 at mean inputs, for comparison")
    k[2].metric("Median failure year", f"{fmt(summ['median_failure_year'], 1)} y")
    k[3].metric(f"PoF at {horizon:.0f} y", f"{summ['pof_at_horizon']:.2%}")
    bs = summ["burst_share_of_failures"]
    k[4].metric("Failures that burst", "–" if bs != bs else f"{bs:.0%}",
                help="Rest are leaks (d reaches 0.8t before burst). Leak-before-break is the safer mode.")

    left, right = st.columns(2)
    with left:
        fig = go.Figure()
        se = res.std_error()
        lo = np.clip(res.pof_total - 2 * se, 1e-12, 1)
        hi = np.clip(res.pof_total + 2 * se, 1e-12, 1)
        fig.add_scatter(x=np.r_[res.years, res.years[::-1]], y=np.r_[hi, lo[::-1]], fill="toself",
                        fillcolor="rgba(37,125,224,0.15)", line=dict(width=0), name="±2 SE (total)",
                        hoverinfo="skip")
        fig.add_scatter(x=res.years, y=res.pof_total, name="Total (first of either)", line=dict(color=BLUE, width=2.5))
        fig.add_scatter(x=res.years, y=res.pof_burst, name="Burst limit state", line=dict(color=ORANGE, width=2))
        fig.add_scatter(x=res.years, y=res.pof_leak, name="Leak limit state (d = 0.8t)", line=dict(color=AQUA, width=2, dash="dash"))
        fig.add_hline(y=target, line=dict(color=CRITICAL, dash="dash", width=1),
                      annotation_text=f"Target {target:.0e}")
        if math.isfinite(det.years):
            fig.add_vline(x=det.years, line=dict(color=GREY, dash="dot"),
                          annotation_text="Deterministic", annotation_position="bottom right")
        fig.update_yaxes(type="log", range=[math.log10(max(0.5 / n, 1e-6)), 0], exponentformat="power")
        st.plotly_chart(fig_layout(fig, "Probability of failure grows with time", "Years from now",
                                   "Cumulative PoF"), width="stretch")
    with right:
        sens = res.sensitivity
        fig = go.Figure()
        fig.add_bar(y=sens.index[::-1], x=sens.values[::-1], orientation="h", marker_color=BLUE,
                    hovertemplate="%{y}: ρ = %{x:.2f}<extra></extra>", name="Spearman ρ")
        fig.add_vline(x=0, line=dict(color=GREY, width=1))
        fig.update_xaxes(range=[-1, 1])
        lay = fig_layout(fig, "What drives the failure time (rank correlation)",
                         "ρ with failure time (negative = larger value → earlier failure)", "")
        lay.update_layout(hovermode="closest", showlegend=False)
        st.plotly_chart(lay, width="stretch")

    left, right = st.columns(2)
    with left:
        beta = res.beta()
        m = np.isfinite(beta)
        fig = go.Figure()
        fig.add_scatter(x=res.years[m], y=beta[m], name="β (total)", line=dict(color=BLUE, width=2))
        fig.add_hline(y=-NormalDist().inv_cdf(target), line=dict(color=CRITICAL, dash="dash", width=1),
                      annotation_text=f"β target {-NormalDist().inv_cdf(target):.2f}")
        lay = fig_layout(fig, "Reliability index β = −Φ⁻¹(PoF)", "Years from now", "β")
        lay.update_layout(showlegend=False)
        st.plotly_chart(lay, width="stretch")
    with right:
        tf = np.minimum(res.t_burst, res.t_leak)
        tf = tf[np.isfinite(tf)]
        fig = go.Figure()
        fig.add_histogram(x=tf, nbinsx=40, marker_color=BLUE, name="Failures",
                          marker_line=dict(color="white", width=1))
        lay = fig_layout(fig, f"When samples fail ({tf.size:,} of {n:,} within {horizon:.0f} y)",
                         "Failure year", "Samples")
        lay.update_layout(hovermode="closest", showlegend=False, bargap=0.02)
        st.plotly_chart(lay, width="stretch")
    with st.expander("Sampled input statistics and notes"):
        st.dataframe(MC.sample_inputs(inp).describe().T[["mean", "std", "min", "max"]], width="stretch")
        for note in res.notes:
            st.caption("ℹ️ " + note)
    curves = pd.DataFrame({"year": res.years, "pof_total": res.pof_total, "pof_burst": res.pof_burst,
                           "pof_leak": res.pof_leak, "beta": res.beta()})
    st.download_button("⬇️ Download PoF curves (CSV)", curves.to_csv(index=False), "pipeguard_pof.csv",
                       "text/csv")
    pdf_button(lambda: R.report_probabilistic(PIPE, inp, res, det.years, target),
               "pipeguard_probabilistic.pdf", "mc")
    save_button("probabilistic", inp.as_dict(), summ, "mc")

# ---------------------------------------------------------------------------
elif page == "Validation":
    st.title("Validation against published worked examples")
    st.markdown("**ASME B31G-1991, Part 4 examples** (US customary units, as printed).")
    ex = [(1, 30.0, 0.438, 52000, 0.72, 0.100, 7.5, 1093), (2, 20.0, 0.250, 35000, 0.50, 0.180, 10.0, 284),
          (3, 24.0, 0.432, 52000, 0.72, 0.130, 30.0, 1037), (4, 24.0, 0.432, 52000, 0.72, 0.300, 30.0, 453),
          (5, 24.0, 0.281, 52000, 0.72, 0.080, 15.0, 690), (6, 36.0, 0.500, 52000, 0.72, 0.410, 100.0, 206),
          (7, 12.625, 0.500, 35000, 0.40, 0.035, 3.0, 1109)]
    rows = []
    for n, Dd, tt, S, F, d, L, pub in ex:
        r = I.b31g_1991(Dd, tt, d, L, S, F)
        rows.append({"Ex.": n, "D (in)": Dd, "t (in)": tt, "SMYS (psi)": S, "F": F, "d (in)": d,
                     "L (in)": L, "A": round(r["A"], 3), "P' published (psi)": pub,
                     "P' PIPEGUARD (psi)": round(r["P_safe"]),
                     "Δ %": round(100 * (r["P_safe"] - pub) / pub, 2),
                     "Flag": "replace (d/t > 0.8)" if r["replace"] else ("no restriction (d/t ≤ 0.1)" if r["no_restriction"] else "")})
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
    st.markdown("Other checks run by the automated test-suite (`pytest`): hand calculations for modified "
                "B31G, DNV-RP-F101, DNV-RP-B401 anode mass and Dwight resistance, ASTM G102 (1 µA/cm² on "
                "iron ≈ 11.6 µm/y), Stern-Geary, ISO 15589-1 criteria table and boundary/invalid inputs. "
                "See `validation/VALIDATION.md`.")

# ---------------------------------------------------------------------------
elif page == "Run history":
    st.title("Run history")
    runs = H.list_runs()
    if not runs:
        st.info("No saved runs yet. Use **Save to history** in any module.")
    else:
        df = pd.DataFrame([{k: r[k] for k in ("id", "created_utc", "module", "label")} for r in runs])
        st.dataframe(df, hide_index=True, width="stretch")
        rid = st.selectbox("Inspect run", df.id)
        run = next(r for r in runs if r["id"] == rid)
        c1, c2 = st.columns(2)
        c1.json(run["inputs"])
        c2.json(run["outputs"])
        if st.button("🗑️ Delete this run"):
            H.delete_run(int(rid))
            st.rerun()
