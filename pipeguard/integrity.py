"""Module 3 - Corroded-pipe strength and remaining-life screening.

Methods (all for a single, isolated, longitudinally oriented metal-loss
defect in a pressurised pipe under internal pressure only):

* ASME B31G original (Level 1) - parabolic area, 2/3·d·L, Folias M = √(1+0.8z)
* ASME B31G modified (Level 1, "0.85dL", Kiefner & Vieth 1989)
* DNV-RP-F101 Part B (allowable-stress approach, single defect)
* ASME B31G-1991 Part 4 safe-pressure form P' (used to reproduce the
  worked examples printed in the 1991 standard)

Units: diameter, wall, depth and length in mm; stresses and pressures in MPa.
z = L² / (D·t) is the dimensionless defect length.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, asdict, field

import numpy as np

METHODS = ("B31G original", "B31G modified", "DNV-RP-F101")
MPA_PER_PSI = 0.006894757
MM_PER_IN = 25.4


def _validate(D: float, t: float, d: float, L: float) -> None:
    for name, v in (("D", D), ("t", t), ("L", L)):
        if v is None or not math.isfinite(v) or v <= 0:
            raise ValueError(f"{name} must be positive (got {v!r})")
    if d < 0 or not math.isfinite(d):
        raise ValueError("defect depth must be non-negative")
    if d >= t:
        raise ValueError("defect depth must be less than the wall thickness")
    if t >= D / 2:
        raise ValueError("wall thickness must be less than half the diameter")


def z_param(D: float, t: float, L: float) -> float:
    return L * L / (D * t)


def folias_original(z: float) -> float:
    """B31G original bulging factor M = √(1 + 0.8z)."""
    return math.sqrt(1.0 + 0.8 * z)


def folias_modified(z: float) -> float:
    """Modified B31G three-term Folias factor."""
    if z <= 50.0:
        return math.sqrt(1.0 + 0.6275 * z - 0.003375 * z * z)
    return 0.032 * z + 3.3


def barlow_pressure(D: float, t: float, stress: float) -> float:
    """Barlow hoop-stress pressure P = 2·S·t/D."""
    return 2.0 * stress * t / D


def design_pressure(D: float, t: float, smys: float, design_factor: float = 0.72,
                    temperature_factor: float = 1.0) -> float:
    """ASME B31.4/B31.8 design pressure P = 2·SMYS·F·T·t/D."""
    return barlow_pressure(D, t, smys) * design_factor * temperature_factor


# ---------------------------------------------------------------------------
# Failure pressures
# ---------------------------------------------------------------------------
def b31g_original_pf(D: float, t: float, d: float, L: float, smys: float,
                     smts: float | None = None) -> float:
    """ASME B31G-2012 Level 1 original method, failure pressure (MPa).

    Sflow = 1.1·SMYS (≤ SMTS).  For z ≤ 20 the parabolic profile is used:
    Sf = Sflow·[1 − (2/3)(d/t)] / [1 − (2/3)(d/t)/M]; for z > 20 the
    rectangular profile Sf = Sflow·(1 − d/t).
    """
    _validate(D, t, d, L)
    sflow = 1.1 * smys
    if smts:
        sflow = min(sflow, smts)
    z = z_param(D, t, L)
    dt = d / t
    if z <= 20.0:
        M = folias_original(z)
        sf = sflow * (1 - 2.0 / 3.0 * dt) / (1 - 2.0 / 3.0 * dt / M)
    else:
        sf = sflow * (1 - dt)
    return barlow_pressure(D, t, sf)


def flow_stress(smys: float, smts: float | None, rule: str = "SMYS+69") -> float:
    """Flow-stress definitions permitted by ASME B31G-2012 for modified B31G."""
    if rule == "SMYS+69":
        s = smys + 68.95
    elif rule == "1.1SMYS":
        s = 1.1 * smys
    elif rule == "(SMYS+SMTS)/2":
        if not smts:
            raise ValueError("SMTS required for (SMYS+SMTS)/2 flow stress")
        s = 0.5 * (smys + smts)
    else:
        raise ValueError(f"unknown flow stress rule {rule!r}")
    if smts:
        s = min(s, smts)
    return s


def b31g_modified_pf(D: float, t: float, d: float, L: float, smys: float,
                     smts: float | None = None, flow_rule: str = "SMYS+69") -> float:
    """Modified B31G (0.85dL) failure pressure, MPa.

    Sf = Sflow·[1 − 0.85(d/t)] / [1 − 0.85(d/t)/M].
    """
    _validate(D, t, d, L)
    sflow = flow_stress(smys, smts, flow_rule)
    M = folias_modified(z_param(D, t, L))
    dt = d / t
    sf = sflow * (1 - 0.85 * dt) / (1 - 0.85 * dt / M)
    return barlow_pressure(D, t, sf)


def dnv_f101_pf(D: float, t: float, d: float, L: float, smts: float) -> float:
    """DNV-RP-F101 Part B single longitudinal defect capacity, MPa.

    Pf = 2·t·SMTS/(D − t) · (1 − d/t) / (1 − (d/t)/Q),
    Q = √(1 + 0.31·(L/√(D·t))²).
    """
    _validate(D, t, d, L)
    if not smts or smts <= 0:
        raise ValueError("SMTS required for DNV-RP-F101")
    Q = math.sqrt(1 + 0.31 * (L / math.sqrt(D * t)) ** 2)
    dt = d / t
    return 2 * t * smts / (D - t) * (1 - dt) / (1 - dt / Q)


def failure_pressure(method: str, D: float, t: float, d: float, L: float,
                     smys: float, smts: float | None = None, flow_rule: str = "SMYS+69") -> float:
    if method == "B31G original":
        return b31g_original_pf(D, t, d, L, smys, smts)
    if method == "B31G modified":
        return b31g_modified_pf(D, t, d, L, smys, smts, flow_rule)
    if method == "DNV-RP-F101":
        return dnv_f101_pf(D, t, d, L, smts)
    raise ValueError(f"unknown method {method!r}")


# ---------------------------------------------------------------------------
# ASME B31G-1991 Part 4 (reproduces the printed worked examples)
# ---------------------------------------------------------------------------
def b31g_1991(D: float, t: float, d: float, L: float, smys: float,
              design_factor: float, temperature_factor: float = 1.0,
              maop: float | None = None) -> dict:
    """ASME B31G-1991 Part 4 safe maximum pressure P'.

    A = 0.893·L/√(D·t);  P = 2·S·F·T·t/D (or MAOP if greater).
    A ≤ 4: P' = 1.1·P·[1 − (2/3)(d/t)] / [1 − (2/3)(d/t)/√(A² + 1)]
    A > 4: P' = 1.1·P·(1 − d/t)
    P' is not allowed to exceed P.  Units: any consistent set.
    """
    _validate(D, t, d, L)
    A = 0.893 * L / math.sqrt(D * t)
    P = design_pressure(D, t, smys, design_factor, temperature_factor)
    if maop is not None:
        P = max(P, maop)
    dt = d / t
    if A <= 4.0:
        Pp = 1.1 * P * (1 - 2.0 / 3.0 * dt) / (1 - 2.0 / 3.0 * dt / math.sqrt(A * A + 1))
    else:
        Pp = 1.1 * P * (1 - dt)
    Pp = min(Pp, P)
    return {"A": A, "P": P, "P_safe": Pp, "d_over_t": dt,
            "replace": dt > 0.8, "no_restriction": dt <= 0.1}


# ---------------------------------------------------------------------------
# Defect assessment
# ---------------------------------------------------------------------------
@dataclass
class DefectResult:
    method: str
    Pf: float
    P_safe: float
    ERF: float
    d_over_t: float
    z: float
    acceptable: bool
    messages: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return asdict(self)


def assess_defect(method: str, D: float, t: float, d: float, L: float, smys: float,
                  smts: float | None, maop: float, safety_factor: float = 1.39,
                  flow_rule: str = "SMYS+69") -> DefectResult:
    """Failure pressure, safe pressure (Pf/SF) and ERF = MAOP / P_safe."""
    if safety_factor < 1:
        raise ValueError("safety factor must be >= 1")
    if maop <= 0:
        raise ValueError("MAOP must be positive")
    pf = failure_pressure(method, D, t, d, L, smys, smts, flow_rule)
    ps = pf / safety_factor
    erf = maop / ps
    dt = d / t
    msgs: list[str] = []
    ok = erf <= 1.0
    if dt > 0.8:
        ok = False
        msgs.append("d/t > 0.8: outside method validity - repair or replace (ASME B31G 1.2).")
    if dt <= 0.1:
        msgs.append("d/t ≤ 0.1: defect may be left in service without restriction (ASME B31G).")
    if method == "DNV-RP-F101" and dt > 0.85:
        msgs.append("DNV-RP-F101 is limited to d/t ≤ 0.85.")
    if not ok and dt <= 0.8:
        msgs.append(f"ERF = {erf:.2f} > 1: de-rate to {ps:.2f} MPa or repair.")
    return DefectResult(method=method, Pf=pf, P_safe=ps, ERF=erf, d_over_t=dt,
                        z=z_param(D, t, L), acceptable=ok, messages=msgs)


# ---------------------------------------------------------------------------
# Remaining life
# ---------------------------------------------------------------------------
@dataclass
class RemainingLife:
    method: str
    years: float              # time until P_safe = MAOP or d/t = 0.8 (inf if none within horizon)
    limited_by: str
    reinspection_y: float     # half-life rule
    t_series: list[float]
    P_safe_series: list[float]
    depth_series: list[float]
    length_series: list[float]

    def as_dict(self) -> dict:
        return asdict(self)


def _psafe_at(T: float, method, D, t, d0, L0, smys, smts, sf, cr_d, cr_L, flow_rule):
    d = min(d0 + cr_d * T, 0.999 * t)
    L = L0 + cr_L * T
    return failure_pressure(method, D, t, d, L, smys, smts, flow_rule) / sf, d, L


def remaining_life(method: str, D: float, t: float, d0: float, L0: float, smys: float,
                   smts: float | None, maop: float, depth_rate_mm_y: float,
                   length_rate_mm_y: float = 0.0, safety_factor: float = 1.39,
                   flow_rule: str = "SMYS+69", horizon_y: float = 100.0,
                   depth_limit: float = 0.8, n: int = 201) -> RemainingLife:
    """Years until the defect becomes unacceptable under linear growth.

    The end of life is the first of: P_safe(T) = MAOP, or d(T)/t = depth_limit.
    Solved by bisection (P_safe is monotonically decreasing in T).
    """
    _validate(D, t, d0, L0)
    if depth_rate_mm_y < 0 or length_rate_mm_y < 0:
        raise ValueError("growth rates must be non-negative")
    args = (method, D, t, d0, L0, smys, smts, safety_factor, depth_rate_mm_y, length_rate_mm_y, flow_rule)

    def g(T):  # positive while acceptable
        ps, d, _ = _psafe_at(T, *args)
        return min(ps - maop, (depth_limit * t - d) * 1e3 / t)

    if g(0.0) <= 0:
        years, limit = 0.0, "already unacceptable"
    elif g(horizon_y) > 0:
        years, limit = math.inf, f"acceptable beyond {horizon_y:.0f}-year horizon"
    else:
        lo, hi = 0.0, horizon_y
        for _ in range(80):
            mid = 0.5 * (lo + hi)
            if g(mid) > 0:
                lo = mid
            else:
                hi = mid
        years = 0.5 * (lo + hi)
        ps, d, _ = _psafe_at(years, *args)
        p_margin = (ps - maop) / maop
        d_margin = (depth_limit * t - d) / t
        limit = (f"depth limit d/t = {depth_limit:.2f}" if d_margin < p_margin
                 else "safe pressure falls to MAOP")

    T_end = years * 1.25 if math.isfinite(years) and years > 0 else horizon_y
    T_end = min(max(T_end, 1.0), horizon_y)
    ts = np.linspace(0.0, T_end, n)
    pts = [_psafe_at(T, *args) for T in ts]
    return RemainingLife(
        method=method, years=years, limited_by=limit,
        reinspection_y=years / 2 if math.isfinite(years) else horizon_y / 2,
        t_series=ts.tolist(), P_safe_series=[p[0] for p in pts],
        depth_series=[p[1] for p in pts], length_series=[p[2] for p in pts],
    )


def acceptance_curve(method: str, D: float, t: float, smys: float, smts: float | None,
                     maop: float, safety_factor: float = 1.39, flow_rule: str = "SMYS+69",
                     L_max_mm: float | None = None, n: int = 120) -> tuple[np.ndarray, np.ndarray]:
    """Critical d/t versus defect length L for P_safe = MAOP (capped at 0.8).

    Defects below the curve are acceptable at MAOP.
    """
    if L_max_mm is None:
        L_max_mm = 6 * math.sqrt(D * t) * 3
    Ls = np.linspace(1.0, L_max_mm, n)
    out = []
    for L in Ls:
        def h(dt):
            return failure_pressure(method, D, t, dt * t, L, smys, smts, flow_rule) / safety_factor - maop
        if h(0.0) <= 0:
            out.append(0.0)
            continue
        if h(0.8) > 0:
            out.append(0.8)
            continue
        lo, hi = 0.0, 0.8
        for _ in range(50):
            mid = 0.5 * (lo + hi)
            if h(mid) > 0:
                lo = mid
            else:
                hi = mid
        out.append(0.5 * (lo + hi))
    return Ls, np.array(out)
