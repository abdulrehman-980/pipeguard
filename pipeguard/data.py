"""Reference data tables used by PIPEGUARD.

Every table carries the clause/table it was transcribed from. Values must be
checked against the licensed edition of the standard before being used for a
real design; they are reproduced here for academic use.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# DNV-RP-B401 (2010, amended 2011) Tables 10-1/10-2 = DNVGL-RP-B401 (2017)
# Tables A-1/A-2 (values identical; VERIFIED against both editions, see
# validation/DNV_VERIFICATION.md).
# Design current densities for bare steel exposed to seawater, A/m^2.
# Keyed by depth band, then climatic region -> (initial, mean, final).
# ---------------------------------------------------------------------------
DEPTH_BANDS = ("0-30 m", ">30-100 m", ">100-300 m", ">300 m")
CLIMATES = (
    "Tropical (>20 °C)",
    "Sub-tropical (12-20 °C)",
    "Temperate (7-12 °C)",
    "Arctic (<7 °C)",
)

DNV_CURRENT_DENSITY = {
    "0-30 m": {
        "Tropical (>20 °C)": (0.150, 0.070, 0.100),
        "Sub-tropical (12-20 °C)": (0.170, 0.080, 0.110),
        "Temperate (7-12 °C)": (0.200, 0.100, 0.130),
        "Arctic (<7 °C)": (0.250, 0.120, 0.170),
    },
    ">30-100 m": {
        "Tropical (>20 °C)": (0.120, 0.060, 0.080),
        "Sub-tropical (12-20 °C)": (0.140, 0.070, 0.090),
        "Temperate (7-12 °C)": (0.170, 0.080, 0.110),
        "Arctic (<7 °C)": (0.200, 0.100, 0.130),
    },
    ">100-300 m": {
        "Tropical (>20 °C)": (0.140, 0.070, 0.090),
        "Sub-tropical (12-20 °C)": (0.160, 0.080, 0.110),
        "Temperate (7-12 °C)": (0.190, 0.090, 0.140),
        "Arctic (<7 °C)": (0.220, 0.110, 0.170),
    },
    ">300 m": {
        "Tropical (>20 °C)": (0.180, 0.090, 0.130),
        "Sub-tropical (12-20 °C)": (0.200, 0.100, 0.150),
        "Temperate (7-12 °C)": (0.220, 0.110, 0.170),
        "Arctic (<7 °C)": (0.220, 0.110, 0.170),
    },
}

# DNV-RP-B401 6.3.8: bare steel buried in sediments, all phases, A/m^2
DNV_SEDIMENT_CURRENT_DENSITY = 0.020

# DNVGL-RP-B401 (2017) Table A-4 (= 2010 Table 10-4): coating breakdown
# constants (a, b) for fc = a + b*t.  VERIFIED against the 2017 edition.
DNV_COATING_CONSTANTS = {
    "Category I (epoxy, ≥20 µm)": {"0-30 m": (0.10, 0.10), ">30 m": (0.10, 0.05)},
    "Category II (marine paint, ≥250 µm)": {"0-30 m": (0.05, 0.025), ">30 m": (0.05, 0.015)},
    "Category III (marine paint, ≥350 µm)": {"0-30 m": (0.02, 0.012), ">30 m": (0.02, 0.008)},
}

# DNVGL-RP-B401 (2017) Table A-6: design electrochemical capacity (Ah/kg)
# and design closed-circuit potential (V vs Ag/AgCl/seawater). VERIFIED (2017).
ANODE_MATERIALS = {
    "Al-Zn-In (seawater)": (2000.0, -1.05),
    "Al-Zn-In (sediment)": (1500.0, -0.95),
    "Zinc (seawater)": (780.0, -1.00),
    "Zinc (sediment)": (700.0, -0.95),
}
# Typical alloy densities, kg/m^3
ANODE_DENSITY = {"Al": 2700.0, "Zn": 7130.0}

# DNVGL-RP-B401 (2017) Table A-8: anode utilisation factors. VERIFIED (2017).
UTILISATION_FACTORS = {
    "Long slender stand-off (L ≥ 4r)": 0.90,
    "Short slender stand-off (L < 4r)": 0.85,
    "Long flush-mounted (L ≥ 4·width)": 0.85,
    "Short flush-mounted / bracelet (half-shell)": 0.80,
}

# DNV-RP-B401 5.4.1 (2010, verified): design protective potential, carbon steel, V vs Ag/AgCl/seawater
DNV_DESIGN_PROTECTIVE_POTENTIAL = -0.80

# ---------------------------------------------------------------------------
# Reference electrode potentials vs SHE (V) at 25 °C.  Ag/AgCl/seawater is set
# so that -0.80 V Ag/AgCl/sw == -0.85 V CSE, the equivalence used in
# DNV-RP-B401 / ISO 15589-2.
# ---------------------------------------------------------------------------
REFERENCE_ELECTRODES_VS_SHE = {
    "CSE (Cu/CuSO4)": 0.316,
    "SCE (saturated calomel)": 0.241,
    "Ag/AgCl (sat. KCl)": 0.197,
    "Ag/AgCl (seawater)": 0.266,
    "Zn (seawater)": -0.784,
    "SHE": 0.0,
}

# ---------------------------------------------------------------------------
# Typical design inputs for onshore ICCP (literature ranges, NOT normative).
# Bare-steel current density in soil, mA/m^2 (e.g. Peabody's Control of
# Pipeline Corrosion, 2nd ed., Table 5-1 style ranges).
# ---------------------------------------------------------------------------
SOIL_BARE_CURRENT_DENSITY_mA = {
    "Dry, well-aerated soil": 10.0,
    "Average soil": 20.0,
    "Wet / poorly aerated soil": 30.0,
    "Highly aggressive (bacterial / acidic)": 50.0,
}

# ICCP anode consumption rates, kg/(A·year) - typical vendor/literature values
ICCP_ANODE_TYPES = {
    "High-silicon cast iron (HSCI)": 0.25,
    "Graphite": 0.40,
    "Mixed-metal oxide (MMO) tubular": 0.0006,
    "Scrap steel": 9.0,
}

# Specific coating resistance (Ω·m^2) - typical values for a new/aged coating
COATING_RESISTANCE = {
    "3LPE (new)": 1.0e6,
    "FBE (new)": 1.0e5,
    "Coal-tar / asphalt enamel (aged)": 1.0e4,
    "Poor / deteriorated coating": 1.0e3,
    "Bare steel": 1.0,
}

# Electrical resistivity of line-pipe steel, Ω·m (typical carbon steel)
STEEL_RESISTIVITY = 1.8e-7

# ---------------------------------------------------------------------------
# Faraday-law data (ASTM G102): equivalent weight (g/eq) and density (g/cm^3)
# ---------------------------------------------------------------------------
METALS = {
    "Carbon steel (Fe→Fe²⁺)": {"EW": 27.92, "rho": 7.87},
    "Zinc (Zn→Zn²⁺)": {"EW": 32.69, "rho": 7.13},
    "Aluminium (Al→Al³⁺)": {"EW": 8.99, "rho": 2.70},
    "Copper (Cu→Cu²⁺)": {"EW": 31.77, "rho": 8.96},
}

# API 5L PSL2 grades: (SMYS, SMTS) in MPa
API5L_GRADES = {
    "B": (245.0, 415.0),
    "X42": (290.0, 415.0),
    "X46": (320.0, 435.0),
    "X52": (360.0, 460.0),
    "X56": (390.0, 490.0),
    "X60": (415.0, 520.0),
    "X65": (450.0, 535.0),
    "X70": (485.0, 570.0),
    "X80": (555.0, 625.0),
}
