#!/usr/bin/env python3
"""
NBHS Media Center reel, Bruin edition.

A 3D Bruin mascot (bruin/scene.js, rendered with three.js in headless Chromium)
sits over real media center footage. On every other beat a sticker-outlined paw
drops a new object in, so a viewer moving their thumb to the beat "places" it.

Steps:
  1. cd bruin && npm install && node render.js frames 30 506
  2. from a folder holding media_center.mov:  python3 /path/to/build_bruin.py /path/to/bruin/frames
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_promo import (  # noqa: E402
    B, FONT_XB, FPS, H, IG_HANDLE, STAB_VIDEO, W,
    back_out, ease_out, paste, read_clip, text_layer, zoom,
)
import build_promo  # noqa: E402

OUTPUT = "nbhs_media_center_bruin.mp4"
MUSIC = "bruin_beat.wav"
FRAMES = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "bruin", "frames")

# beats: A study table 0-16, B armchair 16-28, C stacks 28-36, rapid 36-40, end 40-56
SECTIONS = [
    # (kind, beats, bg_start, bg_speed, bg_zoom, caption)
    # caption list: (beat offset in section, text, font size); each pops in when its beat hits
    ("bruin", 16, 17.4, 0.5, (1.15, 0.5, 0.5), [(8, "STUDY", 130)]),
    ("bruin", 12, 47.6, 0.45, (1.3, 1.0, 0.62), [(0, "CHILL", 150)]),
    ("bruin", 8, 51.3, 0.5, (1.15, 0.5, 0.5), [(0.8, "NEW BOOKS", 124), (2.8, "TRENDING", 136),
                                              (4.8, "GRAPHIC\nNOVELS", 124), (6.8, "MANGA", 156)]),
]
RAPID = [(0.5, "LUNCH?"), (16.3, "LUNCH?"), (18.8, "LUNCH?"), (32.6, "LUNCH?"),
         (47.3, "STUDY HALL?"), (50.8, "STUDY HALL?"), (20.6, "STUDY HALL?"), (52.8, "STUDY HALL?")]
END = (17.4, 16, 0.5)
TOTAL_BEATS, BUILD_BEAT, END_BEAT = 56, 36, 40


def stab_size():
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height", "-of", "csv=p=0", STAB_VIDEO],
                         capture_output=True, text=True, check=True).stdout
    return tuple(map(int, out.strip().split(",")))


def main():
    if not os.path.exists(STAB_VIDEO):
        build_promo.prepare_inputs()  # steadies the footage once
    subprocess.run([sys.executable, os.path.join(HERE, "make_beat.py"), MUSIC,
                    str(TOTAL_BEATS), str(BUILD_BEAT), str(END_BEAT)], check=True)
    sw, sh = stab_size()
    n_bruin = len([f for f in os.listdir(FRAMES) if f.endswith(".png")])
    print(f"{n_bruin} Bruin frames")

    cache = {}

    def lay(key, fn):
        if key not in cache:
            cache[key] = fn()
        return cache[key]

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", MUSIC,
                            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", OUTPUT],
                           stdin=subprocess.PIPE)

    def emit(frame):
        enc.stdin.write(frame.convert("RGB").tobytes())

    beat0 = 0.0
    # ---------------- Bruin sections ----------------
    for si, (kind, beats, bg0, speed, (bz, bcx, bcy), cap) in enumerate(SECTIONS):
        f0, f1 = round(beat0 * B * FPS), round((beat0 + beats) * B * FPS)
        bg = read_clip(bg0, f1 - f0, speed, sw, sh)
        for k in range(f1 - f0):
            gf = f0 + k
            gt = gf / FPS
            img = zoom(Image.fromarray(bg[k]), bz * (1.0 + 0.04 * k / (f1 - f0)), bcx, bcy)
            img = img.filter(ImageFilter.GaussianBlur(3.5))
            img = Image.blend(img, Image.new("RGB", (W, H), (30, 22, 20)), 0.18)
            frame = img.convert("RGBA")
            fp = os.path.join(FRAMES, f"f{min(gf, n_bruin - 1):04d}.png")
            frame.alpha_composite(Image.open(fp).convert("RGBA"))

            # whole-frame punch each time the paw lands (every other beat, ~0.8 beat in)
            beat = gt / B
            since = ((beat - 0.8) % 2) * B
            s = 1 + 0.03 * np.exp(-since * 9)
            if s > 1.002:
                frame = frame.resize((int(W * s), int(H * s)), Image.BILINEAR).crop(
                    (int((W * s - W) / 2), int((H * s - H) / 2), int((W * s - W) / 2) + W, int((H * s - H) / 2) + H))

            if si == 0 and beat < 8:
                HL = lay("hook", lambda: text_layer("LOOKING FOR A\nQUIET PLACE\nTO CHILL?", 104, stroke=10))
                paste(frame, HL, W / 2, 100 + HL.height / 2, back_out(gt / 0.35))
                paste(frame, lay("hooksub", lambda: text_layer("MOVE YOUR THUMB TO THE BEAT", 50, font=FONT_XB,
                                                               fill="#FFD84D", stroke=6)),
                      W / 2, 100 + HL.height + 20, back_out((gt - 0.3) / 0.35))
            else:
                shown = [c for c in cap if beat >= beat0 + c[0]]
                if shown:
                    off, txt, size = shown[-1]
                    ct = (beat - beat0 - off) * B
                    L = lay(("cap", txt, size), lambda: text_layer(txt, size, stroke=11))
                    paste(frame, L, W / 2, 110 + L.height / 2, back_out(ct / 0.25))
            emit(frame)
        beat0 += beats
        print(f"section {si} done", flush=True)

    # ---------------- rapid cuts ----------------
    for ri, (start, cap) in enumerate(RAPID):
        f0, f1 = round(beat0 * B * FPS), round((beat0 + 0.5) * B * FPS)
        clip = read_clip(start, f1 - f0, 1.0, sw, sh)
        for k in range(f1 - f0):
            frame = zoom(Image.fromarray(clip[k]), 1.12 + 0.04 * (ri % 2), 0.5, 0.5).convert("RGBA")
            L = lay(("rcap", cap), lambda: text_layer(cap, 140 if len(cap) < 8 else 132, stroke=12))
            paste(frame, L, W / 2, 1380, back_out(k / FPS / 0.22) if cap != RAPID[ri - 1][1] or ri == 0 else 1)
            if k < 2:
                frame = Image.blend(frame, Image.new("RGBA", (W, H), (255, 255, 255, 255)), 0.35)
            emit(frame)
        beat0 += 0.5

    # ---------------- end card ----------------
    end_items = [
        (0.0, text_layer("NBHS\nMEDIA CENTER", 132, stroke=10), 400),
        (B * 2, text_layer("OPEN PERIODS", 74, font=FONT_XB, fill="#FFD84D", stroke=7), 645),
        (B * 3, text_layer("3–6  &  9–10", 150, stroke=11), 780),
        (B * 5, text_layer("LUNCH  •  STUDY HALL", 70, font=FONT_XB, stroke=7), 955),
        (B * 6, text_layer("NEW & TRENDING BOOKS\nGRAPHIC NOVELS  •  MANGA", 68, font=FONT_XB,
                           fill="#E9E9E9", stroke=7), 1120),
        (B * 8, text_layer("PULL UP.", 170, fill="#FFD84D", stroke=13), 1340),
        (B * 10, text_layer(IG_HANDLE, 88, font=FONT_XB, stroke=8), 1545),
    ]
    es, ebeats, espeed = END
    f0, f1 = round(beat0 * B * FPS), round((beat0 + ebeats) * B * FPS)
    clip = read_clip(es, f1 - f0, espeed, sw, sh)
    n = f1 - f0
    for k in range(n):
        ts = k / FPS
        img = zoom(Image.fromarray(clip[k]), 1.12 + 0.08 * k / n, 0.5, 0.5).filter(ImageFilter.GaussianBlur(9))
        frame = Image.blend(img, Image.new("RGB", (W, H), (20, 8, 14)), 0.55).convert("RGBA")
        for st, L, y in end_items:
            p = (ts - st) / 0.3
            if p > 0:
                sc = back_out(p)
                if st == B * 8:
                    sc *= 1 + 0.05 * (1 - ease_out(((ts - st) % B) / B / 0.4))
                paste(frame, L, W / 2, y, sc, alpha=min(1, p * 2))
        if k < 5:
            frame = Image.blend(frame, Image.new("RGBA", (W, H), (255, 255, 255, 255)), 1 - k / 5)
        emit(frame)

    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit("ffmpeg failed")
    print(f"Done: {OUTPUT} ({(beat0 + ebeats) * B:.1f}s)")


if __name__ == "__main__":
    main()
