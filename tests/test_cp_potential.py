import math
import numpy as np
import pandas as pd
import pytest
from pipeguard import cp_potential as P


def test_reference_conversion():
    assert P.convert_reference(-800, "Ag/AgCl (seawater)", "CSE (Cu/CuSO4)") == pytest.approx(-850)
    assert P.convert_reference(-850, "CSE (Cu/CuSO4)", "SCE (saturated calomel)") == pytest.approx(-775)
    x = P.convert_reference(-912, "CSE (Cu/CuSO4)", "Zn (seawater)")
    assert P.convert_reference(x, "Zn (seawater)", "CSE (Cu/CuSO4)") == pytest.approx(-912)


@pytest.mark.parametrize("kw,ep,el,allow", [
    (dict(), -850, -1200, True),
    (dict(temperature_C=70), -950, -1200, False),
    (dict(temperature_C=50), -900, -1200, False),
    (dict(anaerobic_srb=True), -950, -1200, False),
    (dict(soil_resistivity_ohm_m=500), -750, -1200, True),
    (dict(soil_resistivity_ohm_m=2000), -650, -1200, True),
    (dict(smys_MPa=600), -850, -1100, True),
])
def test_resolve_criteria(kw, ep, el, allow):
    c = P.resolve_criteria(**kw)
    assert c.protection_potential == pytest.approx(ep)
    assert c.limiting_potential == el
    assert c.allow_100mV is allow


def test_point_status():
    c = P.resolve_criteria()
    assert P.assess_point(-1100, -920, -600, c)["status"] == P.STATUS_PROTECTED
    assert P.assess_point(-1300, -1250, -600, c)["status"] == P.STATUS_OVER
    r = P.assess_point(-900, -800, -650, c)
    assert r["status"] == P.STATUS_PROTECTED_100 and r["shift_mV"] == 150 and r["ir_drop_mV"] == 100
    assert P.assess_point(-900, -780, -700, c)["status"] == P.STATUS_UNDER
    # boundary: exactly -850 passes
    assert P.assess_point(-950, -850, None, c)["status"] == P.STATUS_PROTECTED
    # ON-only reading above -850 is under-protected; below it is unverified
    assert P.assess_point(-800, None, None, c)["status"] == P.STATUS_UNDER
    assert P.assess_point(-1000, None, None, c)["status"] == P.STATUS_NO_DATA


def test_100mV_disabled_with_srb():
    c = P.resolve_criteria(anaerobic_srb=True)
    assert P.assess_point(-900, -800, -650, c)["status"] == P.STATUS_UNDER


def test_survey():
    df = pd.DataFrame({"chainage_km": [0, 1, 2, 3], "on_mV": [-1200, -1000, -900, -1400],
                       "off_mV": [-950, -870, -780, -1250], "native_mV": [-600] * 4})
    a = P.assess_survey(df, P.resolve_criteria())
    assert list(a["status"]) == [P.STATUS_PROTECTED, P.STATUS_PROTECTED,
                                 P.STATUS_PROTECTED_100, P.STATUS_OVER]
    s = P.survey_summary(a)
    assert s["points"] == 4 and s["compliance_pct"] == 75.0
    assert s["noncompliant_length_km"] == pytest.approx(0.5)


def test_survey_missing_columns():
    with pytest.raises(ValueError):
        P.assess_survey(pd.DataFrame({"chainage_km": [0]}), P.resolve_criteria())


def test_attenuation_infinite_and_finite():
    a = P.attenuation(508, 9.5, 1e4, 300, 100)
    x, s = P.attenuation_profile(a, 300, False)
    idx = np.argmin(abs(x - a.max_reach_km))
    assert s[idx] == pytest.approx(100, rel=0.02)
    f = P.attenuation(508, 9.5, 1e4, 300, 100, finite_length=True)
    assert f.max_reach_km > a.max_reach_km  # insulated end extends reach
    xf, sf = P.attenuation_profile(f, 300, True)
    assert sf[-1] == pytest.approx(100, rel=1e-6)
    # α = sqrt(Rs/Rl)
    assert a.alpha_per_km / 1000 == pytest.approx(math.sqrt(a.Rs_ohm_per_m / a.Rl_ohm_m))


def test_attenuation_rejects_bad_shift():
    with pytest.raises(ValueError):
        P.attenuation(508, 9.5, 1e4, 100, 100)
