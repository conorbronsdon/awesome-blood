#!/usr/bin/env python3
"""Turn one frame of the map's film into whale.webp, the whale on a see-through background. README.md says which frame.

Usage: cut_whale.py FRAME.png OUT.webp   (needs Pillow and numpy)
"""
import sys

import numpy as np
from PIL import Image

WIDTH = 1600


def background(rgb):
    """The room behind the whale: a smooth surface through the pixels that aren't part of it."""
    h, w, _ = rgb.shape
    y, x = np.mgrid[-1:1:h * 1j, -1:1:w * 1j]
    terms = np.stack([x**i * y**j for i in range(7) for j in range(7 - i)], -1)
    small = (slice(None, None, 8),) * 2
    a, b = terms[small].reshape(-1, terms.shape[-1]), rgb[small].reshape(-1, 3)
    keep = b.max(1) - b.min(1) < 0.13
    for _ in range(6):
        fit = np.linalg.lstsq(a[keep], b[keep], rcond=None)[0]
        keep = np.abs(a @ fit - b).max(1) < 0.012
    return np.clip(terms @ fit, 0.01, 0.99)


def main():
    rgb = np.asarray(Image.open(sys.argv[1]).convert("RGB"), np.float64) / 255
    back = background(rgb)
    off = rgb - back
    # The least cover that explains each pixel, so the shine and the faded far side survive on another background.
    alpha = np.where(off < 0, -off / back, off / (1 - back)).max(2)
    noise = 0.05
    solid = np.clip((alpha - noise) / 0.05, 0, 1) * alpha
    color = np.clip(back + off / np.maximum(alpha, 0.001)[..., None], 0, 1) * (solid > 0)[..., None]
    out = Image.fromarray((np.dstack([color, solid]) * 255).round().astype(np.uint8), "RGBA")
    # Trim to the rows and columns that hold more than a stray speck.
    there = solid > 0.3
    ys, xs = (np.flatnonzero(there.sum(n) > 3) for n in (1, 0))
    out = out.crop((int(xs[0]) - 6, int(ys[0]) - 6, int(xs[-1]) + 7, int(ys[-1]) + 7))
    out.resize((WIDTH, round(out.height * WIDTH / out.width)), Image.LANCZOS).save(sys.argv[2], quality=76, method=6)
    print(Image.open(sys.argv[2]).size)


main()
