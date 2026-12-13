"""
SHA-256 hashing utilities for the File Integrity Verification System.
All hashes are calculated from real file bytes; no values are hardcoded.
"""

from __future__ import annotations

import hashlib
from datetime import datetime
from pathlib import Path
from typing import BinaryIO, Dict, Iterable, List


def sha256_bytes(data: bytes) -> str:
    """Return the hexadecimal SHA-256 digest of *data*."""
    if not isinstance(data, (bytes, bytearray)):
        raise TypeError("sha256_bytes expects bytes")
    return hashlib.sha256(data).hexdigest()


def sha256_stream(stream: BinaryIO, chunk_size: int = 65536) -> str:
    """Hash an open binary stream without loading the whole file into memory."""
    digest = hashlib.sha256()
    while True:
        chunk = stream.read(chunk_size)
        if not chunk:
            break
        digest.update(chunk)
    return digest.hexdigest()


def sha256_file(path: str | Path, chunk_size: int = 65536) -> str:
    """Return the SHA-256 hash of a file on disk."""
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"File not found: {file_path}")
    with file_path.open("rb") as handle:
        return sha256_stream(handle, chunk_size=chunk_size)


def file_metadata(path: str | Path) -> Dict[str, object]:
    """Collect basic metadata for a file on disk."""
    file_path = Path(path)
    stat = file_path.stat()
    return {
        "filename": file_path.name,
        "size": stat.st_size,
        "modified": datetime.fromtimestamp(stat.st_mtime).astimezone().isoformat(timespec="seconds"),
        "hash": sha256_file(file_path),
    }


def hash_file_map(
    files: Dict[str, bytes],
    metadata: Dict[str, Dict[str, object]] | None = None,
) -> List[Dict[str, object]]:
    """
    Hash a mapping of {filename: bytes}.

    ``metadata`` may supply a real modification timestamp and size for files
    loaded from disk. Uploaded browser files fall back to the current time.
    Returns a list of records with filename, size, modified timestamp, and hash.
    """
    records: List[Dict[str, object]] = []
    metadata = metadata or {}
    for filename, data in files.items():
        meta = metadata.get(filename, {})
        records.append(
            {
                "filename": filename,
                "size": int(meta.get("size", len(data))),
                "modified": str(
                    meta.get(
                        "modified",
                        datetime.now().astimezone().isoformat(timespec="seconds"),
                    )
                ),
                "hash": sha256_bytes(data),
            }
        )
    return sorted(records, key=lambda row: str(row["filename"]).lower())
