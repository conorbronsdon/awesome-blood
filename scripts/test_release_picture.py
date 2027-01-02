#!/usr/bin/env python3
"""Tests release_picture.py on a small PNG like the ones release.blood writes."""
import json
import shutil
import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from unittest import mock

import build_readme
import release_picture

A = "a" * 12


def png(wide, high, pixels, form=(8, 2, 0, 0, 0)):
    raw = b"".join(b"\0" + pixels[y * wide * 3:(y + 1) * wide * 3] for y in range(high))
    chunk = lambda kind, part: struct.pack(">I", len(part)) + kind + part + struct.pack(">I", zlib.crc32(kind + part))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", wide, high, *form)) + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b"")


def pixels(data):
    """Undoes the three filters that pack() uses."""
    wide, high = struct.unpack(">II", data[16:24])
    size = struct.unpack(">I", data[33:37])[0]
    raw, line, out = zlib.decompress(data[41:41 + size]), wide * 3, bytearray()
    for y in range(high):
        kind, row = raw[y * (line + 1)], raw[y * (line + 1) + 1:(y + 1) * (line + 1)]
        for x, v in enumerate(row):
            left, up = out[y * line + x - 3] if x > 2 else 0, out[(y - 1) * line + x] if y else 0
            out.append((v + {1: left, 2: up, 3: left + up >> 1}[kind]) & 255)
    return bytes(out)


class Picture(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.root)
        for module in (build_readme, release_picture):
            patch = mock.patch.object(module, "ROOT", self.root)
            patch.start()
            self.addCleanup(patch.stop)
        kept = {"package": ".", "before": ["pass", A], "first": ["pass", A], "now": ["pass", A], "same": "pass"}
        (self.root / "releases").mkdir()
        (self.root / "releases/0.0.30.json").write_text(json.dumps({"blood": "0.0.30", "before": "0.0.29", "started": "2027-01-01", "updated": "2027-01-02",
                                                                    "projects": {"a/one": kept, "a/two": kept | {"now": ["older", A], "same": "older"}, "a/left": kept}}))
        (self.root / "releases/0.0.29.json").write_text(json.dumps({"blood": "0.0.29", "before": None, "started": "2026-12-31", "updated": "2026-12-31", "projects": {"a/one": kept | {"before": None}}}))
        (self.root / "projects.tsv").write_text("section\trepo\tpackage\tstatus\tcommit\tdescription\n" + "".join(f"S\ta/{n}\t.\tpass\t{A}\tDoes it.\n" for n in ("one", "two")))

    def test_it_packs_every_pixel(self):
        seen = bytes((x * 7 + y * y + c * 90) & 255 for y in range(9) for x in range(11) for c in range(3)) + bytes(33)
        self.assertEqual(seen, pixels(release_picture.pack(png(11, 10, seen))))
        for bad in (b"GIF89a", png(2, 2, bytes(12), (8, 6, 0, 0, 0)), png(2, 2, bytes(12))[:33] + png(3, 2, bytes(18))[33:]):
            with self.assertRaises(ValueError):
                release_picture.pack(bad)

    def test_a_picture_has_the_numbers_of_the_page(self):
        want = [["0.0.30", "0.0.29", "1", "0", "1"]]  # One left the list, and 0.0.29 has nothing to compare with
        self.assertEqual(want, list(release_picture.todo()))
        place = self.root / "releases/0.0.30"
        place.mkdir()
        for name in ("2-0-1.png", "mine.png"):
            (place / name).write_bytes(b"")
        (self.root / "new.png").write_bytes(png(2, 2, bytes(range(12))))
        release_picture.keep("0.0.30", want[0][2:], self.root / "new.png")
        self.assertEqual(["1-0-1.png", "mine.png"], sorted(p.name for p in place.iterdir()))
        self.assertEqual([], list(release_picture.todo()))


if __name__ == "__main__":
    unittest.main()
