#!/usr/bin/env bash
# =======================================================================
#  PIPEGUARD - one-click start for macOS and Linux
#  In Terminal type:   bash start_pipeguard.sh
#  The first run sets everything up (needs internet, ~3-5 minutes).
#  Keep the Terminal window open while you use the app. Ctrl+C stops it.
#  Run the tests with: bash start_pipeguard.sh test
# =======================================================================
cd "$(dirname "$0")" || exit 1

echo
echo "  ==============================================="
echo "    PIPEGUARD - Pipeline CP and Integrity Tool"
echo "  ==============================================="
echo

# 1. Find Python 3.10 or newer (3.12 preferred)
PY=""
for c in python3.12 python3.13 python3.11 python3.14 python3.10 python3 python; do
    if command -v "$c" >/dev/null 2>&1 &&
       "$c" -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' 2>/dev/null; then
        PY="$c"; break
    fi
done
if [ -z "$PY" ]; then
    echo "  PROBLEM: Python 3.10 or newer was not found."
    echo "  Fix: install Python 3.12 from https://www.python.org/downloads/"
    echo "       (Linux: sudo apt install python3 python3-venv), then run this again."
    exit 1
fi

# 2. Create the private Python environment (.venv) the first time
if [ ! -x .venv/bin/python ]; then
    echo "  [1/3] First run: creating a private Python environment in .venv ..."
    if ! "$PY" -m venv .venv; then
        echo "  PROBLEM: could not create .venv."
        echo "  Linux fix: sudo apt install python3-venv   then run this again."
        rm -rf .venv; exit 1
    fi
fi

# 3. Install libraries (only when requirements.txt changed)
if ! cmp -s requirements.txt .venv/installed-requirements.txt; then
    echo "  [2/3] Installing the libraries PIPEGUARD needs (needs internet) ..."
    .venv/bin/python -m pip install --disable-pip-version-check --upgrade pip >/dev/null 2>&1
    if ! .venv/bin/python -m pip install --disable-pip-version-check -r requirements.txt; then
        echo
        echo "  PROBLEM: installing the libraries failed."
        echo "  Check your internet, delete the .venv folder and run this again."
        exit 1
    fi
    cp requirements.txt .venv/installed-requirements.txt
fi

if [ "$1" = "test" ]; then
    echo "  Running the automatic tests ..."
    .venv/bin/python -m pytest -q; t=$?
    echo; echo "  Running the validation against ASME B31G worked examples ..."; echo
    .venv/bin/python validation/validate.py; v=$?
    echo
    if [ $t -eq 0 ] && [ $v -eq 0 ]; then echo "  RESULT: ALL TESTS AND VALIDATION CASES PASSED."
    else echo "  RESULT: SOMETHING FAILED. Scroll up and look for the word FAILED."; exit 1; fi
    exit 0
fi

echo
echo "  [3/3] Starting PIPEGUARD ..."
echo "        Your browser will open at http://localhost:8501"
echo "        Keep this window open. Press Ctrl+C here to stop."
echo
exec .venv/bin/python -m streamlit run app/streamlit_app.py
