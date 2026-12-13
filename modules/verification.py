"""
Integrity verification logic.

Compares the hashes of currently supplied files with the saved baseline and
classifies each file as UNMODIFIED, MODIFIED, NEW FILE, or MISSING FILE.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List

from .hashing import sha256_bytes

STATUS_UNMODIFIED = "UNMODIFIED"
STATUS_MODIFIED = "MODIFIED"
STATUS_NEW = "NEW FILE"
STATUS_MISSING = "MISSING FILE"


def verify_files(
    current_files: Dict[str, bytes],
    baseline: Dict[str, Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Compare current file bytes against baseline records.

    ``baseline`` maps filename -> {hash, size, modified, ...}.
    Returns one entry per file, sorted by filename.
    """
    entries: List[Dict[str, Any]] = []
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")

    for filename, data in current_files.items():
        current_hash = sha256_bytes(data)
        base = baseline.get(filename)
        if base is None:
            entries.append(
                {
                    "filename": filename,
                    "status": STATUS_NEW,
                    "old_hash": "",
                    "new_hash": current_hash,
                    "size": len(data),
                    "modified": timestamp,
                    "classification": "Unexpected",
                    "remarks": "",
                }
            )
        else:
            old_hash = str(base.get("hash", ""))
            status = STATUS_UNMODIFIED if old_hash == current_hash else STATUS_MODIFIED
            entries.append(
                {
                    "filename": filename,
                    "status": status,
                    "old_hash": old_hash,
                    "new_hash": current_hash,
                    "size": len(data),
                    "modified": timestamp,
                    "classification": "Expected" if status == STATUS_UNMODIFIED else "Unexpected",
                    "remarks": "",
                }
            )

    for filename, base in baseline.items():
        if filename in current_files:
            continue
        entries.append(
            {
                "filename": filename,
                "status": STATUS_MISSING,
                "old_hash": str(base.get("hash", "")),
                "new_hash": "",
                "size": 0,
                "modified": timestamp,
                "classification": "Unexpected",
                "remarks": "",
            }
        )

    return sorted(entries, key=lambda row: str(row["filename"]).lower())


def summarize(entries: List[Dict[str, Any]]) -> Dict[str, int]:
    summary = {
        "total": len(entries),
        STATUS_UNMODIFIED: 0,
        STATUS_MODIFIED: 0,
        STATUS_NEW: 0,
        STATUS_MISSING: 0,
    }
    for entry in entries:
        status = entry.get("status")
        if status in summary:
            summary[status] += 1
    return summary
