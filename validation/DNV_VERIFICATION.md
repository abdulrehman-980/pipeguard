# DNV-RP-B401 data verification

Checked on 8 Dec 2026 against two publicly accessible copies:

* **DNV-RP-B401 (October 2010, amended April 2011)**. Copy hosted for teaching at
  Memorial University (engr.mun.ca, course 8751 "DNV cathode design").
* **DNVGL-RP-B401 (June 2017)**. Copy on pdfcoffee.com ("DNVGL-RP-B401 2017").

DNV's own PDFs (rules.dnv.com) could not be read by the verification tool,
because the site blocks automated access.

| Data in `pipeguard/data.py` | Table | Status | Notes |
|---|---|---|---|
| Initial / final current density, bare steel, 4 depth bands × 4 climates | 2010 T10-1, 2017 T A-1 | ✅ Verified, all 32 values, both editions | Identical in both editions |
| Mean current density | 2010 T10-2, 2017 T A-2 | ✅ Verified, all 16 values, both editions | |
| Bare steel buried in sediment, 0.020 A/m² | 2010 §6.3.8 | ✅ Verified (2010) | |
| Design protective potential −0.80 V Ag/AgCl/seawater | 2010 §5.4.1 | ✅ Verified (2010) | |
| Coating breakdown constants a, b (Cat. I, II, III; 0-30 m / >30 m) | 2017 T A-4 | ✅ Verified (2017) | Cat I a 0.10, b 0.10/0.05; Cat II a 0.05, b 0.025/0.015; Cat III a 0.02, b 0.012/0.008 |
| Anode capacity and closed-circuit potential | 2017 T A-6 | ✅ Verified (2017), **corrected in v0.3** | v0.2 had Al-sediment −1.00 V, Zn-seawater −1.03 V and Zn-sediment 750 Ah/kg / −0.98 V. Now −0.95 V, −1.00 V and 700 Ah/kg / −0.95 V |
| Anode utilisation factors | 2017 T A-8 | ✅ Verified (2017), **corrected in v0.3** | 0.90 / 0.85 / 0.85 / 0.80. The extra "segmented bracelet 0.75" row was removed because it is not in the RP |
| Anode resistance formulae (long slender, short slender, long flush, bracelet) | 2017 T A-7 | ⚠️ **Partly verified** | The applicability limits match (L ≥ 4r, L < 4r, L ≥ 4·width). The formula text in the public copy is not legible. The forms used are the standard published ones: modified Dwight, ρ/(2S) and McCoy 0.315ρ/√A (Peabody; Ashworth). |
| Pipeline-coating breakdown constants (DNV-RP-F103 / ISO 15589-2) | n/a | ⛔ **Not in the tool** | Kept as user inputs. No public copy was available to verify against. |

## Other data not from DNV (also flagged in the app/README)

| Data | Status |
|---|---|
| ISO 15589-1 / NACE SP0169 criteria (−850/−950/−750/−650 mV; −1200 mV; 100 mV) | Transcribed from the author's knowledge of ISO 15589-1:2015 Table 1 and SP0169-2013. The −1100 mV limit for SMYS > 550 MPa is a screening value, because ISO requires a project-specific value. **Not checked against the paid standard.** |
| Typical soil current densities, ICCP anode consumption, coating resistances | Typical literature ranges (Peabody). Illustrative only, not normative. |
| API 5L SMYS/SMTS | Standard PSL2 minimums (well known). |
| ASTM G102 EW and density | Standard values. Fe check (1 µA/cm² = 11.6 µm/y) reproduced. |
| Reference-electrode offsets | Standard 25 °C values. Ag/AgCl(sw) is set so that −0.80 V ≡ −0.85 V CSE, as in DNV and ISO. |
