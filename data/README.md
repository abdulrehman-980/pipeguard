# Sample data

`sample_cips_survey.csv` is a **synthetic** close-interval potential survey
(generated with a fixed random seed, not field data) for a 25 km pipeline with
two drain points at KP 3 and KP 18. Potentials are in mV vs CSE.
It contains deliberate over-protection near KP 3, under-protection mid-span,
and a high-IR-drop zone at KP 10-11 so every criterion in module 2 is exercised.

Columns: `chainage_km, on_mV, off_mV, native_mV`.
