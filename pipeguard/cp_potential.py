"""Module 2 - Cathodic protection potential assessment.

* Protection criteria per ISO 15589-1:2015 (clause 6, Table 1) and
  NACE SP0169-2013 (section 6): -850 mV CSE polarized (instant-off) potential,
  100 mV polarization shift, and the limiting critical potential.
* IR-drop: E_OFF - E_ON, a positive mV magnitude (ohmic error removed by
  instant-off measurement).
* Close-interval potential survey (CIPS) evaluation point-by-point.
* Potential attenuation along a coated pipeline (transmission-line model,
  Uhlig / Pearson / Morgan), giving the protected reach per drain point.

Sign convention: potentials are in mV and negative; a polarization "shift" is
reported as a positive number of mV in the cathodic (negative) direction.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, asdict, field

import numpy as np
import pandas as pd

from .data import REFERENCE_ELECTRODES_VS_SHE, STEEL_RESISTIVITY


# ---------------------------------------------------------------------------
# Reference electrode conversion
# ---------------------------------------------------------------------------
def convert_reference(potential_mV: float, from_ref: str, to_ref: str) -> float:
    """Convert a potential between reference electrodes (25 °C values)."""
    shes = REFERENCE_ELECTRODES_VS_SHE
    if from_ref not in shes or to_ref not in shes:
        raise KeyError("unknown reference electrode")
    e_she = potential_mV + shes[from_ref] * 1000.0
    return e_she - shes[to_ref] * 1000.0


# ---------------------------------------------------------------------------
# Criteria
# ---------------------------------------------------------------------------
@dataclass
class Criteria:
    """Resolved protection criteria, all in mV vs CSE."""
    protection_potential: float           # Ep: polarized potential must be <= Ep
    limiting_potential: float             # El: polarized potential must be >= El
    min_shift: float = 100.0              # alternative 100 mV criterion
    allow_100mV: bool = True
    basis: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return asdict(self)


def resolve_criteria(
    temperature_C: float = 20.0,
    soil_resistivity_ohm_m: float = 50.0,
    anaerobic_srb: bool = False,
    smys_MPa: float = 450.0,
    high_ph_scc_risk: bool = False,
    mixed_metals_or_interference: bool = False,
) -> Criteria:
    """Return the governing protection and limiting potentials.

    Rules (ISO 15589-1:2015 Table 1; NACE SP0169-2013 6.2):
    * Ep = -850 mV CSE for T < 40 °C, -950 mV at T > 60 °C, linear between.
    * Ep = -950 mV where sulfate-reducing bacteria / anaerobic conditions exist.
    * Ep relaxed to -750 mV (100 < ρ < 1000 Ω·m) or -650 mV (ρ ≥ 1000 Ω·m) in
      aerobic high-resistivity soils.
    * El = -1200 mV CSE for SMYS <= 550 MPa; -1100 mV for higher-strength steel
      (hydrogen embrittlement risk; ISO 15589-1 requires the limit be
      established for SMYS > 550 MPa - -1100 mV is used here as a screening value).
    * The 100 mV criterion is not applicable at high temperature, with SRB,
      with mixed metals / interference, or where high-pH SCC is possible.
    """
    basis: list[str] = []
    if temperature_C <= 40:
        ep = -850.0
        basis.append("Ep = -850 mV CSE (T ≤ 40 °C)")
    elif temperature_C >= 60:
        ep = -950.0
        basis.append("Ep = -950 mV CSE (T ≥ 60 °C)")
    else:
        ep = -850.0 - 100.0 * (temperature_C - 40.0) / 20.0
        basis.append(f"Ep = {ep:.0f} mV CSE (linear interpolation 40-60 °C)")

    if anaerobic_srb:
        ep = min(ep, -950.0)
        basis.append("Anaerobic / SRB conditions → Ep = -950 mV CSE")
    elif temperature_C <= 40 and soil_resistivity_ohm_m >= 1000:
        ep = -650.0
        basis.append("Aerobic soil, ρ ≥ 1000 Ω·m → Ep = -650 mV CSE")
    elif temperature_C <= 40 and soil_resistivity_ohm_m > 100:
        ep = -750.0
        basis.append("Aerobic soil, 100 < ρ < 1000 Ω·m → Ep = -750 mV CSE")

    if smys_MPa > 550:
        el = -1100.0
        basis.append("SMYS > 550 MPa → El = -1100 mV CSE (hydrogen-embrittlement screening limit)")
    else:
        el = -1200.0
        basis.append("El = -1200 mV CSE (overprotection / coating disbondment limit)")

    allow = not (temperature_C > 40 or anaerobic_srb or high_ph_scc_risk or mixed_metals_or_interference)
    if not allow:
        basis.append("100 mV polarization criterion NOT applicable under these conditions")
    return Criteria(protection_potential=ep, limiting_potential=el, allow_100mV=allow, basis=basis)


# ---------------------------------------------------------------------------
# Point and survey assessment
# ---------------------------------------------------------------------------
STATUS_PROTECTED = "Protected"
STATUS_PROTECTED_100 = "Protected (100 mV)"
STATUS_UNDER = "Under-protected"
STATUS_OVER = "Over-protected"
STATUS_NO_DATA = "No data"


def assess_point(on_mV: float | None, off_mV: float | None, native_mV: float | None,
                 criteria: Criteria) -> dict:
    """Assess one test point.  Returns IR drop, shift and status."""
    def ok(x):
        return x is not None and not (isinstance(x, float) and math.isnan(x))

    ir = off_mV - on_mV if ok(on_mV) and ok(off_mV) else float("nan")
    shift = native_mV - off_mV if ok(native_mV) and ok(off_mV) else float("nan")
    if not ok(off_mV):
        # ON-only data: cannot verify IR-free potential.
        status = STATUS_NO_DATA
        if ok(on_mV) and on_mV > criteria.protection_potential:
            status = STATUS_UNDER
    elif off_mV < criteria.limiting_potential:
        status = STATUS_OVER
    elif off_mV <= criteria.protection_potential:
        status = STATUS_PROTECTED
    elif criteria.allow_100mV and ok(shift) and shift >= criteria.min_shift:
        status = STATUS_PROTECTED_100
    else:
        status = STATUS_UNDER
    return {"ir_drop_mV": ir, "shift_mV": shift, "status": status}


REQUIRED_COLUMNS = ("chainage_km", "on_mV", "off_mV")


def assess_survey(df: pd.DataFrame, criteria: Criteria) -> pd.DataFrame:
    """Evaluate a CIPS / test-post survey.

    Required columns: ``chainage_km``, ``on_mV``, ``off_mV``.
    Optional: ``native_mV`` (static potential before CP) for the 100 mV check.
    """
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"survey is missing columns: {', '.join(missing)}")
    out = df.copy().sort_values("chainage_km").reset_index(drop=True)
    if "native_mV" not in out.columns:
        out["native_mV"] = np.nan
    rows = [assess_point(r.on_mV, r.off_mV, r.native_mV, criteria) for r in out.itertuples()]
    res = pd.DataFrame(rows)
    return pd.concat([out, res], axis=1)


def survey_summary(assessed: pd.DataFrame) -> dict:
    """Counts, percentages and the length of non-compliant pipe."""
    n = len(assessed)
    counts = assessed["status"].value_counts().to_dict()
    # length attributed to each point = half distance to neighbours
    ch = assessed["chainage_km"].to_numpy(dtype=float)
    if n > 1:
        edges = np.concatenate(([ch[0]], (ch[1:] + ch[:-1]) / 2, [ch[-1]]))
        seg = np.diff(edges)
    else:
        seg = np.zeros(n)
    bad = assessed["status"].isin([STATUS_UNDER, STATUS_OVER]).to_numpy()
    return {
        "points": n,
        "counts": counts,
        "compliance_pct": 100.0 * (1 - bad.mean()) if n else float("nan"),
        "noncompliant_length_km": float(seg[bad].sum()),
        "mean_ir_drop_mV": float(np.nanmean(assessed["ir_drop_mV"])) if n else float("nan"),
        "max_ir_drop_mV": float(np.nanmax(assessed["ir_drop_mV"])) if n else float("nan"),
    }


def ir_drop_from_current(current_density_A_m2: float, soil_resistivity_ohm_m: float,
                         distance_m: float, pipe_diameter_mm: float) -> float:
    """Approximate IR error (mV) for a reference electrode at distance x from a
    coating holiday treated as a cylindrical source: ΔV ≈ i·ρ·r·ln((r+x)/r)."""
    r = pipe_diameter_mm / 2000.0
    return 1000.0 * current_density_A_m2 * soil_resistivity_ohm_m * r * math.log((r + distance_m) / r)


# ---------------------------------------------------------------------------
# Attenuation (transmission-line model)
# ---------------------------------------------------------------------------
@dataclass
class Attenuation:
    Rs_ohm_per_m: float       # longitudinal (metallic) resistance per unit length
    Rl_ohm_m: float           # leakage (coating) resistance x unit length
    alpha_per_km: float       # attenuation constant
    Rk_ohm: float             # characteristic resistance
    max_reach_km: float       # protected length each side of drain point
    drain_current_A: float    # current needed at the drain point (both sides)
    reach_type: str

    def as_dict(self) -> dict:
        return asdict(self)


def attenuation(
    outer_diameter_mm: float,
    wall_mm: float,
    coating_resistance_ohm_m2: float,
    shift_at_drain_mV: float,
    min_shift_mV: float,
    finite_length: bool = False,
    steel_resistivity: float = STEEL_RESISTIVITY,
) -> Attenuation:
    """Attenuation of the potential shift along a uniformly coated pipe.

    Rs = ρ_steel / (π·t·(D − t)),  Rl = r_c / (π·D),
    α = √(Rs/Rl),  Rk = √(Rs·Rl).
    Infinite line:  ΔE(x) = ΔE0·e^(−αx)  →  x_max = ln(ΔE0/ΔEmin)/α,  I0 = 2ΔE0/Rk.
    Finite line with insulated far end (length L each side):
    ΔE(x) = ΔE0·cosh(α(L − x))/cosh(αL)  →  L_max = arccosh(ΔE0/ΔEmin)/α,
    I0 = 2·ΔE0·tanh(αL)/Rk.
    """
    D = outer_diameter_mm / 1000.0
    t = wall_mm / 1000.0
    if t >= D / 2:
        raise ValueError("wall thickness must be less than half the diameter")
    if shift_at_drain_mV <= min_shift_mV or min_shift_mV <= 0:
        raise ValueError("drain-point shift must exceed the minimum required shift (> 0)")
    Rs = steel_resistivity / (math.pi * t * (D - t))
    Rl = coating_resistance_ohm_m2 / (math.pi * D)
    alpha = math.sqrt(Rs / Rl)
    Rk = math.sqrt(Rs * Rl)
    ratio = shift_at_drain_mV / min_shift_mV
    E0 = shift_at_drain_mV / 1000.0
    if finite_length:
        L = math.acosh(ratio) / alpha
        I0 = 2 * E0 * math.tanh(alpha * L) / Rk
        kind = "finite line, insulated end"
    else:
        L = math.log(ratio) / alpha
        I0 = 2 * E0 / Rk
        kind = "infinite line"
    return Attenuation(Rs_ohm_per_m=Rs, Rl_ohm_m=Rl, alpha_per_km=alpha * 1000.0, Rk_ohm=Rk,
                       max_reach_km=L / 1000.0, drain_current_A=I0, reach_type=kind)


def attenuation_profile(att: Attenuation, shift_at_drain_mV: float, finite_length: bool,
                        n: int = 201) -> tuple[np.ndarray, np.ndarray]:
    """Shift vs distance (km) from the drain point, for plotting."""
    L_km = att.max_reach_km
    a = att.alpha_per_km
    if finite_length:
        x = np.linspace(0.0, L_km, n)
        shift = shift_at_drain_mV * np.cosh(a * (L_km - x)) / np.cosh(a * L_km)
    else:
        x = np.linspace(0.0, max(L_km * 1.3, 1e-6), n)
        shift = shift_at_drain_mV * np.exp(-a * x)
    return x, shift
