# PIPEGUARD - Validation record

Run `python validation/validate.py` to regenerate the table below, and
`python -m pytest` for the full test-suite (95 tests: formula checks,
boundary values, invalid inputs and an app smoke test of every page).

## 1. Published worked examples

### ASME B31G-1991, Part 4 (safe pressure P')

The 1991 edition prints seven worked examples. PIPEGUARD's `integrity.b31g_1991`
reproduces every printed P' within 0.25 % (the published values are rounded to 1 psi).

| Ex. | D (in) | t (in) | SMYS (psi) | F | d (in) | L (in) | A | P' published | P' PIPEGUARD | Δ |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 30 | 0.438 | 52 000 | 0.72 | 0.100 | 7.5 | 1.848 | 1093 | 1093 | +0.02 % |
| 2 | 20 | 0.250 | 35 000 | 0.50 | 0.180 | 10 | 3.994 | 284 | 283.3 | −0.25 % |
| 3 | 24 | 0.432 | 52 000 | 0.72 | 0.130 | 30 | 8.320 | 1037 | 1036 | −0.05 % |
| 4 | 24 | 0.432 | 52 000 | 0.72 | 0.300 | 30 | 8.320 | 453 | 453 | +0.01 % |
| 5 | 24 | 0.281 | 52 000 | 0.72 | 0.080 | 15 | 5.158 | 690 | 689.8 | −0.02 % |
| 6 | 36 | 0.500 | 52 000 | 0.72 | 0.410 | 100 | 21.05 | 206 | 205.9 | −0.04 % |
| 7 | 12.625 | 0.500 | 35 000 | 0.40 | 0.035 | 3 | 1.066 | 1109 | 1109 | −0.01 % |

Ex. 6 is correctly flagged "replace" (d/t = 0.82 > 0.8) and Ex. 7
"no restriction" (d/t = 0.07 ≤ 0.1).

Source: ASME B31G-1991, *Manual for Determining the Remaining Strength of
Corroded Pipelines*, Part 4 (public copy: law.resource.org/pub/us/cfr/ibr/002/asme.b31g.1991.pdf).
The printed A for Ex. 5 reads 3.158 in the scanned copy; 0.893·15/√(24·0.281) = 5.158,
and the printed P' = 690 psi is only consistent with A > 4, so the scan is an OCR error.

### Other published reference values

| Check | Reference | PIPEGUARD |
|---|---|---|
| ASTM G102: 1 µA/cm² on iron | 11.6 µm/y | 0.0116 mm/y |
| DNV-RP-B401 / NACE: −0.80 V Ag/AgCl(sw) ≡ −0.85 V CSE | −850 mV | −850 mV |

## 2. Independent hand calculations

Pipe for H1-H2: D = 508 mm (20 in), t = 9.5 mm, X52 (SMYS 360 MPa, SMTS 460 MPa),
defect d = 4 mm, L = 200 mm.

**H1 - Modified B31G.** z = L²/(Dt) = 40 000/4826 = 8.2884;
M = √(1 + 0.6275·8.2884 − 0.003375·8.2884²) = 2.4432;
S_flow = 360 + 68.95 = 428.95 MPa; d/t = 0.42105;
S_f = 428.95·(1 − 0.85·0.42105)/(1 − 0.85·0.42105/2.4432) = 322.7 MPa;
P_f = 2·322.7·9.5/508 = **12.07 MPa**.

**H2 - DNV-RP-F101 Part B.** Q = √(1 + 0.31·(200/√4826)²) = 1.8893;
P_f = 2·9.5·460/(508 − 9.5)·(1 − 0.42105)/(1 − 0.42105/1.8893) = **13.06 MPa**.

**H3 - Anode mass (DNV-RP-B401 eq. 7.7.1).** I_cm = 17.5 A, t_f = 20 y, u = 0.8,
ε = 2000 A·h/kg: M = 17.5·20·8760/(0.8·2000) = **1916.25 kg**.

**H4 - Dwight, long slender anode.** ρ = 0.30 Ω·m, L = 2.0 m, r = 0.10 m:
R = 0.30/(2π·2)·(ln 80 − 1) = **0.0807 Ω**.

**H5 - Sunde, 10 vertical anodes in line.** ρ = 30 Ω·m, L = 2.1 m, d = 0.25 m, S = 5 m:
R = 30/(2π·10·2.1)·[ln(8·2.1/0.25) − 1 + (2·2.1/5)·ln(0.656·10)] = **1.089 Ω**.

## 3. Behavioural / boundary tests (pytest)

* Failure pressure strictly decreases with depth and (non-strictly) with length for all methods.
* Zero-depth defect returns the intact-pipe Barlow pressure at flow stress.
* Remaining-life root: P_safe at the computed end-of-life equals MAOP to 1e-4.
* Depth-limited life: (0.8·10 − 2)/0.5 = 12.0 y reproduced exactly.
* Folias factor continuity at z = 50 (modified B31G) within 0.05.
* ISO 15589-1 criteria table: T, soil resistivity, SRB and SMYS branches.
* Survey classification incl. the exact −850 mV boundary and ON-only data.
* Attenuation: shift at computed reach equals the required minimum shift.
* Invalid inputs (negative, NaN, d ≥ t, t ≥ D/2, wrong inspection order) raise `ValueError`.

## 4. Probabilistic module (Monte Carlo) checks

* Vectorised burst models equal the scalar module-4 functions to 1e-12 for 50 random defects (all 3 methods).
* With every COV set to zero, all samples fail at the same time, which equals the deterministic
  remaining life with SF = 1 (to 1e-6), and the PoF curve becomes a step at that time.
* Zero-variance leak case: T = (0.8·9.5 − 3)/0.2 = 23.0 y reproduced exactly.
* PoF curves are monotone, bounded in [0, 1], and total ≥ max(burst, leak).
* Same seed gives identical results; two independent 40 000-sample runs agree within 4 standard errors.
* β = −Φ⁻¹(PoF) round-trips; a larger growth-rate COV gives an earlier time to PoF = 1e-3.
* ILI tolerance conversion: ±δ at 80 % confidence → σ = δ/1.2816.

## 5. Known limitations

* Standards' tables are transcribed for teaching. Check them against the licensed edition.
* The pipeline-coating breakdown constants (a, b) are user inputs. Take them from
  DNV-RP-F103 / ISO 15589-2 for the actual line-pipe and field-joint coatings.
* Level-1 methods only: no interacting defects, RSTRENG effective area, or combined loads.
* Linear defect growth; no probabilistic (reliability-based) assessment yet.

## 6. DNV-RP-B401 data verification (release 1.0.0)

The design tables in `pipeguard/data.py` were re-checked against public copies of
DNV-RP-B401 (2010) and DNVGL-RP-B401 (2017). Corrections made: Al-Zn-In (sediment)
1500 A·h/kg / −0.95 V, Zinc (seawater) 780 A·h/kg / −1.00 V, Zinc (sediment)
700 A·h/kg / −0.95 V, and the non-standard "segmented bracelet 0.75" utilisation
factor removed. Full table and open flags: `DNV_VERIFICATION.md`.
