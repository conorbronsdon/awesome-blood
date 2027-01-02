#!/usr/bin/env python3
"""Keeps one picture for each release page. art/src/release.blood draws them, and the weekly job calls this.

  release_picture.py todo                                       one line for each picture that's missing: VERSION BEFORE PASS UPDATE STOPPED
  release_picture.py keep VERSION BEFORE PASS UPDATE STOPPED PNG   packs a new one into releases/VERSION/ and removes the one with older numbers
"""
import struct
import sys
import zlib
from pathlib import Path

import build_readme
import release_report

ROOT = build_readme.ROOT


def todo():
    """Every release whose picture is missing, with the numbers that its page shows."""
    listed = {r["repo"]: r["package"] for r in build_readme.rows() if r["status"] in build_readme.BADGES}
    for report in release_report.reports(ROOT):
        report["projects"] = {repo: p for repo, p in report["projects"].items() if listed.get(repo) == p["package"]}
        numbers = release_report.compared(report["projects"])
        if any(numbers) and not (ROOT / release_report.picture(report)).exists():
            yield [report["blood"], report["before"], *map(str, numbers)]


def pack(data):
    """The same picture in about three quarters of the bytes. The Blood program doesn't filter its rows, and a PNG needs that to pack well."""
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    at, head, packed = 8, b"", b""
    while at < len(data):
        size, kind = struct.unpack(">I4s", data[at:at + 8])
        part = data[at + 8:at + 8 + size]
        head, packed = part if kind == b"IHDR" else head, packed + part if kind == b"IDAT" else packed
        at += size + 12
    wide, high, *form = struct.unpack(">IIBBBBB", head)
    if form != [8, 2, 0, 0, 0]:
        raise ValueError("not plain 8-bit RGB")
    raw, line = zlib.decompress(packed), wide * 3 + 1
    if len(raw) != line * high or any(raw[::line]):
        raise ValueError("its rows aren't what release.blood writes")
    rows, above = [], bytes(line - 1)
    for y in range(high):
        row = raw[y * line + 1:(y + 1) * line]
        left = bytes(3) + row[:-3]
        tries = [(1, bytes((a - b) & 255 for a, b in zip(row, left))), (2, bytes((a - b) & 255 for a, b in zip(row, above))), (3, bytes((a - (b + c >> 1)) & 255 for a, b, c in zip(row, left, above)))]
        rows.append(min((bytes([n]) + text for n, text in tries), key=lambda text: sum(min(v, 256 - v) for v in text[1:])))
        above = row
    chunk = lambda kind, part: struct.pack(">I", len(part)) + kind + part + struct.pack(">I", zlib.crc32(kind + part))
    return data[:8] + chunk(b"IHDR", head) + chunk(b"IDAT", zlib.compress(b"".join(rows), 9)) + chunk(b"IEND", b"")


def keep(version, numbers, file):
    new = ROOT / "releases" / version / ("-".join(numbers) + ".png")
    data = pack(Path(file).read_bytes())
    new.parent.mkdir(parents=True, exist_ok=True)
    for old in new.parent.glob("*.png"):
        if release_report.PICTURE.fullmatch(old.name):
            old.unlink()
    new.write_bytes(data)


if __name__ == "__main__":
    match sys.argv[1:]:
        case ["todo"]:
            for line in todo():
                print(*line)
        case ["keep", version, before, *numbers, file] if [version, before, *numbers] in list(todo()):
            keep(version, numbers, file)
        case _:
            sys.exit(__doc__)
