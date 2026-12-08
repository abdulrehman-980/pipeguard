import math
import pytest
from pipeguard import cp_current as C


def test_area():
    assert C.pipe_surface_area(1000, 1) == pytest.approx(math.pi)


def test_breakdown_capped():
    assert C.coating_breakdown(0.1, 0.1, 20) == 1.0
    assert C.coating_breakdown(0.02, 0.012, 10) == pytest.approx(0.14)


def test_current_demand_hand_calc():
    d = C.current_demand(1000.0, 20, 0.15, 0.07, 0.10, 0.05, 0.02)
    assert d.fc_mean == pytest.approx(0.05 + 0.02 * 10)
    assert d.I_initial == pytest.approx(1000 * 0.05 * 0.15)
    assert d.I_mean == pytest.approx(1000 * 0.25 * 0.07)
    assert d.I_final == pytest.approx(1000 * 0.45 * 0.10)


def test_anode_mass_dnv_formula():
    # 17.5 A mean for 20 y, Al-Zn-In 2000 Ah/kg, u=0.8 -> 17.5*20*8760/1600
    assert C.anode_net_mass(17.5, 20, 0.8, 2000) == pytest.approx(1916.25)


def test_dwight_long_slender():
    # rho=0.3, L=2 m, r=0.1 m
    exp = 0.3 / (2 * math.pi * 2) * (math.log(80) - 1)
    assert C.r_long_slender(0.3, 2, 0.1) == pytest.approx(exp)


def test_bracelet_and_flush():
    assert C.r_bracelet(0.3, 0.09) == pytest.approx(0.315 * 0.3 / 0.3)
    assert C.r_long_flush(0.3, 1.0, 0.2) == pytest.approx(0.3 / 1.2)


def test_short_slender_close_to_long_at_boundary():
    r_long = C.r_long_slender(0.3, 0.4, 0.1)
    r_short = C.r_short_slender(0.3, 0.4, 0.1)
    assert r_short == pytest.approx(r_long, rel=0.15)


def test_output_requires_driving_voltage():
    with pytest.raises(ValueError):
        C.anode_current_output(-0.80, -0.70, 0.1)
    assert C.anode_current_output(-0.80, -1.05, 0.125) == pytest.approx(2.0)


def test_galvanic_design_meets_all_checks():
    d = C.current_demand(5000.0, 25, 0.15, 0.07, 0.10, 0.01, 0.001)
    g = C.galvanic_design(d, 50, 0.8, 2000, -1.05, 0.3, "bracelet", {"exposed_area_m2": 0.5},
                          pipeline_length_m=10000)
    assert g.n_anodes * 50 * 0.8 * 2000 >= d.I_mean * 25 * 8760
    assert g.n_anodes * g.Ia_initial >= d.I_initial
    assert g.n_anodes * g.Ia_final >= d.I_final


def test_galvanic_slender_final_resistance_higher():
    d = C.current_demand(5000.0, 25, 0.15, 0.07, 0.10, 0.01, 0.001)
    g = C.galvanic_design(d, 200, 0.9, 2000, -1.05, 0.3, "slender",
                          {"length_m": 2.0, "radius_m": 0.1})
    assert g.anode_R_final > g.anode_R_initial


def test_sunde_reduces_to_dwight():
    assert C.r_vertical_groundbed(50, 1, 2, 0.1, 5) == pytest.approx(C.r_vertical_anode(50, 2, 0.1))
    assert C.r_vertical_groundbed(50, 10, 2, 0.1, 5) < C.r_vertical_anode(50, 2, 0.1)


def test_iccp_design():
    I_d = C.iccp_current_demand(20000, 20, 0.05, 1.25)
    assert I_d == pytest.approx(20000 * 0.020 * 0.05 * 1.25)
    r = C.iccp_design(I_d, 30, 2.0, 0.1, 5, 2.0, 30, 0.25, 0.8, 20000, 1e4)
    assert r.R_groundbed <= 1.0
    assert r.V_rectifier == pytest.approx(I_d * r.R_total + 2.0)
    assert r.rectifier_V_rating >= r.V_rectifier
    assert r.anode_life_y == pytest.approx(r.n_anodes * 30 * 0.8 / (0.25 * I_d))


@pytest.mark.parametrize("args", [(-1, 10), (500, 0), (float("nan"), 10)])
def test_area_rejects_bad_input(args):
    with pytest.raises(ValueError):
        C.pipe_surface_area(*args)
