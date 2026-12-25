#!/usr/bin/env python3
"""Check the hero images: size, dimensions, length, infinite loop, and no jump at the loop point."""
import statistics
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageStat

ASSETS = Path(__file__).resolve().parent.parent / "assets"
SIZE = (1200, 420)


def difference(a, b):
    """Mean change per channel. Shrinking first averages out WebP grain, which is not motion."""
    a, b = a.reduce(6), b.reduce(6)
    return sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3


def load(path):
    im = Image.open(path)
    frames, millis = [], 0
    for i in range(im.n_frames):
        im.seek(i)
        frames.append(im.convert("RGB"))
        millis += im.info["duration"]
    return im, frames, millis


def seam_and_usual(frames):
    steps = [difference(a, b) for a, b in zip(frames, frames[1:])]
    return difference(frames[-1], frames[0]), statistics.median(steps)


def check(scene):
    errors = []
    path, still = ASSETS / f"hero-{scene}.webp", ASSETS / f"hero-{scene}-still.webp"
    if path.stat().st_size > 2_000_000:
        errors.append(f"{path.name} is over 2 MB")
    if still.stat().st_size > 200_000 or Image.open(still).size != SIZE:
        errors.append(f"{still.name} is over 200 KB or the wrong size")
    im, frames, millis = load(path)
    if im.size != SIZE:
        errors.append(f"{path.name} is {im.size}")
    if im.info.get("loop") != 0:
        errors.append(f"{path.name} does not loop forever")
    if not 5000 <= millis <= 8500:
        errors.append(f"{path.name} lasts {millis} ms")
    seam, usual = seam_and_usual(frames)
    if seam > max(1.5 * usual, 1.0):  # under one 8-bit level nobody can see it
        errors.append(f"{path.name} jumps at the loop point: {seam:.2f} against a usual {usual:.2f}")
    print(f"{scene}: {path.stat().st_size:,} bytes, {len(frames)} frames, {millis} ms, seam {seam:.2f} / usual {usual:.2f}")
    return errors


if __name__ == "__main__":
    problems = check("day") + check("night")
    print("\n".join(problems) or "OK")
    sys.exit(bool(problems))
