# PIPEGUARD

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://share.streamlit.io/deploy?repository=abdulrehman-980/pipeguard&branch=main&mainModule=app/streamlit_app.py)

**Pipeline cathodic-protection design, CP potential assessment and corroded-pipe remaining-life screening**

PIPEGUARD is a Python engineering application with an interactive Streamlit
interface. It connects three questions a pipeline integrity engineer asks:

1. **How much protective current does the pipeline need, and what anodes or rectifier supply it?**
2. **Is the pipeline actually protected along its whole length?**
3. **If corrosion has already started, how long until a defect becomes unsafe, and how sure are we?**

It brings together corrosion electrochemistry (Faraday's law, polarization,
protection criteria), the metallurgy of line-pipe steels (API 5L grades, flow
stress, hydrogen-embrittlement limits) and fracture-mechanics-based strength
assessment (Folias bulging factor, B31G family).

> **Release 1.0.0** – final course deliverable: app, 95 tests, validation, PDF reports,
> project report + user guide and demo deck (`docs/`).

> **Note:** Academic screening tool. Data from standards is transcribed for teaching
> and must be verified against the licensed edition before real use.

---

## Quick start

**New to Python? Read [`HOW_TO_RUN.md`](HOW_TO_RUN.md)** (also as PDF): install Python 3.12,
then just double-click **`START_PIPEGUARD.bat`** on Windows, or run `bash start_pipeguard.sh`
on macOS/Linux. The script creates a private `.venv`, installs everything the first time and
opens the app. `RUN_TESTS.bat` (or `bash start_pipeguard.sh test`) runs the tests + validation.

Manual setup:

```bash
pip install -r requirements.txt
streamlit run app/streamlit_app.py      # opens http://localhost:8501
python -m pytest                        # 95 tests
python validation/validate.py           # validation table (exit code 0 = all pass)
```

Python ≥ 3.10. Saved runs go to `~/.pipeguard/history.db` (SQLite). Set the
`PIPEGUARD_DB` environment variable to change where they are stored.

## Run it online (Streamlit Community Cloud)

The app deploys as-is on [share.streamlit.io](https://share.streamlit.io):
repository `abdulrehman-980/pipeguard`, branch `main`, main file
`app/streamlit_app.py`, Python 3.12. All dependencies are in `requirements.txt`.
Run history is stored in SQLite under the app's home folder, so on the cloud it
resets whenever the app restarts.

## Modules

| # | Module | What it calculates | Basis |
|---|---|---|---|
| 1 | **CP current requirement** | Surface area; coating breakdown fc = a + b·t; initial / mean / final current demand; **galvanic** anode mass, resistance (Dwight, McCoy, flush), output and count governed by mass or current; **ICCP** current, groundbed resistance (Dwight / Sunde), rectifier V-A-W rating, anode life | DNV-RP-B401 (2010/2011), DNV-RP-F103, ISO 15589-1, ISO 15589-2 |
| 2 | **CP potential assessment** | Site-specific protection potential Ep and limiting potential El; point-by-point CIPS assessment (instant-OFF ≤ Ep, 100 mV shift, overprotection); IR drop; compliance % and non-compliant length; **attenuation** model (α = √(Rs/Rl)) giving protected reach per drain point; reference-electrode conversion | NACE SP0169-2013, ISO 15589-1:2015 Table 1 |
| 3 | **Corrosion rate** | Rate from repeated ILI, icorr (Faraday) or LPR (Stern-Geary), mass-loss coupons, or pipe age; NACE severity category; feeds module 4 | ASTM G102, ASTM G1, NACE SP0775 |
| 4 | **Remaining-life screening** | Failure pressure, safe pressure, ERF; **remaining life** under linear depth/length growth; re-inspection interval (half-life); acceptance curves d/t vs L at MAOP | ASME B31G-2012 (original & modified/0.85dL), DNV-RP-F101 Part B |
| 5 | **Probabilistic remaining life** | Monte Carlo on ILI sizing error, growth rate, strength, wall, pressure and model error; burst and leak limit states solved exactly per sample; cumulative PoF vs time with ±2 SE band; reliability index β; time to target PoF; Spearman sensitivity of failure time to each input | CSA Z662 Annex O-style reliability-based assessment; Caleyo et al. (2002) |
| V | **Validation** | Reproduces the 7 worked examples of ASME B31G-1991 (all within 0.25 %) | see `validation/VALIDATION.md` |
| H | **Run history** | Save, review, export (JSON/CSV) and delete runs | sqlite3 |
| R | **PDF reports** | One-click engineering report (inputs, results, charts, basis) on every module | ReportLab + matplotlib |

## Key equations

**Current demand** (DNV-RP-B401 §7.4): I_c = A_c · f_c · i_c, with
f_ci = a, f_cm = a + b·t_f/2, f_cf = a + b·t_f (capped at 1).

**Anode mass**: M = I_cm · t_f · 8760 / (u · ε). **Anode output**: I_a = (E_c − E_a)/R_a.

**Groundbed (Sunde)**: R = ρ/(2πNL) · [ln(8L/d) − 1 + (2L/S)·ln(0.656N)].

**Protection criteria**: E_OFF ≤ −850 mV CSE (−950 mV with SRB or T > 60 °C;
−750 / −650 mV in high-resistivity aerobic soil); or ≥ 100 mV polarization; and
E_OFF ≥ −1200 mV CSE (−1100 mV for SMYS > 550 MPa).

**Attenuation**: ΔE(x) = ΔE₀·e^(−αx), α = √(R_s/R_l), R_s = ρ_steel/(π t (D−t)), R_l = r_c/(πD).

**Modified B31G**: z = L²/(Dt); M = √(1 + 0.6275z − 0.003375z²) for z ≤ 50, else 0.032z + 3.3;
S_f = S_flow·(1 − 0.85 d/t)/(1 − 0.85 (d/t)/M); P_f = 2 S_f t / D.

**DNV-RP-F101**: P_f = 2t·SMTS/(D−t) · (1 − d/t)/(1 − (d/t)/Q), Q = √(1 + 0.31 (L/√(Dt))²).

**Monte Carlo (module 5)**: for each sample i, burst time T_b solves X_m·P_f(d₀+r·T, L₀+ṙ_L·T; σ_y, σ_u) = P,
leak time T_l = (0.8t − d₀)/r; PoF(T) = (1/N)·#{min(T_b, T_l) ≤ T}; β = −Φ⁻¹(PoF); SE = √(PoF(1−PoF)/N).
ILI tolerance ±δ at confidence c → σ = δ / Φ⁻¹(0.5 + c/2).

**Faraday (ASTM G102)**: CR [mm/y] = 3.27×10⁻³ · i_corr [µA/cm²] · EW / ρ.

## Data verification

DNV-RP-B401 tables were re-checked against public copies of the 2010 and 2017
editions (`validation/DNV_VERIFICATION.md`). Three anode electrochemical values and
one utilisation factor were corrected in 1.0.0. Still unverified against a licensed
copy: the ISO 15589-1 / NACE SP0169 criterion values, the anode-resistance formula
text, and pipeline-coating breakdown constants (DNV-RP-F103, entered by the user).

## Project layout

```
pipeguard/
├── START_PIPEGUARD.bat       # one-click start (Windows); RUN_TESTS.bat runs tests
├── start_pipeguard.sh        # one-click start (macOS/Linux); add 'test' to run tests
├── HOW_TO_RUN.md / .pdf      # beginner guide: install, demo script, fixes
├── app/streamlit_app.py      # interactive UI (8 pages, Plotly charts)
├── app/theme.py              # engineering theme: CSS, header, KPI tiles, pass/fail banners, chart template
├── pipeguard/                # calculation engine (no UI code)
│   ├── data.py               # standards tables, materials, API 5L grades
│   ├── cp_current.py         # module 1
│   ├── cp_potential.py       # module 2
│   ├── corrosion.py          # module 3
│   ├── integrity.py          # module 4
│   ├── probabilistic.py      # module 5 (Monte Carlo)
│   ├── reports.py            # one-click PDF reports
│   └── history.py            # sqlite3 run history
├── data/sample_cips_survey.csv   # synthetic 25 km CIPS survey for the demo
├── examples/                 # make_example_reports.py + reports/ (sample PDFs)
├── docs/                     # project report + user guide (PDF/DOCX), demo deck (PPTX), screenshots
├── tests/                    # pytest suite (95 tests)
└── validation/               # validate.py, VALIDATION.md, DNV_VERIFICATION.md
```

The calculation engine has no Streamlit code in it, so it can be imported in
notebooks, scripts or other tools:

```python
from pipeguard import integrity as I
I.remaining_life("B31G modified", D=508, t=9.5, d0=3, L0=150, smys=360, smts=460,
                 maop=7.0, depth_rate_mm_y=0.2).years      # ≈ 16.8 years
```

## References

1. DNV-RP-B401, *Cathodic Protection Design*, Det Norske Veritas, Oct 2010 (amended 2011).
2. DNV-RP-F103, *Cathodic Protection of Submarine Pipelines*, DNV.
3. ISO 15589-1:2015, *Cathodic protection of pipeline systems — Part 1: On-land pipelines*.
4. ISO 15589-2:2012, *Part 2: Offshore pipelines*.
5. NACE SP0169-2013, *Control of External Corrosion on Underground or Submerged Metallic Piping Systems*.
6. ASME B31G-2012 and B31G-1991, *Manual for Determining the Remaining Strength of Corroded Pipelines*.
7. Kiefner, J.F. & Vieth, P.H., *A Modified Criterion for Evaluating the Remaining Strength of Corroded Pipe*, PR-3-805, Battelle/AGA, 1989.
8. DNV-RP-F101, *Corroded Pipelines*, DNV.
9. ASTM G102-89 (2015), *Calculation of Corrosion Rates from Electrochemical Measurements*; ASTM G1-03 (2017), *Preparing, Cleaning and Evaluating Corrosion Test Specimens*.
10. NACE SP0775, *Preparation, Installation, Analysis and Interpretation of Corrosion Coupons in Oilfield Operations*.
11. Peabody, A.W., *Peabody's Control of Pipeline Corrosion*, 2nd ed., NACE, 2001 (Dwight/Sunde groundbed formulas, attenuation).
12. Dwight, H.B., "Calculation of resistances to ground", *AIEE Trans.* 55 (1936) 1319-1328.
13. Caleyo, F., González, J.L. & Hallen, J.M., "A study on the reliability assessment methodology for pipelines with active corrosion defects", *Int. J. Pressure Vessels and Piping* 79 (2002) 77-86.
14. CSA Z662, *Oil and Gas Pipeline Systems*, Annex O (reliability-based design and assessment).

## Limitations and next steps

* Level-1 methods only: no interacting defects, RSTRENG effective-area profiles or combined loading.
* Linear defect growth. Module 5 samples operating pressure once per realisation (no time-varying
  load process) and treats the inputs as independent. Possible research extensions: correlated
  inputs, gamma-process growth, system PoF for many defects, Bayesian updating from repeat ILI.
* Coating constants for linepipe coatings are user inputs. See VALIDATION.md §4.

*Developed as a CSC-214 MatEIS semester project (B.Sc. Metallurgy & Materials Engineering, University of the Punjab).*
