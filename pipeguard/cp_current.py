"""Module 1 - Cathodic protection current requirement and system sizing.

Two design routes are provided:

* **Galvanic (sacrificial) anodes** for submerged pipelines, following the
  DNV-RP-B401 / DNV-RP-F103 / ISO 15589-2 calculation procedure:
  current demand -> anode mass -> anode resistance -> current output check
  -> number of anodes.
* **Impressed current (ICCP)** for buried onshore pipelines, following the
  ISO 15589-1 / NACE SP0169 design approach: current demand -> groundbed
  resistance (Dwight / Sunde) -> rectifier voltage and power -> anode life.

All inputs are SI: lengths in m (pipe diameter in mm), current in A,
resistivity in Ω·m, time in years.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, asdict, field

HOURS_PER_YEAR = 8760.0


def _check_positive(**kwargs: float) -> None:
    for name, value in kwargs.items():
        if value is None or not math.isfinite(value) or value <= 0:
            raise ValueError(f"{name} must be a positive number (got {value!r})")


# ---------------------------------------------------------------------------
# Geometry and coating breakdown
# ---------------------------------------------------------------------------
def pipe_surface_area(outer_diameter_mm: float, length_m: float) -> float:
    """External surface area of a pipe, m^2 (A = π·D·L)."""
    _check_positive(outer_diameter_mm=outer_diameter_mm, length_m=length_m)
    return math.pi * outer_diameter_mm / 1000.0 * length_m


def coating_breakdown(a: float, b: float, years: float) -> float:
    """Coating breakdown factor fc = a + b·t, capped at 1.0 (DNV-RP-B401 6.4.2)."""
    if a < 0 or b < 0 or years < 0:
        raise ValueError("a, b and t must be non-negative")
    return min(1.0, a + b * years)


# ---------------------------------------------------------------------------
# Current demand (DNV-RP-B401 section 7.4)
# ---------------------------------------------------------------------------
@dataclass
class CurrentDemand:
    area_m2: float
    design_life_y: float
    fc_initial: float
    fc_mean: float
    fc_final: float
    i_initial: float
    i_mean: float
    i_final: float
    I_initial: float
    I_mean: float
    I_final: float

    def as_dict(self) -> dict:
        return asdict(self)


def current_demand(
    area_m2: float,
    design_life_y: float,
    i_initial: float,
    i_mean: float,
    i_final: float,
    a: float,
    b: float,
) -> CurrentDemand:
    """Initial, mean and final current demand  Ic = Ac · fc · ic.

    fci = a, fcm = a + b·tf/2, fcf = a + b·tf  (DNV-RP-B401 6.4.3-6.4.5).
    Current densities are in A/m^2.
    """
    _check_positive(area_m2=area_m2, design_life_y=design_life_y,
                    i_initial=i_initial, i_mean=i_mean, i_final=i_final)
    fci = coating_breakdown(a, b, 0.0)
    fcm = coating_breakdown(a, b, design_life_y / 2.0)
    fcf = coating_breakdown(a, b, design_life_y)
    return CurrentDemand(
        area_m2=area_m2,
        design_life_y=design_life_y,
        fc_initial=fci, fc_mean=fcm, fc_final=fcf,
        i_initial=i_initial, i_mean=i_mean, i_final=i_final,
        I_initial=area_m2 * fci * i_initial,
        I_mean=area_m2 * fcm * i_mean,
        I_final=area_m2 * fcf * i_final,
    )


def demand_profile(area_m2: float, i_mean: float, a: float, b: float,
                   design_life_y: float, n: int = 101) -> tuple[list[float], list[float]]:
    """Year-by-year current demand curve I(t) = A·(a + b·t)·i, for plotting."""
    years = [design_life_y * k / (n - 1) for k in range(n)]
    return years, [area_m2 * coating_breakdown(a, b, t) * i_mean for t in years]


# ---------------------------------------------------------------------------
# Galvanic anodes (DNV-RP-B401 sections 7.6-7.10)
# ---------------------------------------------------------------------------
def anode_net_mass(I_mean: float, design_life_y: float, utilisation: float,
                   capacity_Ah_kg: float) -> float:
    """Total net anode mass  M = Icm · tf · 8760 / (u · ε)   [kg]."""
    _check_positive(I_mean=I_mean, design_life_y=design_life_y,
                    utilisation=utilisation, capacity_Ah_kg=capacity_Ah_kg)
    if utilisation > 1:
        raise ValueError("utilisation factor must be <= 1")
    return I_mean * design_life_y * HOURS_PER_YEAR / (utilisation * capacity_Ah_kg)


def r_long_slender(rho: float, length_m: float, radius_m: float) -> float:
    """Dwight's modified formula, long slender stand-off anode (L ≥ 4r):
    Ra = ρ/(2πL) · (ln(4L/r) − 1)."""
    _check_positive(rho=rho, length_m=length_m, radius_m=radius_m)
    return rho / (2 * math.pi * length_m) * (math.log(4 * length_m / radius_m) - 1)


def r_short_slender(rho: float, length_m: float, radius_m: float) -> float:
    """Short slender stand-off anode (L < 4r), DNV-RP-B401 Table 10-7 / A-7."""
    _check_positive(rho=rho, length_m=length_m, radius_m=radius_m)
    L, r = length_m, radius_m
    k = math.sqrt(1 + (r / (2 * L)) ** 2)
    return rho / (2 * math.pi * L) * (math.log(2 * L / r * (1 + k)) + r / (2 * L) - k)


def r_long_flush(rho: float, length_m: float, width_m: float) -> float:
    """Long flush-mounted anode: Ra = ρ / (2S), S = (L + w)/2."""
    _check_positive(rho=rho, length_m=length_m, width_m=width_m)
    return rho / (2 * (length_m + width_m) / 2)


def r_bracelet(rho: float, exposed_area_m2: float) -> float:
    """Bracelet / short flush anode (McCoy): Ra = 0.315 · ρ / √A."""
    _check_positive(rho=rho, exposed_area_m2=exposed_area_m2)
    return 0.315 * rho / math.sqrt(exposed_area_m2)


def anode_current_output(protective_potential_V: float, anode_potential_V: float,
                         resistance_ohm: float) -> float:
    """Ohm's law current output  Ia = (Ec − Ea) / Ra   [A]."""
    _check_positive(resistance_ohm=resistance_ohm)
    driving = protective_potential_V - anode_potential_V
    if driving <= 0:
        raise ValueError("anode must be more negative than the protective potential")
    return driving / resistance_ohm


@dataclass
class GalvanicDesign:
    demand: CurrentDemand
    total_net_mass_kg: float
    n_by_mass: int
    n_by_initial_current: int
    n_by_final_current: int
    n_anodes: int
    anode_R_initial: float
    anode_R_final: float
    Ia_initial: float
    Ia_final: float
    spacing_m: float | None
    installed_mass_kg: float
    governing: str
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        d = asdict(self)
        d["demand"] = self.demand.as_dict()
        return d


def galvanic_design(
    demand: CurrentDemand,
    net_mass_per_anode_kg: float,
    utilisation: float,
    capacity_Ah_kg: float,
    anode_potential_V: float,
    resistivity_ohm_m: float,
    anode_shape: str,
    dims: dict,
    protective_potential_V: float = -0.80,
    pipeline_length_m: float | None = None,
    alloy_density: float = 2700.0,
) -> GalvanicDesign:
    """Size a galvanic anode system to satisfy mass, initial and final current.

    ``anode_shape`` is one of ``"slender"``, ``"flush"``, ``"bracelet"``.
    ``dims`` holds ``length_m`` and ``radius_m`` (slender), ``length_m`` and
    ``width_m`` (flush), or ``exposed_area_m2`` (bracelet).

    End-of-life geometry (DNV-RP-B401 7.9.4): slender anodes lose 10 % length
    and their radius is recalculated from the remaining mass, m_f = m_i(1-u).
    Bracelets keep their exposed area (conservative-free, as in the RP).
    """
    _check_positive(net_mass_per_anode_kg=net_mass_per_anode_kg,
                    resistivity_ohm_m=resistivity_ohm_m)
    notes: list[str] = []
    M = anode_net_mass(demand.I_mean, demand.design_life_y, utilisation, capacity_Ah_kg)
    n_mass = math.ceil(M / net_mass_per_anode_kg)

    if anode_shape == "slender":
        L, r = dims["length_m"], dims["radius_m"]
        R_i = r_long_slender(resistivity_ohm_m, L, r) if L >= 4 * r else r_short_slender(resistivity_ohm_m, L, r)
        # final: 10 % length reduction, radius from remaining volume
        L_f = 0.9 * L
        m_f = net_mass_per_anode_kg * (1 - utilisation)
        r_f = math.sqrt(m_f / alloy_density / (math.pi * L_f)) if m_f > 0 else 0.5 * r
        r_f = max(r_f, 1e-3)
        R_f = r_long_slender(resistivity_ohm_m, L_f, r_f) if L_f >= 4 * r_f else r_short_slender(resistivity_ohm_m, L_f, r_f)
        notes.append("Slender anode: final resistance uses 10 % length loss and radius from remaining mass (RP-B401 7.9.4).")
    elif anode_shape == "flush":
        R_i = r_long_flush(resistivity_ohm_m, dims["length_m"], dims["width_m"])
        R_f = r_long_flush(resistivity_ohm_m, 0.9 * dims["length_m"], 0.9 * dims["width_m"])
        notes.append("Flush anode: final dimensions taken as 90 % of initial.")
    elif anode_shape == "bracelet":
        R_i = r_bracelet(resistivity_ohm_m, dims["exposed_area_m2"])
        R_f = R_i
        notes.append("Bracelet anode: exposed area assumed constant over life.")
    else:
        raise ValueError(f"unknown anode shape {anode_shape!r}")

    Ia_i = anode_current_output(protective_potential_V, anode_potential_V, R_i)
    Ia_f = anode_current_output(protective_potential_V, anode_potential_V, R_f)
    n_i = math.ceil(demand.I_initial / Ia_i)
    n_f = math.ceil(demand.I_final / Ia_f)
    n = max(n_mass, n_i, n_f, 1)
    governing = max(
        (("anode mass (mean current)", n_mass), ("initial current output", n_i),
         ("final current output", n_f)), key=lambda kv: kv[1])[0]
    spacing = pipeline_length_m / n if pipeline_length_m else None
    if spacing is not None and spacing > 300:
        notes.append("Anode spacing exceeds ~300 m; check attenuation (DNV-RP-F103 limits bracelet spacing).")
    return GalvanicDesign(
        demand=demand, total_net_mass_kg=M,
        n_by_mass=n_mass, n_by_initial_current=n_i, n_by_final_current=n_f, n_anodes=n,
        anode_R_initial=R_i, anode_R_final=R_f, Ia_initial=Ia_i, Ia_final=Ia_f,
        spacing_m=spacing, installed_mass_kg=n * net_mass_per_anode_kg,
        governing=governing, notes=notes,
    )


# ---------------------------------------------------------------------------
# Impressed current (ISO 15589-1, NACE SP0169)
# ---------------------------------------------------------------------------
def iccp_current_demand(area_m2: float, bare_current_density_mA_m2: float,
                        coating_breakdown_fraction: float, safety_factor: float = 1.25) -> float:
    """Design current  I = A · i_bare · fc · SF   [A]."""
    _check_positive(area_m2=area_m2, bare_current_density_mA_m2=bare_current_density_mA_m2,
                    safety_factor=safety_factor)
    if not 0 < coating_breakdown_fraction <= 1:
        raise ValueError("coating breakdown fraction must be in (0, 1]")
    return area_m2 * bare_current_density_mA_m2 / 1000.0 * coating_breakdown_fraction * safety_factor


def r_vertical_anode(rho: float, length_m: float, diameter_m: float) -> float:
    """Dwight (1936) single vertical rod:  R = ρ/(2πL)·[ln(8L/d) − 1]."""
    _check_positive(rho=rho, length_m=length_m, diameter_m=diameter_m)
    return rho / (2 * math.pi * length_m) * (math.log(8 * length_m / diameter_m) - 1)


def r_vertical_groundbed(rho: float, n: int, length_m: float, diameter_m: float,
                         spacing_m: float) -> float:
    """Sunde, N vertical anodes in a line:
    R = ρ/(2πNL)·[ln(8L/d) − 1 + (2L/S)·ln(0.656·N)]."""
    _check_positive(rho=rho, length_m=length_m, diameter_m=diameter_m, spacing_m=spacing_m)
    if n < 1:
        raise ValueError("n must be >= 1")
    if n == 1:
        return r_vertical_anode(rho, length_m, diameter_m)
    return rho / (2 * math.pi * n * length_m) * (
        math.log(8 * length_m / diameter_m) - 1 + (2 * length_m / spacing_m) * math.log(0.656 * n))


@dataclass
class ICCPDesign:
    I_design: float
    n_anodes: int
    R_groundbed: float
    R_pipe_to_earth: float
    R_cable: float
    R_total: float
    V_rectifier: float
    P_dc_W: float
    rectifier_V_rating: float
    rectifier_A_rating: float
    anode_life_y: float
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return asdict(self)


_STANDARD_V = (12, 24, 36, 48, 60, 80, 100)
_STANDARD_A = (5, 10, 15, 20, 30, 40, 50, 75, 100)


def iccp_design(
    I_design: float,
    soil_resistivity: float,
    anode_length_m: float,
    anode_diameter_m: float,
    anode_spacing_m: float,
    max_current_per_anode_A: float,
    anode_mass_kg: float,
    consumption_kg_per_Ay: float,
    utilisation: float,
    area_m2: float,
    coating_resistance_ohm_m2: float,
    cable_resistance_ohm: float = 0.05,
    back_emf_V: float = 2.0,
    margin: float = 1.3,
) -> ICCPDesign:
    """Size an ICCP groundbed and transformer-rectifier."""
    _check_positive(I_design=I_design, max_current_per_anode_A=max_current_per_anode_A,
                    anode_mass_kg=anode_mass_kg, area_m2=area_m2,
                    coating_resistance_ohm_m2=coating_resistance_ohm_m2)
    notes: list[str] = []
    n = max(1, math.ceil(I_design / max_current_per_anode_A))
    # Add anodes until groundbed resistance <= 1 Ω (common design target) or n hits 50
    R_gb = r_vertical_groundbed(soil_resistivity, n, anode_length_m, anode_diameter_m, anode_spacing_m)
    while R_gb > 1.0 and n < 50:
        n += 1
        R_gb = r_vertical_groundbed(soil_resistivity, n, anode_length_m, anode_diameter_m, anode_spacing_m)
    if R_gb > 1.0:
        notes.append("Groundbed resistance still > 1 Ω with 50 anodes - consider deep-well groundbed or backfill.")
    R_pe = coating_resistance_ohm_m2 / area_m2
    R_tot = R_gb + R_pe + cable_resistance_ohm
    V = I_design * R_tot + back_emf_V
    P = V * I_design
    V_rating = next((v for v in _STANDARD_V if v >= V * margin), math.ceil(V * margin))
    A_rating = next((a for a in _STANDARD_A if a >= I_design * margin), math.ceil(I_design * margin))
    if consumption_kg_per_Ay > 0:
        life = n * anode_mass_kg * utilisation / (consumption_kg_per_Ay * I_design)
    else:
        life = float("inf")
    return ICCPDesign(I_design=I_design, n_anodes=n, R_groundbed=R_gb, R_pipe_to_earth=R_pe,
                      R_cable=cable_resistance_ohm, R_total=R_tot, V_rectifier=V, P_dc_W=P,
                      rectifier_V_rating=V_rating, rectifier_A_rating=A_rating,
                      anode_life_y=life, notes=notes)
