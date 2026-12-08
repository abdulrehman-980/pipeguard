"""Corrosion-rate tools that feed the remaining-life assessment.

* Faraday's law from corrosion current density (ASTM G102-89(2015))
* Stern-Geary corrosion current from linear polarization resistance
* Mass-loss coupons (ASTM G1-03(2017))
* Wall-loss rate from repeated in-line inspections or from pipe age
"""

from __future__ import annotations

import math

FARADAY = 96485.33212  # C/mol


def _pos(name: str, v: float) -> None:
    if v is None or not math.isfinite(v) or v <= 0:
        raise ValueError(f"{name} must be a positive number (got {v!r})")


def rate_from_icorr(icorr_uA_cm2: float, equivalent_weight: float, density_g_cm3: float) -> float:
    """ASTM G102 eq. (2): CR [mm/y] = K1 · icorr · EW / ρ, K1 = 3.27e-3 mm·g/(µA·cm·y)."""
    _pos("icorr", icorr_uA_cm2)
    _pos("equivalent_weight", equivalent_weight)
    _pos("density", density_g_cm3)
    return 3.27e-3 * icorr_uA_cm2 * equivalent_weight / density_g_cm3


def icorr_from_rate(rate_mm_y: float, equivalent_weight: float, density_g_cm3: float) -> float:
    """Inverse of :func:`rate_from_icorr`, µA/cm^2."""
    _pos("rate", rate_mm_y)
    return rate_mm_y * density_g_cm3 / (3.27e-3 * equivalent_weight)


def stern_geary_icorr(rp_ohm_cm2: float, beta_a_mV: float, beta_c_mV: float) -> float:
    """icorr = B / Rp with B = βa·βc / (2.303·(βa + βc)).  Returns µA/cm^2."""
    _pos("Rp", rp_ohm_cm2)
    _pos("beta_a", beta_a_mV)
    _pos("beta_c", beta_c_mV)
    B_V = (beta_a_mV * beta_c_mV) / (2.303 * (beta_a_mV + beta_c_mV)) / 1000.0
    return B_V / rp_ohm_cm2 * 1e6


def rate_from_mass_loss(mass_loss_g: float, area_cm2: float, hours: float, density_g_cm3: float) -> float:
    """ASTM G1 eq. (1): CR [mm/y] = K·W / (A·T·D), K = 8.76e4."""
    for n, v in (("mass_loss", mass_loss_g), ("area", area_cm2), ("hours", hours), ("density", density_g_cm3)):
        _pos(n, v)
    return 8.76e4 * mass_loss_g / (area_cm2 * hours * density_g_cm3)


def rate_from_inspections(depth1_mm: float, year1: float, depth2_mm: float, year2: float) -> float:
    """Linear growth rate between two inspections, mm/y."""
    if year2 <= year1:
        raise ValueError("second inspection must be later than the first")
    if depth1_mm < 0 or depth2_mm < 0:
        raise ValueError("depths must be non-negative")
    rate = (depth2_mm - depth1_mm) / (year2 - year1)
    if rate < 0:
        raise ValueError("negative growth: check sizing tolerance / defect matching")
    return rate


def rate_from_age(depth_mm: float, pipe_age_y: float, coating_life_y: float = 0.0) -> float:
    """Conservative 'full-life' rate: depth / (age − years of intact coating)."""
    exposure = pipe_age_y - coating_life_y
    _pos("exposure time", exposure)
    if depth_mm < 0:
        raise ValueError("depth must be non-negative")
    return depth_mm / exposure


def mpy_from_mm_y(rate_mm_y: float) -> float:
    """mm/y → mils per year."""
    return rate_mm_y / 0.0254


def severity_class(rate_mm_y: float) -> str:
    """NACE SP0775 qualitative categorisation of general corrosion rate."""
    if rate_mm_y < 0.025:
        return "Low"
    if rate_mm_y <= 0.12:
        return "Moderate"
    if rate_mm_y <= 0.25:
        return "High"
    return "Severe"
