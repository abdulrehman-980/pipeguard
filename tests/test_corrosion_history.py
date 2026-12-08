import math
import pytest
from pipeguard import corrosion as K, history as H


def test_g102_iron():
    # ASTM G102: 1 µA/cm² on iron ≈ 11.6 µm/y
    assert K.rate_from_icorr(1.0, 27.92, 7.87) == pytest.approx(0.0116, abs=2e-4)
    assert K.icorr_from_rate(K.rate_from_icorr(5, 27.92, 7.87), 27.92, 7.87) == pytest.approx(5)


def test_stern_geary():
    # βa=βc=120 mV -> B = 26.06 mV; Rp=1000 Ω·cm² -> 26.06 µA/cm²
    assert K.stern_geary_icorr(1000, 120, 120) == pytest.approx(26.06, abs=0.01)


def test_mass_loss():
    # 1 g from 10 cm² in 8760 h, ρ=7.87 -> 8.76e4/(10*8760*7.87) mm/y
    assert K.rate_from_mass_loss(1, 10, 8760, 7.87) == pytest.approx(8.76e4 / (10 * 8760 * 7.87))


def test_inspection_rate():
    assert K.rate_from_inspections(1.0, 2015, 2.5, 2020) == pytest.approx(0.3)
    with pytest.raises(ValueError):
        K.rate_from_inspections(2.0, 2015, 1.0, 2020)
    with pytest.raises(ValueError):
        K.rate_from_inspections(1.0, 2020, 2.0, 2015)


def test_severity():
    assert K.severity_class(0.01) == "Low"
    assert K.severity_class(0.1) == "Moderate"
    assert K.severity_class(0.2) == "High"
    assert K.severity_class(0.5) == "Severe"


def test_history_roundtrip(tmp_path):
    db = tmp_path / "h.db"
    rid = H.save_run("integrity", {"a": 1}, {"years": math.inf, "x": [1.0, float("nan")]}, "t", db)
    runs = H.list_runs(db_path=db)
    assert runs[0]["id"] == rid and runs[0]["outputs"]["years"] == "inf"
    H.delete_run(rid, db)
    assert H.list_runs(db_path=db) == []
