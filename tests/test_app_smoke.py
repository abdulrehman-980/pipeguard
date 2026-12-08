"""Smoke test: every page of the Streamlit app renders without an exception."""
import pytest

st_testing = pytest.importorskip("streamlit.testing.v1")
from pathlib import Path

APP = str(Path(__file__).resolve().parents[1] / "app" / "streamlit_app.py")
PAGES = ["Overview", "1 · CP current requirement", "2 · CP potential assessment",
         "3 · Corrosion rate", "4 · Remaining-life screening", "5 · Probabilistic remaining life", "Validation", "Run history"]


@pytest.mark.parametrize("page", PAGES)
def test_page_renders(page, tmp_path, monkeypatch):
    monkeypatch.setenv("PIPEGUARD_DB", str(tmp_path / "h.db"))
    at = st_testing.AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.radio[0].set_value(page).run()
    assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("page", [p for p in PAGES if p[0].isdigit()])
def test_pdf_report_offered(page, tmp_path, monkeypatch):
    monkeypatch.setenv("PIPEGUARD_DB", str(tmp_path / "h.db"))
    at = st_testing.AppTest.from_file(APP, default_timeout=60).run()
    at.sidebar.radio[0].set_value(page).run()
    assert not any("PDF report could not" in w.value for w in at.warning)
    labels = [el.proto.label for el in at.get("download_button")]
    assert "📄 Download PDF report" in labels
