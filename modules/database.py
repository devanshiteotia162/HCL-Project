"""
JSON persistence layer for baselines and scan history.

The baseline is only written when the caller explicitly asks for it.
Verification never overwrites the baseline automatically.
"""

from __future__ import annotations

import json
import os
import tempfile
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
BASELINE_PATH = DATA_DIR / "baseline.json"
HISTORY_PATH = DATA_DIR / "history.json"

_LOCK = threading.Lock()


def _now() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def _read_json(path: Path, default: Any) -> Any:
    _ensure_data_dir()
    if not path.exists():
        return default
    try:
        with path.open("r", encoding="utf-8") as handle:
            return json.load(handle)
    except (json.JSONDecodeError, OSError):
        # Corrupt or unreadable files should not crash the application.
        return default


def _write_json(path: Path, payload: Any) -> None:
    """Atomically write JSON so a crash cannot leave a half-written file."""
    _ensure_data_dir()
    with _LOCK:
        fd, temp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_", suffix=".json")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as handle:
                json.dump(payload, handle, indent=2, ensure_ascii=False)
            os.replace(temp_name, path)
        finally:
            if os.path.exists(temp_name):
                os.unlink(temp_name)


def load_baseline() -> Dict[str, Any]:
    """Return the baseline document, always with a 'files' dictionary."""
    data = _read_json(BASELINE_PATH, {"files": {}, "updated_at": None})
    if not isinstance(data, dict):
        data = {"files": {}, "updated_at": None}
    if not isinstance(data.get("files"), dict):
        data["files"] = {}
    return data


def baseline_files() -> Dict[str, Dict[str, Any]]:
    return load_baseline().get("files", {})


def save_baseline(files: Dict[str, Dict[str, Any]]) -> None:
    """Replace the baseline with the supplied file records."""
    payload = {"files": files, "updated_at": _now()}
    _write_json(BASELINE_PATH, payload)


def load_history() -> List[Dict[str, Any]]:
    data = _read_json(HISTORY_PATH, [])
    return data if isinstance(data, list) else []


def append_scan(entries: List[Dict[str, Any]]) -> str:
    """Append one verification scan to history and return its scan id."""
    history = load_history()
    scan_id = datetime.now().strftime("SCAN-%Y%m%d-%H%M%S-%f")
    record = {"scan_id": scan_id, "timestamp": _now(), "entries": entries}
    history.append(record)
    _write_json(HISTORY_PATH, history)
    return scan_id


def update_history_entry(scan_id: str, filename: str, classification: str, remarks: str) -> bool:
    """Update classification/remarks for a single history entry."""
    history = load_history()
    changed = False
    for scan in history:
        if scan.get("scan_id") != scan_id:
            continue
        for entry in scan.get("entries", []):
            if entry.get("filename") == filename:
                entry["classification"] = classification
                entry["remarks"] = remarks
                changed = True
    if changed:
        _write_json(HISTORY_PATH, history)
    return changed


def reset_history() -> None:
    _write_json(HISTORY_PATH, [])
