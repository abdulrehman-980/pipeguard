"""Local run history in SQLite (stdlib sqlite3), so results can be reviewed,
compared and exported after a session."""

from __future__ import annotations

import json
import math
import os
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_DB = Path(os.environ.get("PIPEGUARD_DB", Path.home() / ".pipeguard" / "history.db"))


def _clean(obj):
    """Make results JSON-safe (inf/nan → strings, numpy → python)."""
    if isinstance(obj, dict):
        return {str(k): _clean(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_clean(v) for v in obj]
    if hasattr(obj, "item") and not isinstance(obj, (str, bytes)):
        try:
            obj = obj.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(obj, float) and not math.isfinite(obj):
        return str(obj)
    return obj


def connect(db_path: Path | str = DEFAULT_DB) -> sqlite3.Connection:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(db_path)
    con.execute(
        """CREATE TABLE IF NOT EXISTS runs (
               id INTEGER PRIMARY KEY AUTOINCREMENT,
               created_utc TEXT NOT NULL,
               module TEXT NOT NULL,
               label TEXT,
               inputs TEXT NOT NULL,
               outputs TEXT NOT NULL)"""
    )
    return con


def save_run(module: str, inputs: dict, outputs: dict, label: str = "",
             db_path: Path | str = DEFAULT_DB) -> int:
    with closing(connect(db_path)) as con, con:
        cur = con.execute(
            "INSERT INTO runs (created_utc, module, label, inputs, outputs) VALUES (?,?,?,?,?)",
            (datetime.now(timezone.utc).isoformat(timespec="seconds"), module, label,
             json.dumps(_clean(inputs)), json.dumps(_clean(outputs))),
        )
        return int(cur.lastrowid)


def list_runs(module: str | None = None, db_path: Path | str = DEFAULT_DB) -> list[dict]:
    with closing(connect(db_path)) as con, con:
        q = "SELECT id, created_utc, module, label, inputs, outputs FROM runs"
        params: tuple = ()
        if module:
            q += " WHERE module = ?"
            params = (module,)
        q += " ORDER BY id DESC"
        rows = con.execute(q, params).fetchall()
    return [{"id": r[0], "created_utc": r[1], "module": r[2], "label": r[3],
             "inputs": json.loads(r[4]), "outputs": json.loads(r[5])} for r in rows]


def delete_run(run_id: int, db_path: Path | str = DEFAULT_DB) -> None:
    with closing(connect(db_path)) as con, con:
        con.execute("DELETE FROM runs WHERE id = ?", (run_id,))
