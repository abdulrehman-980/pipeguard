"""Generate one example PDF report per module into examples/reports/.

    python examples/make_example_reports.py
"""
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeguard import cp_current as C, cp_potential as P, integrity as I, probabilistic as MC  # noqa: E402
from pipeguard import reports as R, corrosion as K, data as DATA  # noqa: E402

OUT = ROOT / "examples" / "reports"
OUT.mkdir(parents=True, exist_ok=True)
PIPE = dict(grade="X52", D=508.0, t=9.5, smys=360.0, smts=460.0)

# 1a Galvanic: 20 km, 20-inch, tropical 0-30 m, user coating a=0.01 b=0.0003, Al-Zn-In bracelets
area = C.pipe_surface_area(508, 20000)
ii, im, iff = DATA.DNV_CURRENT_DENSITY["0-30 m"]["Tropical (>20 °C)"]
d = C.current_demand(area, 25, ii, im, iff, 0.01, 0.0003)
g = C.galvanic_design(d, 100, 0.80, 2000, -1.05, 0.30, "bracelet", {"exposed_area_m2": 0.6},
                      pipeline_length_m=20000)
(OUT / "1a_cp_galvanic.pdf").write_bytes(R.report_galvanic(PIPE, {
    "Pipeline length": "20 km", "Surface area": f"{area:,.0f} m²", "Design life": "25 y",
    "Environment": "Seawater, 0-30 m, tropical", "Resistivity": "0.30 Ω·m", "a": 0.01, "b": 0.0003,
    "Anode": "Al-Zn-In bracelet", "Net mass per anode": "100 kg", "Utilisation u": 0.80}, g))

# 1b ICCP
Id = C.iccp_current_demand(area, 20, 0.05, 1.25)
r = C.iccp_design(Id, 30, 2.1, 0.25, 5, 3, 30, DATA.ICCP_ANODE_TYPES["High-silicon cast iron (HSCI)"], 0.8,
                  area, DATA.COATING_RESISTANCE["Coal-tar / asphalt enamel (aged)"], 0.10)
(OUT / "1b_cp_iccp.pdf").write_bytes(R.report_iccp(PIPE, {
    "Pipeline length": "20 km", "Bare-steel current density": "20 mA/m²", "Coating breakdown": "5 %",
    "Safety factor": 1.25, "Soil resistivity": "30 Ω·m", "Anode type": "HSCI"}, r, 30, 2.1, 0.25, 5))

# 2 CP potential
crit = P.resolve_criteria()
a = P.assess_survey(pd.read_csv(ROOT / "data" / "sample_cips_survey.csv"), crit)
att = P.attenuation(508, 9.5, 1e5, 550, 250)
(OUT / "2_cp_potential.pdf").write_bytes(R.report_cp_potential(
    PIPE, crit, a, P.survey_summary(a), att,
    {"Coating resistance": "100,000 Ω·m²", "Native potential": "-600 mV", "Drain-point potential": "-1150 mV"}))

# 3 Corrosion rate from two ILI runs
cr = K.rate_from_inspections(1.2, 2018, 2.1, 2024)
(OUT / "3_corrosion_rate.pdf").write_bytes(R.report_corrosion(
    PIPE, "Repeat inspections (ILI)", {"Depth 2018": "1.2 mm", "Depth 2024": "2.1 mm"}, cr))

# 4 Remaining life
lives = {m: I.remaining_life(m, 508, 9.5, 3, 150, 360, 460, 7.0, cr) for m in I.METHODS}
curves = {m: I.acceptance_curve(m, 508, 9.5, 360, 460, 7.0, L_max_mm=400) for m in I.METHODS}
rows = []
for m in I.METHODS:
    x = I.assess_defect(m, 508, 9.5, 3, 150, 360, 460, 7.0)
    rows.append({"Method": m, "Pf": x.Pf, "P_safe": x.P_safe, "ERF": x.ERF,
                 "Acceptable": "yes" if x.acceptable else "no", "Life": lives[m].years,
                 "Reinspect": lives[m].reinspection_y, "Limit": lives[m].limited_by})
(OUT / "4_remaining_life.pdf").write_bytes(R.report_remaining_life(
    PIPE, {"d (mm)": 3.0, "L (mm)": 150.0, "MAOP (MPa)": 7.0, "Safety factor": 1.39,
           "Depth growth (mm/y)": round(cr, 4)}, rows, lives, curves, 7.0))

# 5 Probabilistic
inp = MC.MCInputs(L0=400.0, d0_sd=MC.sd_from_tolerance(0.95, 0.8), L0_sd=MC.sd_from_tolerance(20, 0.8))
res = MC.run_monte_carlo(inp)
det = I.remaining_life("B31G modified", 508, 9.5, 3.0, 400.0, 360, 460, 7.0, 0.2, horizon_y=50)
(OUT / "5_probabilistic.pdf").write_bytes(R.report_probabilistic(PIPE, inp, res, det.years, 1e-3))
print("\n".join(sorted(p.name for p in OUT.glob("*.pdf"))))
