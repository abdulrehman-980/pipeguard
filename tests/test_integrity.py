import math
import pytest
from pipeguard import integrity as I

# ASME B31G-1991, Part 4 worked examples 1-7 (inches, psi).
# (D, t, SMYS, F, d, L, P' printed in the standard)
B31G_1991_EXAMPLES = [
    (30.0, 0.438, 52000, 0.72, 0.100, 7.5, 1093),
    (20.0, 0.250, 35000, 0.50, 0.180, 10.0, 284),
    (24.0, 0.432, 52000, 0.72, 0.130, 30.0, 1037),
    (24.0, 0.432, 52000, 0.72, 0.300, 30.0, 453),
    (24.0, 0.281, 52000, 0.72, 0.080, 15.0, 690),
    (36.0, 0.500, 52000, 0.72, 0.410, 100.0, 206),
    (12.625, 0.500, 35000, 0.40, 0.035, 3.0, 1109),
]


@pytest.mark.parametrize("D,t,S,F,d,L,expected", B31G_1991_EXAMPLES)
def test_b31g_1991_worked_examples(D, t, S, F, d, L, expected):
    r = I.b31g_1991(D, t, d, L, S, F)
    assert r["P_safe"] == pytest.approx(expected, abs=2.0)


def test_example6_flags_replacement():
    r = I.b31g_1991(36.0, 0.5, 0.41, 100.0, 52000, 0.72)
    assert r["replace"]


def test_folias_factors():
    assert I.folias_original(0) == 1.0
    assert I.folias_modified(0) == 1.0
    assert I.folias_modified(50) == pytest.approx(math.sqrt(1 + 0.6275 * 50 - 0.003375 * 2500))
    # piecewise function nearly continuous at z = 50
    assert abs(I.folias_modified(50) - (0.032 * 50 + 3.3)) < 0.05


def test_modified_b31g_hand_calculation():
    # D=508 mm, t=9.5 mm, d=4 mm, L=200 mm, X52 (SMYS 360 MPa)
    z = 200**2 / (508 * 9.5)
    M = math.sqrt(1 + 0.6275 * z - 0.003375 * z**2)
    sflow = 360 + 68.95
    sf = sflow * (1 - 0.85 * 4 / 9.5) / (1 - 0.85 * 4 / 9.5 / M)
    expected = 2 * sf * 9.5 / 508
    assert I.b31g_modified_pf(508, 9.5, 4, 200, 360) == pytest.approx(expected, rel=1e-12)
    assert expected == pytest.approx(12.07, abs=0.01)


def test_dnv_f101_hand_calculation():
    Q = math.sqrt(1 + 0.31 * (200 / math.sqrt(508 * 9.5)) ** 2)
    exp = 2 * 9.5 * 460 / (508 - 9.5) * (1 - 4 / 9.5) / (1 - (4 / 9.5) / Q)
    assert I.dnv_f101_pf(508, 9.5, 4, 200, 460) == pytest.approx(exp)


def test_zero_depth_gives_intact_pipe():
    pf = I.b31g_modified_pf(508, 9.5, 0.0, 200, 360)
    assert pf == pytest.approx(2 * (360 + 68.95) * 9.5 / 508)


@pytest.mark.parametrize("method", I.METHODS)
def test_pressure_decreases_with_depth_and_length(method):
    p = [I.failure_pressure(method, 508, 9.5, d, 200, 360, 460) for d in (1, 3, 5, 7)]
    assert all(a > b for a, b in zip(p, p[1:]))
    q = [I.failure_pressure(method, 508, 9.5, 4, L, 360, 460) for L in (20, 100, 400, 1500)]
    assert all(a >= b for a, b in zip(q, q[1:])) and q[0] > q[-1]


@pytest.mark.parametrize("bad", [
    dict(D=0, t=9.5, d=1, L=10), dict(D=508, t=-1, d=1, L=10),
    dict(D=508, t=9.5, d=9.5, L=10), dict(D=508, t=9.5, d=-1, L=10),
    dict(D=508, t=9.5, d=1, L=0), dict(D=10, t=6, d=1, L=10),
])
def test_invalid_geometry_rejected(bad):
    with pytest.raises(ValueError):
        I.b31g_modified_pf(bad["D"], bad["t"], bad["d"], bad["L"], 360)


def test_deep_defect_rejected():
    r = I.assess_defect("B31G modified", 508, 9.5, 8.0, 50, 360, 460, 1.0)
    assert not r.acceptable


def test_remaining_life_hits_maop():
    args = dict(method="B31G modified", D=508, t=9.5, d0=3, L0=150, smys=360, smts=460,
                maop=7.0, depth_rate_mm_y=0.3, length_rate_mm_y=1.0)
    rl = I.remaining_life(**args)
    assert 0 < rl.years < 100
    d = 3 + 0.3 * rl.years
    L = 150 + 1.0 * rl.years
    ps = I.b31g_modified_pf(508, 9.5, d, L, 360, 460) / 1.39
    assert ps == pytest.approx(7.0, rel=1e-4)


def test_remaining_life_depth_limited():
    # very low MAOP: depth limit 0.8t governs -> (0.8*10 - 2)/0.5 = 12 years
    rl = I.remaining_life("B31G modified", 508, 10, 2, 50, 360, 460, 1.0, 0.5)
    assert rl.years == pytest.approx(12.0, rel=1e-6)
    assert "depth" in rl.limited_by


def test_remaining_life_zero_rate_infinite():
    rl = I.remaining_life("B31G modified", 508, 9.5, 2, 50, 360, 460, 5.0, 0.0)
    assert math.isinf(rl.years)


def test_acceptance_curve_consistent():
    Ls, dts = I.acceptance_curve("B31G modified", 508, 9.5, 360, 460, 7.0)
    assert all(a >= b - 1e-9 for a, b in zip(dts, dts[1:]))  # non-increasing with length
    k = 60
    if 0 < dts[k] < 0.8:
        ps = I.b31g_modified_pf(508, 9.5, dts[k] * 9.5, Ls[k], 360, 460) / 1.39
        assert ps == pytest.approx(7.0, rel=1e-3)
