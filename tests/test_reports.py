"""Every module's PDF report builds and is a valid PDF."""
import pandas as pd
import pytest
from pathlib import Path

pytest.importorskip("reportlab")
pytest.importorskip("matplotlib")
from pipeguard import (cp_current as C, cp_potential as P, integrity as I,  # noqa: E402
                       probabilistic as MC, reports as R)

PIPE = dict(grade="X52", D=508.0, t=9.5, smys=360.0, smts=460.0)
ROOT = Path(__file__).resolve().parents[1]


def _ok(pdf: bytes):
    assert pdf[:5] == b"%PDF-" and len(pdf) > 5000


def test_galvanic_and_iccp_reports():
    d = C.current_demand(30000, 25, 0.15, 0.07, 0.10, 0.01, 0.0003)
    g = C.galvanic_design(d, 100, 0.8, 2000, -1.05, 0.3, "bracelet", {"exposed_area_m2": 0.6},
                          pipeline_length_m=20000)
    _ok(R.report_galvanic(PIPE, {"a": 0.01, "b": 0.0003}, g))
    Id = C.iccp_current_demand(30000, 20, 0.05)
    r = C.iccp_design(Id, 30, 2.1, 0.25, 5, 3, 30, 0.25, 0.8, 30000, 1e4)
    _ok(R.report_iccp(PIPE, {"x": 1}, r, 30, 2.1, 0.25, 5))


def test_potential_report():
    crit = P.resolve_criteria()
    a = P.assess_survey(pd.read_csv(ROOT / "data" / "sample_cips_survey.csv"), crit)
    att = P.attenuation(508, 9.5, 1e5, 400, 250)
    _ok(R.report_cp_potential(PIPE, crit, a, P.survey_summary(a), att, {"rc": 1e5}))


def test_corrosion_and_life_reports():
    _ok(R.report_corrosion(PIPE, "ILI", {"Metal": "steel"}, 0.15))
    lives = {m: I.remaining_life(m, 508, 9.5, 3, 150, 360, 460, 7.0, 0.2) for m in I.METHODS}
    curves = {m: I.acceptance_curve(m, 508, 9.5, 360, 460, 7.0) for m in I.METHODS}
    rows = [{"Method": m, "Pf": 13.0, "P_safe": 9.4, "ERF": 0.74, "Acceptable": "yes",
             "Life": lives[m].years, "Reinspect": lives[m].reinspection_y, "Limit": lives[m].limited_by}
            for m in I.METHODS]
    _ok(R.report_remaining_life(PIPE, {"d (mm)": 3.0, "L (mm)": 150.0}, rows, lives, curves, 7.0))


def test_probabilistic_report():
    inp = MC.MCInputs(n=2000)
    res = MC.run_monte_carlo(inp)
    _ok(R.report_probabilistic(PIPE, inp, res, 10.6, 1e-3))
