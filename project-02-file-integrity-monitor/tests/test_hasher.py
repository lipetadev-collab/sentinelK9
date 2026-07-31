"""Unit tests for hasher."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src"
sys.path.insert(0, str(SRC))

from fim.hasher import sha256_bytes, sha256_file  # noqa: E402


class TestHasher(unittest.TestCase):
    def test_known_vector(self) -> None:
        # SHA-256("abc")
        self.assertEqual(
            sha256_bytes(b"abc"),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )

    def test_file_hash(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "a.txt"
            path.write_text("abc", encoding="utf-8")
            self.assertEqual(
                sha256_file(path),
                sha256_bytes(b"abc"),
            )


if __name__ == "__main__":
    unittest.main()
