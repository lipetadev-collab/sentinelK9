"""
hasher.py
---------
SHA-256 file hashing for integrity monitoring.

Purpose (defensive):
    A cryptographic hash is a fingerprint of file contents. If the file
    changes, the hash changes. FIM tools compare hashes to detect tampering,
    malware drops, or unexpected configuration edits.
"""

from __future__ import annotations

import hashlib
from pathlib import Path


# Read files in chunks so large binaries do not explode memory usage.
CHUNK_SIZE = 1024 * 1024  # 1 MiB


def sha256_file(path: str | Path) -> str:
    """
    Compute the SHA-256 hex digest of a file.

    Inputs:
        path: filesystem path to a regular file

    Outputs:
        64-character lowercase hex string

    Raises:
        OSError / ValueError on unreadable paths
    """
    file_path = Path(path)
    if not file_path.is_file():
        raise ValueError(f"Not a regular file: {file_path}")

    digest = hashlib.sha256()
    with file_path.open("rb") as handle:
        while True:
            chunk = handle.read(CHUNK_SIZE)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def sha256_bytes(data: bytes) -> str:
    """Hash an in-memory bytes object (useful for tests)."""
    return hashlib.sha256(data).hexdigest()
