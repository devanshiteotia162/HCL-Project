"""
CSV report builders for baselines, scans, and history.
"""

from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd

BASELINE_COLUMNS = ["filename", "hash", "size", "modified", "baseline_at"]
ENTRY_COLUMNS = [
    "filename",
    "status",
    "old_hash",
    "new_hash",
    "size",
    "modified",
    "classification",
    "remarks",
]


def _to_csv(df: pd.DataFrame) -> bytes:
    return df.to_csv(index=False).encode("utf-8")


def baseline_report(files: Dict[str, Dict[str, Any]]) -> bytes:
    rows = []
    for filename, record in files.items():
        rows.append(
            {
                "filename": filename,
                "hash": record.get("hash", ""),
                "size": record.get("size", 0),
                "modified": record.get("modified", ""),
                "baseline_at": record.get("baseline_at", ""),
            }
        )
    return _to_csv(pd.DataFrame(rows, columns=BASELINE_COLUMNS))


def scan_report(entries: List[Dict[str, Any]], scan_id: str = "") -> bytes:
    df = pd.DataFrame(entries, columns=ENTRY_COLUMNS)
    if scan_id:
        df.insert(0, "scan_id", scan_id)
    return _to_csv(df)


def history_report(history: List[Dict[str, Any]]) -> bytes:
    rows = []
    for scan in history:
        for entry in scan.get("entries", []):
            row = dict(entry)
            row["scan_id"] = scan.get("scan_id", "")
            row["scan_timestamp"] = scan.get("timestamp", "")
            rows.append(row)
    columns = ["scan_id", "scan_timestamp"] + ENTRY_COLUMNS
    return _to_csv(pd.DataFrame(rows, columns=columns))
