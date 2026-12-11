# PIPEGUARD — How to run, demo and look after it

This guide is for whoever takes over PIPEGUARD. You do **not** need to know Python
to run or demo it. Read sections 1–3 before your first demo, and keep section 7
handy in case something goes wrong.

---

## 1. What PIPEGUARD is (in one minute)

PIPEGUARD is a small engineering app that opens in your web browser. It answers
three questions about a buried or subsea steel pipeline:

1. **How much protective (cathodic protection) current does the pipeline need?** → Module 1
2. **Is the pipeline actually protected along its whole length?** → Module 2
3. **If corrosion has started, how long until a defect becomes unsafe?** → Modules 3, 4 and 5

Everything runs on your own laptop. Nothing is uploaded anywhere.

---

## 2. Run it on your laptop

### Windows (most likely)

**One-time setup (about 10 minutes, needs internet):**

1. **Install Python 3.12.** Go to <https://www.python.org/downloads/>, download
   Python 3.12 for Windows and run the installer.
   On the **first screen, tick "Add python.exe to PATH"**, then click **Install Now**.
   (If you already have Python 3.10 or newer, you can skip this step.)
2. **Unzip PIPEGUARD.** Right-click `pipeguard-v1.0.0-final.zip` → **Extract All…** →
   choose a simple place such as your Desktop or `C:\pipeguard` → **Extract**.
   **Note:** Do not run anything while you are still *inside* the zip.
3. Open the extracted `pipeguard` folder and **double-click `START_PIPEGUARD.bat`**.
   - If Windows shows a blue box *"Windows protected your PC"*, click
     **More info** → **Run anyway**. This is normal for files you downloaded.
   - A black window opens and installs everything. The first time this takes
     3–5 minutes. Wait until your browser opens with PIPEGUARD.

**Every time after that:** double-click `START_PIPEGUARD.bat`. The app opens in
your browser in about 10 seconds.

### Mac

1. Install Python 3.12 from <https://www.python.org/downloads/> (the normal installer).
2. Double-click the zip to unzip it.
3. Open **Terminal** (press ⌘ + Space, type *Terminal*, press Enter).
4. Type `bash ` (with a space after it), drag the file `start_pipeguard.sh`
   from the pipeguard folder into the Terminal window, and press **Enter**.

The first run installs everything (3–5 minutes); later runs start in seconds.

### How to stop it

Close the black window (Windows) or press **Ctrl + C** in Terminal (Mac).
Closing only the browser tab does **not** stop the app.

### The address

The app lives at **<http://localhost:8501>**. If the browser does not open by
itself, open Chrome/Edge and type that address.

### Before the demo day

- Do the one-time setup **at least one day before**, at home with good internet.
  After that the app works **without internet** — perfect for a classroom.
- Run `RUN_TESTS.bat` once (double-click). It should end with
  **"ALL TESTS AND VALIDATION CASES PASSED"**. That's 95 automatic tests + the
  ASME B31G validation. It is also a good thing to show the examiner.
- Keep the zip on a USB stick as a backup.

### No-install option (online)

The code is on GitHub (`github.com/abdulrehman-980/pipeguard`) and is set up for
Streamlit Community Cloud. If it has been published there, it opens in any
browser with no install; ask Abdul for the link. Use it as a backup only: the
free cloud version can "sleep" and take a minute to wake up, and saved runs
are wiped when it restarts.

---

## 3. A 10-minute demo script

Open the app and keep the **default values** — they are the project's case
study (a 508 mm × 9.5 mm API 5L X52 pipeline, 20 km long). The pipe size and
steel grade in the **left sidebar** are shared by every module.
Inputs you change are kept when you switch between modules; refresh the
browser page (F5) to go back to the default values.

Go through the modules **in this order** (1 → 2 → 3 → 4 → 5):

| Step | Page in the sidebar | What to do | What to say / point at |
|---|---|---|---|
| 1 | **Overview** | Just show it. | "Three questions: how much CP current, is it protected, how long will a corroded pipe last." |
| 2 | **1 · CP current requirement** | Leave *Galvanic anodes*. Then click *Impressed current* to show the second design route. | Galvanic: demand ≈ **47.9 A initial / 30.7 A mean / 55.9 A final**, **43 anodes** about **465 m** apart (DNV-RP-B401). Coating breakdown grows with time, so the final demand is the highest. |
| 3 | **2 · CP potential assessment** | First tab uses the built-in sample survey (25 km). Hover over the chart. Then open the *Attenuation* and *Reference electrode conversion* tabs. | Criterion −850 mV CSE. **88.1 % compliant**, **2.88 km** not protected, mean IR drop **125 mV**. Each drain point protects about **56.7 km** each side. |
| 4 | **3 · Corrosion rate** | Keep *Repeat inspections (ILI)*. | Rate **0.15 mm/y** = "High" (NACE SP0775). The line *Rate applied to modules 4 and 5* confirms it is passed on. |
| 5 | **4 · Remaining-life screening** | Just read the table and chart. | Three methods compared: B31G original **26.7 y**, modified B31G **22.4 y**, DNV-RP-F101 **23.7 y**. Shortest life 22.4 y → re-inspect within **11.2 y** (half-life rule). |
| 6 | **5 · Probabilistic remaining life** | Change *Mean depth growth* to **0.20** (to match the report), keep the rest. | Monte Carlo: probability of failure reaches 1 in 1000 after **4.6 y**, while the simple deterministic answer is **10.6 y** — uncertainty matters. The sensitivity bar chart shows the growth rate is the most important input. |
| 7 | **Validation** | Show the table. | All 7 ASME B31G-1991 worked examples reproduced within **0.25 %**. |
| 8 | Any module | Click **PDF report**. Then click **Save run**, type a label and click **Save to run history**; open **Run history** to see it. | One-click engineering report; runs are stored in an SQLite database. |

*Why the numbers might differ:* module 4 and 5 take the corrosion rate from
module 3. If you open module 4 before module 3, it uses 0.20 mm/y and shows
16.8 y instead of 22.4 y. Both are correct for their inputs.

Sample PDF reports for every module are in `examples/reports/` if you want to
show them without running anything.

---

## 4. What is in the folder

| File / folder | What it is | Do I touch it? |
|---|---|---|
| `START_PIPEGUARD.bat` / `start_pipeguard.sh` | Start the app (Windows / Mac) | Double-click it |
| `RUN_TESTS.bat` | Run all tests + validation (Windows). Mac: `bash start_pipeguard.sh test` | Before demos, after any change |
| `HOW_TO_RUN.md` / `.pdf` | This guide | — |
| `docs/` | **Project report** (PDF + Word), **presentation** (PowerPoint), screenshots | Yes — fill in team names on the report cover |
| `app/streamlit_app.py` | The screens: buttons, inputs, charts, default values | Only for small edits (section 5) |
| `app/theme.py`, `.streamlit/config.toml` | The look: colours, header, KPI tiles, chart style (no calculations) | Only to change colours |
| `pipeguard/` | The engineering calculations (one file per module) | Rarely |
| `pipeguard/data.py` | Tables from the standards: steel grades, anode data, current densities | To add a grade or material |
| `data/sample_cips_survey.csv` | The sample potential survey used in module 2 | Can replace with your own data |
| `tests/` | 95 automatic tests | Run them, don't edit |
| `validation/` | Validation table and data checks | Read-only |
| `examples/reports/` | Ready-made sample PDF reports | Show them |
| `.venv/` | Created by the start script; holds Python libraries | Never edit. Delete it to reinstall |

Saved runs ("Run history") are stored in your user folder:
`C:\Users\<you>\.pipeguard\history.db` (Mac: `~/.pipeguard/history.db`).
Delete that file to clear the history.

---

## 5. How to manage it (small, safe changes)

Open files with **Notepad** (or, better, the free **VS Code**). After **any**
change: save the file, close the black window, start the app again and run
`RUN_TESTS.bat`.

- **Change a default value on a screen.** In `app/streamlit_app.py`, find the
  label text you see on screen (Ctrl + F), e.g. `"Protected length (km)"`.
  The line looks like `num_in("Protected length (km)", 0.01, 2000.0, 20.0, key="m1_len")`:
  the numbers are **minimum, maximum, default**. Change only the last one.
- **Change the colours or look.** Open `app/theme.py`: the colour codes are at the top
  (`_SCHEMES`; the `navy` scheme is used). This file holds no calculations, so the results cannot change.
  The basic theme colours are also in `.streamlit/config.toml`.
- **Add a steel grade.** In `pipeguard/data.py`, find `API5L_GRADES` and add a
  line like `"X90": (625.0, 695.0),` (SMYS, SMTS in MPa).
- **Use your own survey data in module 2.** Easiest: upload a CSV in the app
  (columns `chainage_km, on_mV, off_mV, native_mV`, potentials in mV vs CSE).
  To change the built-in sample, replace `data/sample_cips_survey.csv` with a file
  that has the same column names.
- **Update the report or slides.** Edit the Word/PowerPoint files in `docs/`
  directly, then save as PDF.
- **Make a fresh zip to share.** Delete the `.venv` folder first (it is big and
  only works on your laptop), then right-click the `pipeguard` folder →
  **Send to → Compressed (zipped) folder**.

If a change breaks something and you can't find why, go back to the original
zip — it always works.

---

## 6. Questions an examiner may ask

- **Why cathodic protection?** It shifts the steel's potential negative enough
  that corrosion practically stops; the anodes corrode instead of the pipe.
- **Why is the final current demand higher than the initial?** The coating
  breaks down over time (fc = a + b·t), so more bare steel needs current.
- **What does −850 mV CSE mean?** The pipe's "instant-OFF" potential, measured
  against a copper/copper-sulfate electrode, must be at least this negative.
- **Why three remaining-life methods?** They are different standards with
  different safety margins; showing all three gives a range, and we use the
  shortest life.
- **Why Monte Carlo?** Inspection tools have sizing errors and growth rates
  vary. Instead of one answer, we get the probability of failure over time.
- **How do you know the results are right?** 95 automatic tests, and the
  7 published ASME B31G worked examples are reproduced within 0.25 %.

---

## 7. Common problems and fixes

| What you see | What to do |
|---|---|
| *"Python 3.10 or newer was not found"* | Install Python 3.12 from python.org and **tick "Add python.exe to PATH"**. Then double-click the start file again. |
| *"You opened this file from inside the ZIP"* | Right-click the zip → **Extract All…**, then run the file from the extracted folder. |
| *"Windows protected your PC"* | Click **More info** → **Run anyway**. |
| *"Installing the libraries failed"* | Check internet. Delete the `.venv` folder in pipeguard and start again. |
| The black window opens and closes immediately | Right-click `START_PIPEGUARD.bat` → **Edit** to check it is the real file, or open *Command Prompt*, drag the file in and press Enter to read the message. |
| Browser doesn't open | Open Chrome/Edge yourself and go to <http://localhost:8501>. |
| Page says *"Connection error"* or keeps spinning | The black window was closed. Start the app again. |
| Port 8501 in use / app opens at :8502 | PIPEGUARD is already running in another window. Use that one, or close it. |
| A red error box inside the app | An input is outside a valid range (e.g. wall thickness ≥ half the diameter). Undo the last change, or refresh the page (F5) to restore defaults. |
| Antivirus blocks the `.bat` | Allow it, or run the commands by hand: `py -3.12 -m venv .venv`, `.venv\Scripts\python -m pip install -r requirements.txt`, `.venv\Scripts\python -m streamlit run app\streamlit_app.py` |
| Everything is weird after an update | Delete the `.venv` folder and double-click the start file again (fresh install). |

---

*PIPEGUARD v1.0.0 — CSC-214 MatEIS semester project, B.Sc. Metallurgy & Materials
Engineering, University of the Punjab. Academic screening tool: values from
standards must be checked against the licensed editions before real use.*
