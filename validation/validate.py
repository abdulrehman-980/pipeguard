"""Re-run every validation case and print a Markdown table.

    python validation/validate.py
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeguard import cp_current as C, cp_potential as P, corrosion as K, integrity as I  # noqa: E402

rows = []


def case(source, quantity, published, computed, tol_pct):
    dev = 100 * (computed - published) / published
    rows.append((source, quantity, published, computed, dev, abs(dev) <= tol_pct))


# ASME B31G-1991 Part 4 worked examples (psi)
for n, D, t, S, F, d, L, pub in [
    (1, 30.0, 0.438, 52000, 0.72, 0.100, 7.5, 1093), (2, 20.0, 0.250, 35000, 0.50, 0.180, 10.0, 284),
    (3, 24.0, 0.432, 52000, 0.72, 0.130, 30.0, 1037), (4, 24.0, 0.432, 52000, 0.72, 0.300, 30.0, 453),
    (5, 24.0, 0.281, 52000, 0.72, 0.080, 15.0, 690), (6, 36.0, 0.500, 52000, 0.72, 0.410, 100.0, 206),
    (7, 12.625, 0.500, 35000, 0.40, 0.035, 3.0, 1109)]:
    case(f"ASME B31G-1991 Ex. {n}", "P' (psi)", pub, I.b31g_1991(D, t, d, L, S, F)["P_safe"], 0.5)

# ASTM G102 - 1 µA/cm² on iron = 11.6 µm/y (Table/Note in G102)
case("ASTM G102 (Fe, 1 µA/cm²)", "CR (mm/y)", 0.0116, K.rate_from_icorr(1, 27.92, 7.87), 1.0)
# DNV-RP-B401 equivalence: -0.80 V Ag/AgCl/seawater ≡ -0.85 V CSE
case("DNV-RP-B401 5.4.1 / NACE SP0169", "-800 Ag/AgCl → CSE (mV)", -850,
     P.convert_reference(-800, "Ag/AgCl (seawater)", "CSE (Cu/CuSO4)"), 0.1)
# Independent hand calculations (see VALIDATION.md)
case("Hand calc H1 - modified B31G", "Pf (MPa)", 12.070, I.b31g_modified_pf(508, 9.5, 4, 200, 360), 0.1)
case("Hand calc H2 - DNV-RP-F101", "Pf (MPa)", 13.061, I.dnv_f101_pf(508, 9.5, 4, 200, 460), 0.1)
case("Hand calc H3 - anode mass", "M (kg)", 1916.25, C.anode_net_mass(17.5, 20, 0.8, 2000), 0.01)
case("Hand calc H4 - Dwight slender", "Ra (Ω)", 0.08074, C.r_long_slender(0.3, 2.0, 0.1), 0.1)
case("Hand calc H5 - Sunde 10 anodes", "R (Ω)", 1.0886, C.r_vertical_groundbed(30, 10, 2.1, 0.25, 5), 0.1)

if __name__ == "__main__":
    print("| Case | Quantity | Reference | PIPEGUARD | Deviation | Pass |")
    print("|---|---|---|---|---|---|")
    for s, q, p, c, dv, ok in rows:
        print(f"| {s} | {q} | {p:g} | {c:.4g} | {dv:+.2f} % | {'✅' if ok else '❌'} |")
    sys.exit(0 if all(r[-1] for r in rows) else 1)
