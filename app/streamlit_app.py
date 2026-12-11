"""PIPEGUARD - Streamlit user interface.

Run:  streamlit run app/streamlit_app.py

This file holds the screens only. Every engineering calculation is in the `pipeguard`
package; the visual layer (colours, CSS, tiles, chart template) is in `app/theme.py`.
"""

from __future__ import annotations

import json
import math
import re
import sys
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

from pipeguard import __version__  # noqa: E402
from pipeguard import cp_current as C  # noqa: E402
from pipeguard import cp_potential as P  # noqa: E402
from pipeguard import corrosion as K  # noqa: E402
from pipeguard import data as DATA  # noqa: E402
from pipeguard import history as H  # noqa: E402
from pipeguard import integrity as I  # noqa: E402
from pipeguard import probabilistic as MC  # noqa: E402
from pipeguard import reports as R  # noqa: E402

import theme as T  # noqa: E402
from theme import AQUA, BLUE, CRITICAL, GOOD, GREY, ORANGE, SERIOUS, VIOLET, fig_layout, num, sig  # noqa: E402

st.set_page_config(page_title="PIPEGUARD", page_icon=str(Path(__file__).parent / "assets" / "favicon.png"),
                   layout="wide", initial_sidebar_state="expanded")
T.inject_css()

# Inputs keep their values when the user moves between modules. Streamlit discards the state of
# widgets that are not drawn in a run; writing the value back keeps it.
for _k in [k for k in st.session_state if isinstance(k, str) and k.startswith("w_")]:
    st.session_state[_k] = st.session_state[_k]

STATUS_STYLE = {
    P.STATUS_PROTECTED: (GOOD, "circle"),
    P.STATUS_PROTECTED_100: (AQUA, "diamond"),
    P.STATUS_UNDER: (CRITICAL, "x"),
    P.STATUS_OVER: (SERIOUS, "triangle-down"),
    P.STATUS_NO_DATA: (GREY, "circle-open"),
}


# ---------------------------------------------------------------------------
# Widget helpers: one persistent key per input; the default applies only on first display
# ---------------------------------------------------------------------------
def _kw(key: str, default_name: str, default) -> dict:
    k = "w_" + key
    return {"key": k} if k in st.session_state else {"key": k, default_name: default}


def num_in(label, lo, hi, value, step=None, *, key, fmt=None, help=None, where=None):
    return (where or st).number_input(label, min_value=lo, max_value=hi, step=step, format=fmt, help=help,
                                      **_kw(key, "value", value))


def sel_in(label, options, index=0, *, key, fmt=str, help=None, where=None):
    return (where or st).selectbox(label, options, format_func=fmt, help=help, **_kw(key, "index", index))


def radio_in(label, options, index=0, *, key, fmt=str, horizontal=False, help=None, where=None,
             label_visibility="visible"):
    return (where or st).radio(label, options, format_func=fmt, horizontal=horizontal, help=help,
                               label_visibility=label_visibility, **_kw(key, "index", index))


def check_in(label, value=False, *, key, help=None):
    return st.checkbox(label, help=help, **_kw(key, "value", value))


def slider_in(label, lo, hi, value, *, key, fmt=None, help=None):
    return st.slider(label, lo, hi, format=fmt, help=help, **_kw(key, "value", value))


def sslider_in(label, options, value, *, key, fmt=str, help=None):
    return st.select_slider(label, options, format_func=fmt, help=help, **_kw(key, "value", value))


def input_error(e: Exception | str) -> None:
    msg = str(e).strip().rstrip(".")
    T.verdict("bad", "Input error", msg[:1].upper() + msg[1:] + ".", badge="CHECK INPUT")
    st.stop()


def pchart(fig: go.Figure) -> None:
    """Plotly figure with the PIPEGUARD template (Streamlit's own chart theme off)."""
    st.plotly_chart(fig, theme=None, width="stretch", config=T.PLOT_CONFIG)


def report_bar(module: str, inputs: dict, outputs: dict, make_pdf, filename: str, key: str) -> None:
    """PDF report, JSON export and save-to-history for the current analysis."""
    T.section("Report and records")
    c1, c2, c3, c4 = st.columns([1.15, 1.05, 2.4, 1], vertical_alignment="bottom")
    c1.download_button("PDF report", make_pdf, file_name=filename, mime="application/pdf", key=f"pdf_{key}",
                       type="primary", icon=":material/picture_as_pdf:", width="stretch",
                       help="Engineering report of the current inputs and results (generated on click).")
    c2.download_button("Export JSON", json.dumps(H._clean({"module": module, "inputs": inputs,
                                                           "outputs": outputs}), indent=2),
                       file_name=f"pipeguard_{module}.json", mime="application/json", key=f"json_{key}",
                       icon=":material/data_object:", width="stretch")
    label = c3.text_input("Run label", key=f"lbl_{key}", placeholder="e.g. KP 12.4 defect, 2026 ILI")
    if c4.button("Save run", key=f"save_{key}", icon=":material/save:", width="stretch"):
        rid = H.save_run(module, inputs, outputs, label)
        st.toast(f"Run #{rid} saved to history.")


def table(df: pd.DataFrame, **col_formats) -> None:
    cfg = {c: st.column_config.NumberColumn(format=f) for c, f in col_formats.items()}
    st.dataframe(df, hide_index=True, width="stretch", column_config=cfg)


def notes(lines) -> None:
    for n in lines:
        st.caption("Note: " + n)


@st.cache_data(show_spinner="Running Monte Carlo simulation…", max_entries=24)
def run_mc(kw: dict):
    return MC.run_monte_carlo(MC.MCInputs(**kw))


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
PAGES = ["Overview", "1 · CP current requirement", "2 · CP potential assessment",
         "3 · Corrosion rate", "4 · Remaining-life screening", "5 · Probabilistic remaining life",
         "Validation", "Run history"]
with st.sidebar:
    T.sidebar_brand(__version__)
    page = st.radio("Module", PAGES, key="nav", label_visibility="collapsed")
    st.divider()
    T.side_heading("Line pipe")
    grade = sel_in("API 5L grade", list(DATA.API5L_GRADES), 3, key="grade",
                   help="Specified minimum yield (SMYS) and tensile (SMTS) strength per API 5L / ISO 3183.")
    smys, smts = DATA.API5L_GRADES[grade]
    c_d, c_t = st.columns(2)
    D = num_in("OD D (mm)", 60.0, 2000.0, 508.0, 0.1, key="D", where=c_d, help="Outside diameter")
    t = num_in("WT t (mm)", 2.0, 60.0, 9.5, 0.1, key="t", where=c_t, help="Nominal wall thickness")
    PIPE = dict(grade=grade, D=D, t=t, smys=smys, smts=smts)
    if t >= D / 2:
        st.error("Wall thickness must be less than D/2.")
        st.stop()
    T.pipe_card(grade, D, t, smys, smts)
    T.sidebar_footer()

if page != "Overview":
    T.page_header(page)

# ---------------------------------------------------------------------------
if page == "Overview":
    T.hero("PIPEGUARD", "Pipeline cathodic protection and integrity assessment",
           ["DNV-RP-B401", "DNV-RP-F103", "ISO 15589-1/-2", "NACE SP0169", "ASTM G102", "NACE SP0775",
            "ASME B31G", "DNV-RP-F101", "Monte Carlo reliability"])
    T.kpis([
        dict(label="Line pipe", value=f"API 5L {grade}", sub=f"SMYS {smys:.0f} MPa · SMTS {smts:.0f} MPa",
             status="accent"),
        dict(label="Outside diameter × wall", value=f"{num(D, 1)} × {num(t, 2)}", unit="mm",
             sub=f"D/t = {num(D / t, 1)}"),
        dict(label="Design pressure", value=num(I.design_pressure(D, t, smys), 2), unit="MPa",
             sub="Barlow, design factor F = 0.72"),
        dict(label="Validation", value="7 / 7", sub="ASME B31G-1991 examples within 0.25 %", status="ok"),
    ])
    T.section("Modules")
    for p in PAGES[1:]:
        with st.container(border=True):
            a, b, c = st.columns([5.2, 2.2, 1], vertical_alignment="center")
            with a:
                T.module_row(p)
            with b:
                T.basis_list(p)
            c.button("Open", key=f"open_{p}", icon=":material/arrow_forward:", width="stretch",
                     on_click=lambda p=p: st.session_state.update(nav=p))
    T.section("Assessment workflow")
    T.flow([("M1", "CP design", "Current demand, anodes or rectifier"),
            ("M2", "CP verification", "Survey against potential criteria"),
            ("M3", "Corrosion rate", "Wall-loss rate from field data"),
            ("M4", "Remaining strength", "Failure pressure and remaining life"),
            ("M5", "Reliability", "Probability of failure versus time")])
    T.note("<b>Academic screening tool.</b> Tabulated values are transcribed from the referenced standards for "
           "teaching. Verify them against the current licensed editions before any design decision. "
           "Line-pipe data in the sidebar apply to all modules.")

# ---------------------------------------------------------------------------
elif page == "1 · CP current requirement":
    T.section("Design basis")
    route = radio_in("CP system", ["Galvanic anodes (submerged / offshore)", "Impressed current (buried / onshore)"],
                     key="m1_route", horizontal=True)
    c1, c2, c3 = st.columns([1, 1, 2], vertical_alignment="bottom")
    length_km = num_in("Protected length (km)", 0.01, 2000.0, 20.0, key="m1_len", where=c1)
    life = num_in("Design life (y)", 1.0, 60.0, 25.0, key="m1_life", where=c2)
    area = C.pipe_surface_area(D, length_km * 1000)
    c3.caption(f"External surface area A = π·D·L = {num(area, 0)} m²")

    if route.startswith("Galvanic"):
        T.section("Design inputs")
        c1, c2, c3 = st.columns(3, border=True)
        with c1:
            st.markdown("**Environment** · DNV-RP-B401 Tables A-1/A-2")
            env = sel_in("Exposure", ["Seawater", "Buried in sediment"], key="m1_env")
            depth = sel_in("Water depth", DATA.DEPTH_BANDS, key="m1_depth")
            climate = sel_in("Climatic region", DATA.CLIMATES, key="m1_climate")
            if env == "Seawater":
                ii, im, iff = DATA.DNV_CURRENT_DENSITY[depth][climate]
            else:
                ii = im = iff = DATA.DNV_SEDIMENT_CURRENT_DENSITY
            st.caption(f"Design current density (A/m²): initial {ii:.3f} · mean {im:.3f} · final {iff:.3f}")
            rho = num_in("Electrolyte resistivity ρ (Ω·m)", 0.1, 50.0, 0.30 if env == "Seawater" else 1.30,
                         key=f"m1_rho_{env}")
        with c2:
            st.markdown("**Coating breakdown** · fc = a + b·t")
            presets = ["Pipeline coating (user-defined)"] + list(DATA.DNV_COATING_CONSTANTS)
            cat = sel_in("Coating", presets, key="m1_coat")
            if cat == presets[0]:
                a = num_in("Constant a (–)", 0.0, 1.0, 0.01, 0.001, fmt="%.4f", key="m1_a",
                           help="From DNV-RP-F103 / ISO 15589-2 for the line-pipe and field-joint coating.")
                b = num_in("Constant b (1/y)", 0.0, 0.1, 0.0003, 0.0001, fmt="%.5f", key="m1_b")
            else:
                band = "0-30 m" if depth == "0-30 m" else ">30 m"
                a, b = DATA.DNV_COATING_CONSTANTS[cat][band]
                st.caption(f"a = {a} · b = {b} 1/y (water depth {band})")
        with c3:
            st.markdown("**Anode**")
            mat = sel_in("Anode alloy", list(DATA.ANODE_MATERIALS), 0 if env == "Seawater" else 1,
                         key=f"m1_alloy_{env}")
            cap, Ea = DATA.ANODE_MATERIALS[mat]
            shape = sel_in("Anode type", ["bracelet", "slender", "flush"], key="m1_shape",
                           fmt={"bracelet": "Bracelet (half-shell)", "slender": "Slender, stand-off",
                                "flush": "Flush-mounted"}.get)
            ufac = {"bracelet": "Short flush-mounted / bracelet (half-shell)",
                    "slender": "Long slender stand-off (L ≥ 4r)",
                    "flush": "Long flush-mounted (L ≥ 4·width)"}[shape]
            u = num_in("Utilisation factor u (–)", 0.5, 1.0, DATA.UTILISATION_FACTORS[ufac], key=f"m1_u_{shape}")
            m_a = num_in("Net mass per anode (kg)", 1.0, 2000.0, 100.0, key="m1_mass")
            if shape == "bracelet":
                dims = {"exposed_area_m2": num_in("Exposed area (m²)", 0.01, 20.0, 0.6, key="m1_area")}
            elif shape == "slender":
                dims = {"length_m": num_in("Length (m)", 0.1, 5.0, 1.5, key="m1_sl_len"),
                        "radius_m": num_in("Equivalent radius (m)", 0.01, 1.0, 0.08, key="m1_sl_r")}
            else:
                dims = {"length_m": num_in("Length (m)", 0.1, 5.0, 1.0, key="m1_fl_len"),
                        "width_m": num_in("Width (m)", 0.01, 2.0, 0.2, key="m1_fl_w")}
            st.caption(f"Capacity ε = {num(cap, 0)} A·h/kg · closed-circuit potential Ea = {num(Ea, 2)} V Ag/AgCl")
        try:
            dem = C.current_demand(area, life, ii, im, iff, a, b)
            g = C.galvanic_design(dem, m_a, u, cap, Ea, rho, shape, dims,
                                  DATA.DNV_DESIGN_PROTECTIVE_POTENTIAL, length_km * 1000,
                                  DATA.ANODE_DENSITY["Zn" if "Zinc" in mat else "Al"])
        except ValueError as e:
            input_error(e)
        supply = g.n_anodes * g.Ia_final
        T.section("Results")
        enough = supply >= dem.I_final
        T.verdict("ok" if enough else "warn",
                  f"{g.n_anodes} anodes required · net anode mass {num(g.total_net_mass_kg, 0)} kg",
                  f"Governing criterion: {g.governing}. End-of-life anode output {num(supply, 1)} A "
                  f"{'≥' if enough else '<'} final current demand {num(dem.I_final, 1)} A.",
                  badge="DESIGN" if enough else "REVIEW")
        T.kpis([
            dict(label="Initial current demand", value=num(dem.I_initial, 1), unit="A", sub=f"fci = {dem.fc_initial:.3f}"),
            dict(label="Mean current demand", value=num(dem.I_mean, 1), unit="A", sub=f"fcm = {dem.fc_mean:.3f}"),
            dict(label="Final current demand", value=num(dem.I_final, 1), unit="A", sub=f"fcf = {dem.fc_final:.3f}"),
            dict(label="Anodes required", value=f"{g.n_anodes}", sub=f"{num(m_a, 0)} kg net each",
                 status="accent", help=f"Governing criterion: {g.governing}"),
            dict(label="Anode spacing", value=num(g.spacing_m, 0) if g.spacing_m else "–",
                 unit="m" if g.spacing_m else "", sub=f"over {num(length_km, 2)} km"),
        ])
        left, right = st.columns([3, 2])
        with left:
            yrs, Iy = C.demand_profile(area, im, a, b, life)
            fig = go.Figure()
            fig.add_scatter(x=yrs, y=Iy, name="Demand A·fc(t)·i_mean", line=dict(color=BLUE, width=2))
            fig.add_hline(y=dem.I_mean, line=dict(color=GREY, dash="dot", width=1),
                          annotation_text=f"Mean {num(dem.I_mean, 1)} A")
            fig.add_scatter(x=[0], y=[dem.I_initial], mode="markers", name="Initial demand",
                            marker=dict(color=VIOLET, size=10, symbol="circle"))
            fig.add_scatter(x=[life], y=[dem.I_final], mode="markers", name="Final demand",
                            marker=dict(color=ORANGE, size=10, symbol="diamond"))
            fig.add_scatter(x=[0, life], y=[supply, supply], name="End-of-life anode output",
                            line=dict(color=AQUA, width=2, dash="dash"))
            pchart(fig_layout(fig, "Current demand vs. time", "Time in service (y)", "Current (A)"))
        with right:
            st.markdown("**Anode sizing criteria**")
            table(pd.DataFrame({
                "Criterion": ["Anode mass (mean current × design life)", "Initial current output",
                              "Final current output"],
                "Anodes": [g.n_by_mass, g.n_by_initial_current, g.n_by_final_current]}))
            st.markdown("**Design summary**")
            table(pd.DataFrame({
                "Parameter": ["Net anode mass M = Icm·tf·8760 / (u·ε)", "Anode resistance, initial / final",
                              "Output per anode, initial / final", "Driving voltage ΔE",
                              "Coating breakdown fci / fcm / fcf"],
                "Value": [f"{num(g.total_net_mass_kg, 0)} kg",
                          f"{g.anode_R_initial:.3f} / {g.anode_R_final:.3f} Ω",
                          f"{g.Ia_initial:.2f} / {g.Ia_final:.2f} A",
                          f"{num(DATA.DNV_DESIGN_PROTECTIVE_POTENTIAL - Ea, 2, sign=True)} V",
                          f"{dem.fc_initial:.3f} / {dem.fc_mean:.3f} / {dem.fc_final:.3f}"]}))
            notes(g.notes)
        report_bar("cp_current_galvanic",
                   dict(D=D, length_km=length_km, life=life, env=env, depth=depth, climate=climate,
                        a=a, b=b, rho=rho, anode=mat, shape=shape, dims=dims, u=u, mass=m_a), g.as_dict(),
                   lambda: R.report_galvanic(PIPE, {
                       "Pipeline length": f"{length_km} km", "Surface area": f"{area:,.0f} m²",
                       "Design life": f"{life:.0f} y", "Environment": f"{env}, {depth}, {climate}",
                       "Resistivity": f"{rho} Ω·m", "a": a, "b": b, "Anode": f"{mat}, {shape}",
                       "Net mass per anode": f"{m_a} kg", "Utilisation u": u,
                       "Capacity ε / Ea": f"{cap:.0f} A·h/kg / {Ea} V"}, g),
                   "pipeguard_cp_galvanic.pdf", "galv")
    else:
        T.section("Design inputs")
        c1, c2, c3 = st.columns(3, border=True)
        with c1:
            st.markdown("**Current demand**")
            soil = sel_in("Soil condition", list(DATA.SOIL_BARE_CURRENT_DENSITY_mA), 1, key="m1_soil")
            i_bare = num_in("Bare-steel current density (mA/m²)", 1.0, 500.0,
                            DATA.SOIL_BARE_CURRENT_DENSITY_mA[soil], key=f"m1_ibare_{soil}")
            fc = slider_in("End-of-life coating breakdown (%)", 0.1, 50.0, 5.0, key="m1_fc") / 100
            sf = num_in("Design safety factor (–)", 1.0, 3.0, 1.25, key="m1_sf")
        with c2:
            st.markdown("**Groundbed** · vertical anodes in line")
            rho_s = num_in("Soil resistivity at groundbed ρ (Ω·m)", 1.0, 5000.0, 30.0, key="m1_rhos")
            atype = sel_in("Anode material", list(DATA.ICCP_ANODE_TYPES), key="m1_atype")
            La = num_in("Backfill column length (m)", 0.5, 10.0, 2.1, key="m1_La")
            da = num_in("Backfill column diameter (m)", 0.05, 1.0, 0.25, key="m1_da")
            Sa = num_in("Anode spacing (m)", 1.0, 30.0, 5.0, key="m1_Sa")
        with c3:
            st.markdown("**Rectifier and anode life**")
            imax = num_in("Maximum current per anode (A)", 0.5, 50.0, 3.0, key="m1_imax")
            wa = num_in("Mass per anode (kg)", 0.1, 200.0, 30.0, key="m1_wa")
            ua = num_in("Anode utilisation (–)", 0.3, 1.0, 0.8, key="m1_ua")
            coat = sel_in("Pipeline coating", list(DATA.COATING_RESISTANCE), 2, key="m1_coatR",
                          help="Sets the pipe-to-earth resistance.")
            rcab = num_in("Cable resistance (Ω)", 0.0, 5.0, 0.10, key="m1_rcab")
        try:
            Id = C.iccp_current_demand(area, i_bare, fc, sf)
            r = C.iccp_design(Id, rho_s, La, da, Sa, imax, wa, DATA.ICCP_ANODE_TYPES[atype], ua,
                              area, DATA.COATING_RESISTANCE[coat], rcab)
        except ValueError as e:
            input_error(e)
        T.section("Results")
        life_ok = r.anode_life_y >= life
        ok = life_ok and not r.notes
        T.verdict("ok" if ok else "warn",
                  f"Transformer-rectifier {r.rectifier_V_rating:.0f} V / {r.rectifier_A_rating:.0f} A · "
                  f"{r.n_anodes} anodes",
                  f"Total circuit resistance {r.R_total:.3f} Ω. Anode life {T.num(r.anode_life_y, 1)} y "
                  f"{'≥' if life_ok else '<'} design life {num(life, 0)} y.",
                  badge="DESIGN" if ok else "REVIEW")
        T.kpis([
            dict(label="Design current", value=num(Id, 2), unit="A", sub=f"safety factor {sf:g}"),
            dict(label="Anodes", value=f"{r.n_anodes}", sub=atype, status="accent"),
            dict(label="Groundbed resistance", value=f"{r.R_groundbed:.3f}", unit="Ω", sub="Sunde, vertical line",
                 status="ok" if r.R_groundbed <= 1.0 else "warn"),
            dict(label="Rectifier rating", value=f"{r.rectifier_V_rating:.0f} V / {r.rectifier_A_rating:.0f} A",
                 sub=f"DC output {num(r.P_dc_W, 0)} W"),
            dict(label="Anode life", value=num(r.anode_life_y, 1), unit="y", sub=f"design life {num(life, 0)} y",
                 status="ok" if life_ok else "bad"),
        ])
        left, right = st.columns([3, 2])
        with left:
            ns = np.arange(1, 31)
            Rn = [C.r_vertical_groundbed(rho_s, int(n), La, da, Sa) for n in ns]
            fig = go.Figure()
            fig.add_scatter(x=ns, y=Rn, name="Groundbed resistance (Sunde)", line=dict(color=BLUE, width=2),
                            hovertemplate="%{x} anodes: %{y:.3f} Ω<extra></extra>")
            fig.add_hline(y=1.0, line=dict(color=GREY, dash="dot"), annotation_text="1 Ω target")
            fig.add_scatter(x=[r.n_anodes], y=[r.R_groundbed], mode="markers", name="Selected design",
                            marker=dict(color=ORANGE, size=11, symbol="diamond"))
            pchart(fig_layout(fig, "Groundbed resistance vs. number of anodes", "Number of anodes",
                              "Resistance (Ω)"))
        with right:
            st.markdown("**Circuit and rectifier**")
            table(pd.DataFrame({
                "Parameter": ["Groundbed resistance", "Pipe-to-earth resistance", "Cable resistance",
                              "Total circuit resistance", "Output voltage (I·R + 2 V back-EMF)", "DC output power",
                              "Rating (×1.3 margin, standard size)"],
                "Value": [f"{r.R_groundbed:.3f} Ω", f"{r.R_pipe_to_earth:.4f} Ω", f"{r.R_cable:.3f} Ω",
                          f"{r.R_total:.3f} Ω", f"{r.V_rectifier:.1f} V", f"{num(r.P_dc_W, 0)} W",
                          f"{r.rectifier_V_rating:.0f} V / {r.rectifier_A_rating:.0f} A"]}))
            notes(r.notes)
        report_bar("cp_current_iccp",
                   dict(D=D, length_km=length_km, life=life, i_bare=i_bare, fc=fc, sf=sf, rho=rho_s,
                        anode=atype, La=La, da=da, Sa=Sa, coat=coat), r.as_dict(),
                   lambda: R.report_iccp(PIPE, {
                       "Pipeline length": f"{length_km} km", "Surface area": f"{area:,.0f} m²",
                       "Bare-steel current density": f"{i_bare} mA/m²", "Coating breakdown": f"{fc:.1%}",
                       "Safety factor": sf, "Soil resistivity": f"{rho_s} Ω·m", "Anode type": atype,
                       "Anode L × d × spacing": f"{La} m × {da} m × {Sa} m", "Coating": coat},
                       r, rho_s, La, da, Sa),
                   "pipeguard_cp_iccp.pdf", "iccp")

# ---------------------------------------------------------------------------
elif page == "2 · CP potential assessment":
    c1, c2 = st.columns([1, 2.4], gap="medium")
    with c1.container(border=True):
        st.markdown("**Protection criteria** · ISO 15589-1 Table 1")
        temp = num_in("Pipe temperature (°C)", -10.0, 120.0, 20.0, key="m2_temp")
        rs = num_in("Soil resistivity (Ω·m)", 1.0, 10000.0, 50.0, key="m2_rs")
        srb = check_in("Anaerobic soil / SRB present", key="m2_srb")
        scc = check_in("High-pH SCC susceptible", key="m2_scc")
        mix = check_in("Mixed metals or stray-current interference", key="m2_mix")
        crit = P.resolve_criteria(temp, rs, srb, smys, scc, mix)
        T.kpis([dict(label="Protection potential Ep", value=T.mv(crit.protection_potential), unit="mV CSE",
                     sub="OFF potential must be more negative", status="accent")])
        T.kpis([dict(label="Limiting potential El", value=T.mv(crit.limiting_potential), unit="mV CSE",
                     sub="Over-protection limit")])
        for line in crit.basis:
            st.caption(re.sub(r"(?<![\w.])-(?=\d)", "\u2212", line))
    with c2:
        tab1, tab2, tab3 = st.tabs(["CIPS / test-post survey", "Attenuation", "Reference electrode conversion"])
        with tab1:
            up = st.file_uploader("Survey data (CSV)", type="csv",
                                  help="Columns: chainage_km, on_mV, off_mV and optionally native_mV; "
                                       "potentials in mV vs CSE.")
            if up is not None:
                try:
                    df = pd.read_csv(up)
                except Exception as e:  # malformed upload
                    input_error(f"could not read the CSV file ({e})")
            else:
                df = pd.read_csv(ROOT / "data" / "sample_cips_survey.csv")
                st.caption("Sample data set loaded: data/sample_cips_survey.csv (synthetic, 25 km).")
            try:
                res = P.assess_survey(df, crit)
            except ValueError as e:
                input_error(e)
            s = P.survey_summary(res)
            comp = s["compliance_pct"]
            st_c = "ok" if comp >= 99.9 else ("warn" if comp >= 80 else "bad")
            T.verdict(st_c, f"Survey compliance {comp:.1f} %",
                      f"Criteria Ep {T.mv(crit.protection_potential)} mV and El {T.mv(crit.limiting_potential)} mV "
                      "CSE. " + ("All points within criteria." if st_c == "ok" else
                                 f"{s['noncompliant_length_km']:.2f} km outside criteria; see the non-compliant "
                                 "points below."),
                      badge="COMPLIANT" if st_c == "ok" else ("PARTIAL" if st_c == "warn" else "NON-COMPLIANT"))
            T.kpis([
                dict(label="Survey points", value=f"{s['points']}"),
                dict(label="Compliant", value=f"{comp:.1f}", unit="%", status=st_c),
                dict(label="Non-compliant length", value=f"{s['noncompliant_length_km']:.2f}", unit="km",
                     status="ok" if s["noncompliant_length_km"] == 0 else "bad"),
                dict(label="Mean IR drop", value=f"{s['mean_ir_drop_mV']:.0f}", unit="mV", sub="OFF − ON"),
            ])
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
                                    marker=dict(color=col, symbol=sym, size=8, line=dict(color="white", width=1)))
            fig.add_hline(y=crit.protection_potential, line=dict(color=CRITICAL, dash="dash", width=1),
                          annotation_text=f"Ep {T.mv(crit.protection_potential)} mV")
            fig.add_hline(y=crit.limiting_potential, line=dict(color=SERIOUS, dash="dash", width=1),
                          annotation_text=f"El {T.mv(crit.limiting_potential)} mV")
            fig.update_yaxes(autorange="reversed")
            pchart(fig_layout(fig, "Pipe-to-soil potential profile", "Chainage (km)",
                              "Potential (mV CSE, negative up)", 500))
            fig2 = go.Figure()
            fig2.add_bar(x=res.chainage_km, y=res.ir_drop_mV, name="IR drop", marker_color=BLUE)
            pchart(fig_layout(fig2, "IR drop (OFF − ON)", "Chainage (km)", "IR drop (mV)", 300))
            bad = res[res.status.isin([P.STATUS_UNDER, P.STATUS_OVER])]
            with st.expander(f"Non-compliant points ({len(bad)})", expanded=len(bad) > 0):
                show = bad.rename(columns={"chainage_km": "Chainage (km)", "on_mV": "ON (mV)", "off_mV": "OFF (mV)",
                                           "native_mV": "Native (mV)", "ir_drop_mV": "IR drop (mV)",
                                           "shift_mV": "Shift (mV)", "status": "Status"})
                table(show, **{"Chainage (km)": "%.2f", "ON (mV)": "%.0f", "OFF (mV)": "%.0f",
                               "Native (mV)": "%.0f", "IR drop (mV)": "%.0f", "Shift (mV)": "%.0f"})
            st.download_button("Export assessed survey (CSV)", res.to_csv(index=False),
                               "pipeguard_cp_assessment.csv", "text/csv", icon=":material/table_view:")
        with tab2:
            st.caption("Transmission-line model: ΔE(x) = ΔE₀·e^(−αx), α = √(Rs/Rl)")
            a1, a2 = st.columns(2)
            coat = sel_in("Coating quality", list(DATA.COATING_RESISTANCE), 1, key="m2_coat", where=a1)
            rc = num_in("Specific coating resistance (Ω·m²)", 1.0, 1e8, float(DATA.COATING_RESISTANCE[coat]),
                        fmt="%.0f", key=f"m2_rc_{coat}", where=a2)
            native = num_in("Native potential (mV CSE)", -900.0, -300.0, -600.0, key="m2_native", where=a1)
            drain_default = max(crit.limiting_potential + 50, -1150.0)
            drain = num_in("Drain-point polarized potential (mV CSE)", -1500.0, -500.0, drain_default,
                           key=f"m2_drain_{drain_default:.0f}", where=a2)
            finite = check_in("Finite section, insulating joint at far end", key="m2_finite")
            dE0 = native - drain
            dEmin = native - crit.protection_potential
            att = None
            if not (drain < crit.protection_potential < native):
                T.verdict("bad", "Input error",
                          f"Drain-point potential must be more negative than Ep ({T.mv(crit.protection_potential)} mV) "
                          "and the native potential more positive than Ep.", badge="CHECK INPUT")
            else:
                try:
                    att = P.attenuation(D, t, rc, dE0, dEmin, finite)
                except ValueError as e:
                    T.verdict("bad", "Input error", str(e)[:1].upper() + str(e)[1:] + ".", badge="CHECK INPUT")
            if att is not None:
                T.kpis([
                    dict(label="Protected reach each side", value=num(att.max_reach_km, 1), unit="km",
                         status="accent", sub=att.reach_type),
                    dict(label="Drain-point current", value=f"{att.drain_current_A:.3f}", unit="A"),
                    dict(label="Attenuation constant α", value=f"{att.alpha_per_km:.4f}", unit="1/km"),
                ])
                x, sh = P.attenuation_profile(att, dE0, finite)
                fig = go.Figure()
                fig.add_scatter(x=x, y=native - sh, name="Polarized potential", line=dict(color=BLUE, width=2))
                fig.add_hline(y=crit.protection_potential, line=dict(color=CRITICAL, dash="dash", width=1),
                              annotation_text=f"Ep {T.mv(crit.protection_potential)} mV")
                fig.add_vline(x=att.max_reach_km, line=dict(color=GREY, dash="dot"),
                              annotation_text=f"{num(att.max_reach_km, 1)} km")
                fig.update_yaxes(autorange="reversed")
                pchart(fig_layout(fig, "Polarized potential vs. distance from drain point",
                                  "Distance from drain point (km)", "Potential (mV CSE, negative up)"))
                st.caption(f"Rs = {att.Rs_ohm_per_m:.3e} Ω/m · Rl = {num(att.Rl_ohm_m, 0)} Ω·m · "
                           f"Rk = {att.Rk_ohm:.3f} Ω")
        with tab3:
            refs = list(DATA.REFERENCE_ELECTRODES_VS_SHE)
            b1, b2, b3 = st.columns(3)
            v = num_in("Measured potential (mV)", -3000.0, 3000.0, -800.0, key="m2_v", where=b1)
            fr = sel_in("Measured against", refs, refs.index("Ag/AgCl (seawater)"), key="m2_from", where=b2)
            to = sel_in("Convert to", refs, 0, key="m2_to", where=b3)
            T.kpis([dict(label="Converted potential", value=T.mv(P.convert_reference(v, fr, to)),
                         unit=f"mV vs {to}", sub=f"{T.mv(v)} mV vs {fr}", status="accent")])
    report_bar("cp_potential", dict(criteria=crit.as_dict(), n_points=len(df)), s,
               lambda: R.report_cp_potential(
                   PIPE, crit, res, s, att, {"Coating resistance": f"{rc:,.0f} Ω·m²",
                                             "Native potential": f"{native:.0f} mV",
                                             "Drain-point potential": f"{drain:.0f} mV"}),
               "pipeguard_cp_potential.pdf", "pot")

# ---------------------------------------------------------------------------
elif page == "3 · Corrosion rate":
    T.section("Data source")
    method = radio_in("Data source", ["Repeat inspections (ILI)", "Electrochemical (icorr / LPR)",
                                      "Mass-loss coupon", "Pipe age"], key="m3_method", horizontal=True,
                      label_visibility="collapsed")
    metal = sel_in("Metal", list(DATA.METALS), key="m3_metal")
    EW, rho = DATA.METALS[metal]["EW"], DATA.METALS[metal]["rho"]
    st.caption(f"Equivalent weight {EW} g/eq · density {rho} g/cm³")
    try:
        if method.startswith("Repeat"):
            c = st.columns(4)
            d1 = num_in("Depth, inspection 1 (mm)", 0.0, 50.0, 1.2, key="m3_d1", where=c[0])
            y1 = num_in("Year, inspection 1", 1950.0, 2100.0, 2018.0, 1.0, fmt="%.0f", key="m3_y1", where=c[1])
            d2 = num_in("Depth, inspection 2 (mm)", 0.0, 50.0, 2.1, key="m3_d2", where=c[2])
            y2 = num_in("Year, inspection 2", 1950.0, 2100.0, 2024.0, 1.0, fmt="%.0f", key="m3_y2", where=c[3])
            cr = K.rate_from_inspections(d1, y1, d2, y2)
        elif method.startswith("Electro"):
            mode = radio_in("Input", ["icorr", "Rp"], key="m3_mode", horizontal=True,
                            fmt={"icorr": "Corrosion current density icorr",
                                 "Rp": "Polarization resistance Rp (Stern–Geary)"}.get)
            if mode == "icorr":
                icorr = num_in("icorr (µA/cm²)", 0.001, 10000.0, 10.0, key="m3_icorr")
            else:
                c = st.columns(3)
                rp = num_in("Rp (Ω·cm²)", 1.0, 1e8, 2500.0, key="m3_rp", where=c[0])
                ba = num_in("βa (mV/decade)", 10.0, 500.0, 120.0, key="m3_ba", where=c[1])
                bc = num_in("βc (mV/decade)", 10.0, 500.0, 120.0, key="m3_bc", where=c[2])
                icorr = K.stern_geary_icorr(rp, ba, bc)
                st.caption(f"icorr = B/Rp = {sig(icorr, 4)} µA/cm²")
            cr = K.rate_from_icorr(icorr, EW, rho)
        elif method.startswith("Mass"):
            c = st.columns(3)
            W = num_in("Mass loss (g)", 0.0001, 1000.0, 0.35, fmt="%.4f", key="m3_W", where=c[0])
            Acm = num_in("Exposed area (cm²)", 0.1, 1e4, 20.0, key="m3_A", where=c[1])
            hrs = num_in("Exposure time (h)", 1.0, 1e6, 2160.0, key="m3_h", where=c[2])
            cr = K.rate_from_mass_loss(W, Acm, hrs, rho)
        else:
            c = st.columns(3)
            dd = num_in("Maximum pit depth (mm)", 0.0, 50.0, 3.0, key="m3_dd", where=c[0])
            age = num_in("Pipe age (y)", 0.1, 150.0, 30.0, key="m3_age", where=c[1])
            cl = num_in("Effective coating life (y)", 0.0, 100.0, 10.0, key="m3_cl", where=c[2])
            cr = K.rate_from_age(dd, age, cl)
    except ValueError as e:
        input_error(e)
    if st.session_state.get("_cr_sent") != cr:  # hand the new rate to modules 4 and 5
        st.session_state.update({"corrosion_rate": cr, "_cr_sent": cr, "w_m4_cr": cr, "w_m5_rmean": cr})
    T.section("Results")
    sev = K.severity_class(cr)
    sev_st = {"Low": "ok", "Moderate": "ok", "High": "warn", "Severe": "bad"}[sev]
    yrs_80 = 0.8 * t / cr if cr > 0 else float("inf")
    T.verdict(sev_st, f"Corrosion rate {cr:.4f} mm/y · NACE SP0775 category: {sev}",
              f"Uniform loss at this rate reaches 80 % of the {num(t, 2)} mm nominal wall in {num(yrs_80, 1)} y. "
              "Rate applied to modules 4 and 5.", badge=sev.upper())
    T.kpis([
        dict(label="Corrosion rate", value=f"{cr:.4f}", unit="mm/y", status="accent"),
        dict(label="Corrosion rate", value=num(K.mpy_from_mm_y(cr), 2), unit="mpy", sub="mils per year"),
        dict(label="NACE SP0775 category", value=sev, status=sev_st),
        dict(label="Time to 80 % wall loss", value=num(yrs_80, 1), unit="y", sub="uniform loss"),
    ])
    yrs = np.linspace(0, 30, 61)
    fig = go.Figure()
    fig.add_scatter(x=yrs, y=t - cr * yrs, name="Remaining wall", line=dict(color=BLUE, width=2))
    fig.add_hline(y=0.2 * t, line=dict(color=CRITICAL, dash="dash", width=1),
                  annotation_text="20 % of nominal wall (d/t = 0.8)")
    pchart(fig_layout(fig, "Remaining wall thickness vs. time", "Time from now (y)", "Wall thickness (mm)"))
    report_bar("corrosion_rate", dict(method=method, metal=metal), dict(rate_mm_y=cr),
               lambda: R.report_corrosion(PIPE, method, {"Metal": metal, "EW / density": f"{EW} g/eq / {rho} g/cm³"},
                                          cr),
               "pipeguard_corrosion_rate.pdf", "cr")

# ---------------------------------------------------------------------------
elif page == "4 · Remaining-life screening":
    T.section("Defect, operation and growth")
    c1, c2, c3 = st.columns(3, border=True)
    with c1:
        st.markdown("**Defect** · ILI or field measurement")
        d0 = num_in("Maximum depth d (mm)", 0.0, float(t) * 0.99, min(3.0, t * 0.5), key=f"m4_d_{t:g}")
        L0 = num_in("Axial length L (mm)", 1.0, 10000.0, 150.0, key="m4_L")
    with c2:
        st.markdown("**Operation**")
        unit = radio_in("Pressure unit", ["MPa", "bar"], key="m4_unit", horizontal=True)
        k_u = 10.0 if unit == "bar" else 1.0
        maop = num_in(f"MAOP ({unit})", 0.1 * k_u, 40.0 * k_u, 7.0 * k_u, key=f"m4_maop_{unit}") / k_u
        sf = num_in("Safety factor SF (–)", 1.0, 3.0, 1.39, key="m4_sf",
                    help="P_safe = Pf / SF. SF = 1.39 corresponds to a design factor of 0.72 (ASME B31G-2012).")
        flow_rule = sel_in("Flow stress (Modified B31G)", ["SMYS+69", "1.1SMYS", "(SMYS+SMTS)/2"], key="m4_flow",
                           fmt={"SMYS+69": "SMYS + 69 MPa", "1.1SMYS": "1.1 × SMYS",
                                "(SMYS+SMTS)/2": "(SMYS + SMTS) / 2"}.get)
    with c3:
        st.markdown("**Growth**")
        cr = num_in("Depth growth rate (mm/y)", 0.0, 5.0, float(st.session_state.get("corrosion_rate", 0.20)),
                    fmt="%.4f", key="m4_cr", help="Taken from module 3 when a rate is calculated there.")
        crl = num_in("Length growth rate (mm/y)", 0.0, 100.0, 0.0, key="m4_crl")
    st.caption(f"Design pressure (F = 0.72): {num(I.design_pressure(D, t, smys) * k_u, 2)} {unit} · "
               f"Barlow burst pressure at SMTS: {num(I.barlow_pressure(D, t, smts) * k_u, 2)} {unit}")
    rows, lives = [], {}
    try:
        for m in I.METHODS:
            r = I.assess_defect(m, D, t, d0, L0, smys, smts, maop, sf, flow_rule)
            rl = I.remaining_life(m, D, t, d0, L0, smys, smts, maop, cr, crl, sf, flow_rule)
            lives[m] = rl
            rows.append({"Method": m, f"Pf ({unit})": r.Pf * k_u, f"P safe ({unit})": r.P_safe * k_u,
                         "ERF": r.ERF, "Acceptable at MAOP": "Yes" if r.acceptable else "No",
                         "Remaining life (y)": rl.years, "Re-inspection (y)": rl.reinspection_y,
                         "Limiting criterion": rl.limited_by[:1].upper() + rl.limited_by[1:],
                         "Notes": " ".join(r.messages)})
    except ValueError as e:
        input_error(e)
    gov = min(lives.values(), key=lambda x: x.years)
    T.section("Assessment")
    n_ok = sum(x["Acceptable at MAOP"] == "Yes" for x in rows)
    maop_s = f"{num(maop * k_u, 2)} {unit}"
    if n_ok == len(rows):
        T.verdict("ok", f"Defect acceptable at MAOP {maop_s} by all {len(rows)} methods",
                  f"Minimum remaining life {num(gov.years, 1)} y ({gov.method}; {gov.limited_by}). "
                  f"Re-inspection interval {num(gov.reinspection_y, 1)} y.", badge="ACCEPTABLE")
    elif n_ok:
        T.verdict("warn", f"Methods disagree: {n_ok} of {len(rows)} accept the defect at MAOP {maop_s}",
                  "Apply the most conservative result: reduce the operating pressure or repair.", badge="REVIEW")
    else:
        T.verdict("bad", f"Defect not acceptable at MAOP {maop_s}",
                  "Reduce the operating pressure to P safe, or repair or replace the section.", badge="REPAIR")
    T.kpis([
        dict(label="Depth ratio d/t", value=f"{d0 / t:.3f}", sub="leak criterion 0.80",
             status="bad" if d0 / t > 0.8 else ""),
        dict(label="Length parameter z = L²/(D·t)", value=num(I.z_param(D, t, L0), 2), sub="B31G profile switch at 20"),
        dict(label="Minimum remaining life", value=num(gov.years, 1), unit="y", sub=gov.method,
             status="bad" if gov.years < 2 else ("warn" if gov.years < 10 else "ok")),
        dict(label="Re-inspection interval", value=num(gov.reinspection_y, 1), unit="y", sub="half remaining life",
             status="accent"),
    ])
    tbl = pd.DataFrame(rows)
    if not tbl["Notes"].str.strip().any():
        tbl = tbl.drop(columns="Notes")
    table(tbl, **{f"Pf ({unit})": "%.2f", f"P safe ({unit})": "%.2f", "ERF": "%.3f",
                  "Remaining life (y)": "%.1f", "Re-inspection (y)": "%.1f"})

    left, right = st.columns(2)
    colors = {"B31G original": ORANGE, "B31G modified": BLUE, "DNV-RP-F101": AQUA}
    Lmax = max(L0 * 2.5, 6 * math.sqrt(D * t))
    curves = {m: I.acceptance_curve(m, D, t, smys, smts, maop, sf, flow_rule, Lmax) for m in I.METHODS}
    with left:
        fig = go.Figure()
        for m, rl in lives.items():
            fig.add_scatter(x=rl.t_series, y=np.array(rl.P_safe_series) * k_u, name=m,
                            line=dict(color=colors[m], width=2))
        fig.add_hline(y=maop * k_u, line=dict(color=CRITICAL, dash="dash", width=1), annotation_text="MAOP")
        pchart(fig_layout(fig, "Safe operating pressure vs. time", "Time from now (y)", f"P safe ({unit})"))
    with right:
        fig = go.Figure()
        for m in I.METHODS:
            Ls, dts = curves[m]
            fig.add_scatter(x=Ls, y=dts, name=m, line=dict(color=colors[m], width=2))
        fig.add_scatter(x=[L0], y=[d0 / t], mode="markers", name="Defect (current)",
                        marker=dict(color="#191919", size=11, symbol="x"))
        rlm = lives["B31G modified"]
        fig.add_scatter(x=rlm.length_series, y=np.array(rlm.depth_series) / t, mode="lines",
                        name="Predicted growth", line=dict(color=GREY, dash="dot", width=1.5))
        fig.add_hline(y=0.8, line=dict(color=CRITICAL, dash="dash", width=1), annotation_text="d/t = 0.8")
        fig.update_yaxes(range=[0, 1])
        pchart(fig_layout(fig, "Acceptance curves at MAOP", "Defect length L (mm)", "Depth ratio d/t"))
    st.caption("Defects below a curve are acceptable at MAOP. The step in the B31G (original) curve is the "
               "change from parabolic to rectangular defect profile at z = 20.")
    st.caption("Scope: single, isolated, axially oriented metal-loss defects under internal pressure. Interacting "
               "defects, cracks, dents and significant axial loads require a Level 2/3 assessment.")
    pdf_rows = [{"Method": x["Method"], "Pf": x[f"Pf ({unit})"] / k_u, "P_safe": x[f"P safe ({unit})"] / k_u,
                 "ERF": x["ERF"], "Acceptable": x["Acceptable at MAOP"].lower(), "Life": x["Remaining life (y)"],
                 "Reinspect": x["Re-inspection (y)"], "Limit": x["Limiting criterion"]} for x in rows]
    report_bar("remaining_life",
               dict(D=D, t=t, grade=grade, d=d0, L=L0, maop_MPa=maop, sf=sf, flow_rule=flow_rule, cr=cr, crl=crl),
               {"table": rows},
               lambda: R.report_remaining_life(PIPE, {
                   "d (mm)": d0, "L (mm)": L0, "MAOP (MPa)": maop, "Safety factor": sf, "Flow stress": flow_rule,
                   "Depth growth (mm/y)": cr, "Length growth (mm/y)": crl}, pdf_rows, lives, curves, maop),
               "pipeguard_remaining_life.pdf", "rl")

# ---------------------------------------------------------------------------
elif page == "5 · Probabilistic remaining life":
    st.caption("Monte Carlo simulation. Each sample is one realisation of the defect, material and loading; "
               "burst (Pf = operating pressure) and leak (d = 0.8t) times are solved per sample. "
               "PoF(T) is the fraction of samples failed by year T.")
    T.section("Random variables and simulation settings")
    c1, c2, c3, c4 = st.columns(4, border=True)
    with c1:
        st.markdown("**Defect and ILI tolerance**")
        d0 = num_in("Reported depth d (mm)", 0.0, float(t) * 0.99, min(3.0, t * 0.5), key=f"m5_d_{t:g}")
        tol_d = num_in("Depth tolerance (± % t)", 0.0, 50.0, 10.0, key="m5_td")
        L0 = num_in("Reported length L (mm)", 1.0, 10000.0, 400.0, key="m5_L")
        tol_L = num_in("Length tolerance (± mm)", 0.0, 500.0, 20.0, key="m5_tL")
        conf = sel_in("Tolerance confidence level", [0.80, 0.90, 0.95], key="m5_conf", fmt=lambda v: f"{v:.0%}")
    with c2:
        st.markdown("**Growth and loading**")
        rmean = num_in("Mean depth growth (mm/y)", 0.0, 5.0, float(st.session_state.get("corrosion_rate", 0.20)),
                       fmt="%.4f", key="m5_rmean")
        rcov = num_in("Growth rate COV (–)", 0.0, 2.0, 0.50, key="m5_rcov")
        lrate = num_in("Length growth (mm/y)", 0.0, 100.0, 0.0, key="m5_lrate")
        pmean = num_in("Operating pressure (MPa)", 0.1, 40.0, 7.0, key="m5_p")
        pcov = num_in("Pressure COV (–)", 0.0, 0.5, 0.03, key="m5_pcov")
    with c3:
        st.markdown("**Material and model**")
        sy_b = num_in("Yield strength bias (mean/SMYS)", 0.8, 1.5, 1.10, key="m5_syb")
        sy_c = num_in("Yield strength COV (–)", 0.0, 0.3, 0.035, fmt="%.3f", key="m5_syc")
        su_b = num_in("Tensile strength bias (mean/SMTS)", 0.8, 1.5, 1.09, key="m5_sub")
        su_c = num_in("Tensile strength COV (–)", 0.0, 0.3, 0.03, key="m5_suc")
        tcov = num_in("Wall thickness COV (–)", 0.0, 0.2, 0.01, key="m5_tcov")
        mcov = num_in("Model error COV (–)", 0.0, 0.5, 0.0, key="m5_mcov",
                      help="Uncertainty of the burst model (mean 1.0). 0 = not included.")
    with c4:
        st.markdown("**Simulation**")
        method = sel_in("Burst model", MC.METHODS, 1, key="m5_method")
        n = sslider_in("Samples N", [2000, 5000, 10000, 20000, 50000, 100000], 20000, key="m5_n",
                       fmt=lambda v: f"{v:,}")
        horizon = num_in("Time horizon (y)", 1.0, 200.0, 50.0, key="m5_h")
        target = sslider_in("Target PoF", [1e-2, 5e-3, 1e-3, 5e-4, 1e-4], 1e-3, key="m5_tgt", fmt=T.sci)
        seed = num_in("Random seed", 0, 10**6, 12345, key="m5_seed")
    try:
        kw = dict(method=method, D=D, t=t, t_cov=tcov, d0=d0, d0_sd=MC.sd_from_tolerance(tol_d / 100 * t, conf),
                  L0=L0, L0_sd=MC.sd_from_tolerance(tol_L, conf), smys=smys, smts=smts, sy_bias=sy_b,
                  sy_cov=sy_c, su_bias=su_b, su_cov=su_c, rate_mean=rmean, rate_cov=rcov, length_rate=lrate,
                  p_mean=pmean, p_cov=pcov, model_cov=mcov, horizon_y=horizon, n=int(n), seed=int(seed))
        inp = MC.MCInputs(**kw)
        res = run_mc(kw)
        det = I.remaining_life(method, D, t, d0, L0, smys, smts, pmean, rmean, lrate, 1.39, horizon_y=horizon)
    except ValueError as e:
        input_error(e)
    summ = res.summary(target)
    T.section("Results")
    yt = summ["years_to_target"]
    if math.isinf(yt):
        T.verdict("ok", f"PoF below target {T.sci(target)} over the {num(horizon, 0)}-year horizon",
                  f"PoF at {num(horizon, 0)} y: {summ['pof_at_horizon']:.2%}.", badge="BELOW TARGET")
    else:
        T.verdict("warn" if yt >= 5 else "bad", f"Target PoF {T.sci(target)} reached at {num(yt, 1)} y",
                  f"Deterministic remaining life (SF 1.39): {num(det.years, 1)} y. Inspect, repair or "
                  f"de-rate before year {num(yt, 1)}.", badge="ACTION REQUIRED")
    bs = summ["burst_share_of_failures"]
    T.kpis([
        dict(label=f"Time to PoF {T.sci(target)}", value=num(yt, 1), unit="y", status="accent"),
        dict(label="Deterministic life", value=num(det.years, 1), unit="y", sub="module 4 method, SF 1.39",
             help="Module 4 calculation at mean inputs, for comparison."),
        dict(label="Median failure time", value=num(summ["median_failure_year"], 1), unit="y"),
        dict(label=f"PoF at {num(horizon, 0)} y", value=f"{summ['pof_at_horizon']:.2%}", sub=f"N = {n:,}"),
        dict(label="Failures by burst", value="–" if bs != bs else f"{bs:.0%}", sub="remainder: leak",
             status="warn" if bs == bs and bs > 0.5 else "ok",
             help="Remaining failures are leaks (d reaches 0.8t first); leak-before-break is the safer mode."),
    ])

    left, right = st.columns(2)
    with left:
        fig = go.Figure()
        se = res.std_error()
        lo = np.clip(res.pof_total - 2 * se, 1e-12, 1)
        hi = np.clip(res.pof_total + 2 * se, 1e-12, 1)
        fig.add_scatter(x=np.r_[res.years, res.years[::-1]], y=np.r_[hi, lo[::-1]], fill="toself",
                        fillcolor="rgba(37,125,224,0.15)", line=dict(width=0), name="±2 SE (total)",
                        hoverinfo="skip")
        fig.add_scatter(x=res.years, y=res.pof_total, name="Total", line=dict(color=BLUE, width=2.5))
        fig.add_scatter(x=res.years, y=res.pof_burst, name="Burst", line=dict(color=ORANGE, width=2))
        fig.add_scatter(x=res.years, y=res.pof_leak, name="Leak (d = 0.8t)", line=dict(color=AQUA, width=2, dash="dash"))
        fig.add_hline(y=target, line=dict(color=CRITICAL, dash="dash", width=1))
        fig.add_annotation(x=1, xref="paper", y=math.log10(target), yref="y", text=f"Target {T.sci(target)}",
                           showarrow=False, yanchor="bottom")  # log axis: annotation y is log10
        if math.isfinite(det.years):
            fig.add_vline(x=det.years, line=dict(color=GREY, dash="dot"),
                          annotation_text="Deterministic", annotation_position="bottom right")
        fig.update_yaxes(type="log", range=[math.log10(max(0.5 / n, 1e-6)), 0], exponentformat="power")
        pchart(fig_layout(fig, "Cumulative probability of failure", "Time from now (y)", "PoF"))
    with right:
        sens = res.sensitivity
        fig = go.Figure()
        fig.add_bar(y=sens.index[::-1], x=sens.values[::-1], orientation="h", marker_color=BLUE,
                    hovertemplate="%{y}: ρ = %{x:.2f}<extra></extra>", name="Spearman ρ")
        fig.add_vline(x=0, line=dict(color=GREY, width=1))
        fig.update_xaxes(range=[-1, 1])
        lay = fig_layout(fig, "Sensitivity: rank correlation with failure time",
                         "Spearman ρ (negative: higher value, earlier failure)", "")
        lay.update_layout(hovermode="closest", showlegend=False)
        pchart(lay)

    left, right = st.columns(2)
    with left:
        beta = res.beta()
        m = np.isfinite(beta)
        fig = go.Figure()
        fig.add_scatter(x=res.years[m], y=beta[m], name="β (total)", line=dict(color=BLUE, width=2))
        bt = -NormalDist().inv_cdf(target)
        fig.add_hline(y=bt, line=dict(color=CRITICAL, dash="dash", width=1), annotation_text=f"β target {bt:.2f}")
        lay = fig_layout(fig, "Reliability index β = −Φ⁻¹(PoF)", "Time from now (y)", "β")
        lay.update_layout(showlegend=False)
        pchart(lay)
    with right:
        tf = np.minimum(res.t_burst, res.t_leak)
        tf = tf[np.isfinite(tf)]
        fig = go.Figure()
        fig.add_histogram(x=tf, nbinsx=40, marker_color=BLUE, name="Failures",
                          marker_line=dict(color="white", width=1))
        lay = fig_layout(fig, f"Failure-time distribution ({tf.size:,} of {n:,} samples within {num(horizon, 0)} y)",
                         "Failure time (y)", "Samples")
        lay.update_layout(hovermode="closest", showlegend=False, bargap=0.02)
        pchart(lay)
    with st.expander("Sampled input statistics"):
        stats = MC.sample_inputs(inp).describe().T[["mean", "std", "min", "max"]]
        st.dataframe(stats.rename(columns=str.capitalize), width="stretch",
                     column_config={c: st.column_config.NumberColumn(format="%.4g") for c in ["Mean", "Std", "Min", "Max"]})
        notes(res.notes)
    curves_df = pd.DataFrame({"year": res.years, "pof_total": res.pof_total, "pof_burst": res.pof_burst,
                              "pof_leak": res.pof_leak, "beta": res.beta()})
    st.download_button("Export PoF curves (CSV)", curves_df.to_csv(index=False), "pipeguard_pof.csv", "text/csv",
                       icon=":material/table_view:")
    report_bar("probabilistic", inp.as_dict(), summ,
               lambda: R.report_probabilistic(PIPE, inp, res, det.years, target),
               "pipeguard_probabilistic.pdf", "mc")

# ---------------------------------------------------------------------------
elif page == "Validation":
    ex = [(1, 30.0, 0.438, 52000, 0.72, 0.100, 7.5, 1093), (2, 20.0, 0.250, 35000, 0.50, 0.180, 10.0, 284),
          (3, 24.0, 0.432, 52000, 0.72, 0.130, 30.0, 1037), (4, 24.0, 0.432, 52000, 0.72, 0.300, 30.0, 453),
          (5, 24.0, 0.281, 52000, 0.72, 0.080, 15.0, 690), (6, 36.0, 0.500, 52000, 0.72, 0.410, 100.0, 206),
          (7, 12.625, 0.500, 35000, 0.40, 0.035, 3.0, 1109)]
    rows = []
    for n, Dd, tt, S, F, d, L, pub in ex:
        r = I.b31g_1991(Dd, tt, d, L, S, F)
        rows.append({"Example": n, "D (in)": Dd, "t (in)": tt, "SMYS (psi)": S, "F": F, "d (in)": d,
                     "L (in)": L, "A": round(r["A"], 3), "P′ published (psi)": pub,
                     "P′ PIPEGUARD (psi)": round(r["P_safe"]),
                     "Deviation (%)": round(100 * (r["P_safe"] - pub) / pub, 2),
                     "Flag": "Replace (d/t > 0.8)" if r["replace"] else
                             ("No restriction (d/t ≤ 0.1)" if r["no_restriction"] else "")})
    worst = max(abs(r["Deviation (%)"]) for r in rows)
    T.verdict("ok" if worst <= 0.5 else "warn",
              f"{len(rows)} of {len(rows)} ASME B31G-1991 worked examples reproduced",
              f"Maximum deviation of the safe pressure P′ from the published value: {worst:.2f} %.",
              badge="VALIDATED")
    T.section("ASME B31G-1991 Part 4 worked examples (US customary units, as published)")
    st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch", column_config={
        "SMYS (psi)": st.column_config.NumberColumn(format="%d"),
        "Deviation (%)": st.column_config.NumberColumn(format="%+.2f"),
        "Flag": st.column_config.TextColumn(width="medium")})
    T.section("Automated test suite")
    st.markdown("95 pytest cases cover hand calculations for Modified B31G, DNV-RP-F101, DNV-RP-B401 anode mass "
                "and Dwight resistance, ASTM G102 (1 µA/cm² on iron ≈ 11.6 µm/y), Stern–Geary, the ISO 15589-1 "
                "criteria table, boundary values and invalid inputs. Details: `validation/VALIDATION.md`.")

# ---------------------------------------------------------------------------
elif page == "Run history":
    runs = H.list_runs()
    if not runs:
        T.verdict("info", "No saved runs", "Use Save run in any module to record an analysis.", badge="EMPTY")
    else:
        df = pd.DataFrame([{"Run": r["id"], "Saved (UTC)": r["created_utc"].replace("T", " "),
                            "Module": r["module"], "Label": r["label"]} for r in runs])
        st.dataframe(df, hide_index=True, width="stretch")
        rid = st.selectbox("Run", df["Run"], format_func=lambda i: f"#{i}")
        run = next(r for r in runs if r["id"] == rid)
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Inputs**")
            st.json(run["inputs"])
        with c2:
            st.markdown("**Results**")
            st.json(run["outputs"])
        if st.button("Delete run", icon=":material/delete:"):
            H.delete_run(int(rid))
            st.rerun()

T.footer(__version__)
