#!/usr/bin/env python3
"""Record the two looping GitHub profile hero images (day campus / night cathedral).

Usage:
  python tools/record_hero.py --scene day|night --page <index.html> [--probe] [--quality N]

Both scenes share one pipeline: a deterministic fake clock drives the page's
requestAnimationFrame loop, frames are captured at a fixed fps, the heroine is
out of frame at both ends of the loop, and the last K frames are crossfaded
into K pre-roll frames so the loop closes with no visible jump. The title is
burned in afterwards at an identical position in both scenes.
"""

import argparse
import math
import os
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageFilter
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
TMP = ROOT / ".acco-context" / "tmp"
ASSETS = ROOT / "assets"

WIDTH, HEIGHT = 1200, 420
FPS = 12
FRAMES = 96                 # 8.0 s
XFADE = 10                  # tail frames crossfaded into pre-roll
SUBSTEPS = 4                # clock substeps per frame (keeps dt under the pages' 50 ms clamp)
FRAME_MS = 1000.0 / FPS
MAX_BYTES = 2_000_000
STILL_MAX_BYTES = 200_000

TITLE = "Ruining Yang"
TITLE_X, TITLE_BASELINE = 56, 384
TITLE_SIZE = 40
TITLE_TRACKING = 1.4
FONT_PATH = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts" / "NotoSerifSC-VF.ttf"
DAY_INK = (20, 41, 74)        # #14294a
NIGHT_INK = (243, 234, 215)   # #f3ead7

CLOCK_SCRIPT = """
(() => {
  let now = 0;
  let nextId = 1;
  const queue = new Map();
  performance.now = () => now;
  Date.now = () => 1760000000000 + now;
  window.requestAnimationFrame = (cb) => { const id = nextId++; queue.set(id, cb); return id; };
  window.cancelAnimationFrame = (id) => { queue.delete(id); };
  window.__step = (ms) => {
    now += ms;
    const cbs = [...queue.values()];
    queue.clear();
    for (const cb of cbs) cb(now);
  };
  window.__clockNow = () => now;
})();
"""

SCENES = {
    "day": {
        "ready": "() => window.__WHU_READY__ === true",
        "query": "",
        "ink": DAY_INK,
        "poses": {
            "d21": ([8.4, 5.2, 35.5], [1.9, 3.3, 14.0], 36),
        },
        "pose": "d21",
        # out from behind a gate pillar, across the plaza, away under the cherry blossom
        "walk": {"a": [-3.0, 13.2], "b": [10.6, 25.2], "speed": 2.6, "hint_y": 0.15},
        "probe_heroine": [0.4, 19.0],
    },
    "night": {
        "ready": "() => window.__CATHEDRAL_READY__ === true",
        "query": "?intro=0",
        "ink": NIGHT_INK,
        "poses": {
            "n10": ([3.0, 3.4, 12.5], [-5.0, 3.2, -10.0], 28),
        },
        "pose": "n10",
        "walk": {"a": [-10.6, -2.2], "b": [10.8, -11.0], "speed": 3.4},
        "probe_heroine": [-3.0, 2.0],
    },
}


def font_title():
    font = ImageFont.truetype(str(FONT_PATH), TITLE_SIZE)
    try:
        font.set_variation_by_axes([500])
    except Exception:
        pass
    return font


def draw_title(img, ink):
    font = font_title()
    draw = ImageDraw.Draw(img)
    x = float(TITLE_X)
    for ch in TITLE:
        draw.text((x, TITLE_BASELINE), ch, font=font, fill=ink, anchor="ls")
        x += font.getlength(ch) + TITLE_TRACKING
    return img


def soft_scrim(img, center, radius, color, alpha):
    """Very wide, very soft radial gradient so the title never reads as a box."""
    w, h = img.size
    layer = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(layer)
    cx, cy = center
    rx, ry = radius
    d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=int(alpha * 255))
    layer = layer.filter(ImageFilter.GaussianBlur(48))
    tint = Image.new("RGB", (w, h), color)
    return Image.composite(tint, img, layer)


def launch_page(p, page_path, query, ready_expr):
    browser = p.chromium.launch(
        headless=True,
        args=["--use-angle=d3d11", "--enable-gpu", "--ignore-gpu-blocklist"],
    )
    page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT}, device_scale_factor=1)
    page.add_init_script(CLOCK_SCRIPT)
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    url = Path(page_path).resolve().as_uri() + query
    page.goto(url)
    for _ in range(120):
        page.evaluate("() => { for (let i = 0; i < 12; i++) window.__step(16.667); }")
        if page.evaluate(ready_expr):
            break
    else:
        raise RuntimeError(f"page never became ready: {url}")
    page.evaluate("() => { for (let i = 0; i < 30; i++) window.__step(16.667); }")
    if errors:
        raise RuntimeError(f"page errors: {errors}")
    return browser, page


def hide_ui(page, scene):
    if scene == "day":
        page.evaluate(
            """() => {
              for (const id of ['loading-screen', 'portal-overlay', 'campus-hud', 'webgl-fallback']) {
                const el = document.getElementById(id);
                if (el) el.style.display = 'none';
              }
              document.body.dataset.hideUi = 'true';
            }"""
        )
    else:
        page.evaluate(
            """() => {
              for (const id of ['loading-screen', 'hud', 'tour-bar', 'exhibit-dock', 'exhibit-card', 'pins-layer']) {
                const el = document.getElementById(id);
                if (el) el.style.display = 'none';
              }
              document.body.dataset.hideUi = 'true';
            }"""
        )
        night_prepare_heroine(page)


def set_camera(page, scene, pose):
    pos, tgt, fov = pose
    if scene == "day":
        page.evaluate(
            "(a) => window.__WHU_DEBUG__.setCamera(a.pos, a.tgt, { fov: a.fov, hideUi: true, stage: 'explore', portalOpen: 1 })",
            {"pos": pos, "tgt": tgt, "fov": fov},
        )
    else:
        page.evaluate(
            "(a) => window.__CATHEDRAL_DEBUG__.setCamera(a.pos, a.tgt, { fov: a.fov, hideUi: true })",
            {"pos": pos, "tgt": tgt, "fov": fov},
        )


def step_frame(page):
    page.evaluate(
        "(a) => { for (let i = 0; i < a.n; i++) window.__step(a.ms); }",
        {"n": SUBSTEPS, "ms": FRAME_MS / SUBSTEPS},
    )


def day_place_heroine(page, x, z, t, walking, facing, hint_y):
    page.evaluate(
        """(a) => {
          const p = window.__WHU_COMPONENTS__.protagonist;
          const y = p.probeGround(a.x, a.z, a.hintY);
          p.group.position.set(a.x, y, a.z);
          p.setPoseOverride({ anim: a.walking ? 'walk' : 'idle', elapsed: a.t, facingX: a.facing });
        }""",
        {"x": x, "z": z, "t": t, "walking": walking, "facing": facing, "hintY": hint_y},
    )


def day_facing(page, x, z, dx, dz):
    cam = page.evaluate("() => window.__WHU_DEBUG__.getCameraPosition()")
    vx, vz = cam[0] - x, cam[2] - z
    ln = math.hypot(vx, vz) or 1.0
    rx, rz = vz / ln, -vx / ln
    return -1.0 if (dx * rx + dz * rz) < 0 else 1.0


def night_prepare_heroine(page):
    """The page hides her outside its own follow camera and blurs the foreground she crosses."""
    page.evaluate(
        """() => {
          const h = window.__CATHEDRAL_COMPONENTS__.heroine;
          Object.defineProperty(h.group, 'visible', { get: () => true, set: () => {} });
          const { postfx } = window.__CATHEDRAL_COMPONENTS__;
          postfx.setTiltShift(0.25);
          postfx.setTiltShift = () => {};
        }"""
    )


def night_start_walk(page, a, b):
    page.evaluate(
        "(a) => { const h = window.__CATHEDRAL_COMPONENTS__.heroine; h.placeAt(a.ax, a.az, true); h.walkTo(a.bx, a.bz); }",
        {"ax": a[0], "az": a[1], "bx": b[0], "bz": b[1]},
    )


def capture_sequence(page, scene, cfg, pose, out_dir):
    """Capture XFADE pre-roll frames + FRAMES loop frames as PNGs."""
    out_dir.mkdir(parents=True, exist_ok=True)
    set_camera(page, scene, pose)
    walk = cfg["walk"]
    ax, az = walk["a"]
    bx, bz = walk["b"]
    length = math.hypot(bx - ax, bz - az)
    speed = walk["speed"]
    dur = length / speed
    ux, uz = (bx - ax) / length, (bz - az) / length
    total = XFADE + FRAMES
    facing = day_facing(page, ax, az, ux, uz) if scene == "day" else 1.0
    for i in range(total):
        t = (i - XFADE) * FRAME_MS / 1000.0
        if scene == "day":
            dist = min(max(t, 0.0), dur) * speed
            x, z = ax + ux * dist, az + uz * dist
            walking = 0.0 < t < dur
            day_place_heroine(page, x, z, max(t, 0.0), walking, facing, walk["hint_y"])
        elif i == 0:
            night_start_walk(page, walk["a"], walk["a"])
        elif i == XFADE:
            night_start_walk(page, walk["a"], walk["b"])
        step_frame(page)
        page.screenshot(path=str(out_dir / f"raw_{i:03d}.png"))
    return total


def assemble_loop(raw_dir, ink, scrim=None):
    raw = [Image.open(raw_dir / f"raw_{i:03d}.png").convert("RGB") for i in range(XFADE + FRAMES)]
    out = []
    for i in range(FRAMES):
        idx = XFADE + i
        if i < FRAMES - XFADE:
            out.append(raw[idx])
        else:
            a = (i - (FRAMES - XFADE) + 1) / XFADE
            out.append(Image.blend(raw[idx], raw[i - (FRAMES - XFADE)], a))
    if scrim:
        center, radius, color, alpha = scrim
        out = [soft_scrim(im, center, radius, color, alpha) for im in out]
    out = [draw_title(im, ink) for im in out]
    return out


def encode_animation(frames, out_path, quality=None):
    ladder = [quality] if quality else [94, 90, 86, 82, 78, 74, 70, 64, 56, 48]
    for q in ladder:
        frames[0].save(
            out_path,
            format="WEBP",
            save_all=True,
            append_images=frames[1:],
            duration=int(round(FRAME_MS)),
            loop=0,
            quality=q,
            method=4,
            kmin=0,
            kmax=0,           # one key frame only: each extra one makes the whole picture pulse
        )
        size = out_path.stat().st_size
        print(f"  q={q}: {size:,} bytes")
        if size <= MAX_BYTES:
            return q, size
    raise RuntimeError("could not fit animation under 2 MB")


def encode_still(frame, out_path):
    for q in (88, 82, 76, 70, 62, 54):
        frame.save(out_path, format="WEBP", quality=q, method=4)
        size = out_path.stat().st_size
        if size <= STILL_MAX_BYTES:
            print(f"  still q={q}: {size:,} bytes")
            return
    raise RuntimeError("could not fit still under 200 KB")


def probe(page, scene, cfg, out_dir, only=None, at=None):
    out_dir.mkdir(parents=True, exist_ok=True)
    hx, hz = at or cfg["probe_heroine"]
    tag = f"_{hx:g}" if at else ""
    for name, pose in cfg["poses"].items():
        if only and name != only:
            continue
        set_camera(page, scene, pose)
        if scene == "day":
            day_place_heroine(page, hx, hz, 1.0, True, 1.0, cfg["walk"]["hint_y"])
            step_frame(page)
        else:
            page.evaluate(
                "(a) => { const h = window.__CATHEDRAL_COMPONENTS__.heroine; h.placeAt(a.x, a.z, true); }",
                {"x": hx, "z": hz},
            )
            step_frame(page)
        shot = out_dir / f"probe_{scene}_{name}{tag}.png"
        page.screenshot(path=str(shot))
        print(f"saved {shot}")
    if scene == "day":
        route = page.evaluate("() => window.__WHU_COMPONENTS__.protagonist.getRoute()")
        print(f"route points: {len(route)}; first: {route[0]}; last: {route[-1]}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scene", required=True, choices=["day", "night"])
    ap.add_argument("--page", required=True)
    ap.add_argument("--probe", action="store_true")
    ap.add_argument("--pose", default=None)
    ap.add_argument("--at", default="", help="with --probe: heroine spots, as --at=x,z;x,z")
    ap.add_argument("--quality", type=int, default=None)
    ap.add_argument("--still-frame", type=int, default=36)
    ap.add_argument("--keep-raw", action="store_true")
    ap.add_argument("--reuse-raw", action="store_true", help="re-encode the frames kept by --keep-raw")
    args = ap.parse_args()

    cfg = SCENES[args.scene]
    pose_name = args.pose or cfg["pose"]
    pose = cfg["poses"][pose_name]
    TMP.mkdir(parents=True, exist_ok=True)
    ASSETS.mkdir(parents=True, exist_ok=True)

    raw_dir = TMP / f"raw_{args.scene}"
    if not args.reuse_raw:
        with sync_playwright() as p:
            browser, page = launch_page(p, args.page, cfg["query"], cfg["ready"])
            hide_ui(page, args.scene)
            if args.probe:
                spots = [[float(v) for v in a.split(",")] for a in args.at.split(";") if a] or [None]
                for at in spots:
                    probe(page, args.scene, cfg, TMP / f"probe_{args.scene}", args.pose, at)
                browser.close()
                return
            print(f"capturing {XFADE + FRAMES} frames ({args.scene}, pose {pose_name}) ...")
            capture_sequence(page, args.scene, cfg, pose, raw_dir)
            state = None
            if args.scene == "night":
                state = page.evaluate("() => window.__CATHEDRAL_DEBUG__.getHeroineState()")
                print(f"heroine end state: {state}")
            browser.close()

    print("assembling loop + title ...")
    frames = assemble_loop(raw_dir, cfg["ink"])
    out_webp = ASSETS / f"hero-{args.scene}.webp"
    q, size = encode_animation(frames, out_webp, args.quality)
    print(f"saved {out_webp} ({size:,} bytes, q={q}, {FRAMES} frames @ {FPS}fps)")
    still = frames[args.still_frame]
    encode_still(still, ASSETS / f"hero-{args.scene}-still.webp")
    if not args.keep_raw:
        for f in raw_dir.glob("raw_*.png"):
            f.unlink()
    print("done")


if __name__ == "__main__":
    main()