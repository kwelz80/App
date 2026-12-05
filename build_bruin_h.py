#!/usr/bin/env python3
"""
Widescreen (16:9), silent version of the Bruin reel for Google Slides.

Laid out for landscape, not letterboxed:
  - Bruin scenes: 3D Bruin rendered at 1920x1080 on the left, captions in the right third.
  - "LUNCH? / STUDY HALL?": three vertical clips side by side (the footage is vertical).
  - End card: Bruin holding the labeled book stack on the left, hours and info on the right.

Steps:
  1. cd bruin && LAYOUT=h node render.js frames_h 30 788
  2. from a folder holding media_center.mov:  python3 /path/to/build_bruin_h.py /path/to/bruin/frames_h
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_promo import (  # noqa: E402
    B, FONT_XB, FPS, IG_HANDLE, STAB_VIDEO,
    back_out, ease_out, paste, read_clip, text_layer,
)
import build_promo  # noqa: E402

W, H = 1920, 1080
OUTPUT = "nbhs_media_center_bruin_horizontal.mp4"
FRAMES = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "bruin", "frames_h")
TEXT_X = 1470  # center of the caption column

SECTIONS = [
    # (beats, bg_start, bg_speed, bg_crop=(scale, cx, cy), captions[(beat offset, text, size)])
    (16, 17.4, 0.5, (1.0, 0.5, 0.62), [(8, "STUDY", 170)]),
    (12, 47.6, 0.45, (1.25, 1.0, 0.5), [(0, "CHILL", 180)]),
    (8, 51.3, 0.5, (1.0, 0.5, 0.45), [(0.8, "NEW\nBOOKS", 150), (2.8, "TRENDING", 140),
                                      (4.8, "GRAPHIC\nNOVELS", 140), (6.8, "MANGA", 170)]),
]
RAPID = [(0.5, "LUNCH?"), (16.3, "LUNCH?"), (18.8, "LUNCH?"), (32.6, "LUNCH?"),
         (47.3, "STUDY HALL?"), (50.8, "STUDY HALL?"), (20.6, "STUDY HALL?"), (52.8, "STUDY HALL?")]
END = (17.4, 16, 0.5)


def crop_h(img, s, cx, cy):
    """16:9 window out of the vertical footage."""
    sw, sh = img.size
    cw = sw / s
    ch = cw * 9 / 16
    x0, y0 = (sw - cw) * cx, (sh - ch) * cy
    return img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


def panel(img, pw, ph):
    """Fill a pw x ph panel from a vertical frame."""
    sw, sh = img.size
    ch = sw * ph / pw
    y0 = (sh - ch) / 2
    return img.resize((pw, ph), Image.LANCZOS, box=(0, y0, sw, y0 + ch))


def stab_size():
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height", "-of", "csv=p=0", STAB_VIDEO],
                         capture_output=True, text=True, check=True).stdout
    return tuple(map(int, out.strip().split(",")))


def bg_treat(img, blur=6, dark=0.2):
    img = img.filter(ImageFilter.GaussianBlur(blur))
    return Image.blend(img, Image.new("RGB", img.size, (30, 22, 20)), dark)


def main():
    if not os.path.exists(STAB_VIDEO):
        build_promo.prepare_inputs()
    sw, sh = stab_size()
    n_bruin = len([f for f in os.listdir(FRAMES) if f.endswith(".png")])
    print(f"{n_bruin} widescreen Bruin frames")

    def bruin(gf):
        return Image.open(os.path.join(FRAMES, f"f{min(gf, n_bruin - 1):04d}.png")).convert("RGBA")

    cache = {}

    def lay(key, fn):
        if key not in cache:
            cache[key] = fn()
        return cache[key]

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-an",
                            "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                            "-movflags", "+faststart", OUTPUT], stdin=subprocess.PIPE)
    emit = lambda fr: enc.stdin.write(fr.convert("RGB").tobytes())  # noqa: E731

    beat0 = 0.0
    # ---------------- Bruin scenes ----------------
    for si, (beats, bg0, speed, (bs, bcx, bcy), caps) in enumerate(SECTIONS):
        f0, f1 = round(beat0 * B * FPS), round((beat0 + beats) * B * FPS)
        bg = read_clip(bg0, f1 - f0, speed, sw, sh)
        for k in range(f1 - f0):
            gf = f0 + k
            gt = gf / FPS
            beat = gt / B
            img = bg_treat(crop_h(Image.fromarray(bg[k]), bs * (1 + 0.04 * k / (f1 - f0)), bcx, bcy))
            frame = img.convert("RGBA")
            frame.alpha_composite(bruin(gf))
            since = ((beat - 0.8) % 2) * B
            s = 1 + 0.025 * np.exp(-since * 9)
            if s > 1.002:
                frame = frame.resize((int(W * s), int(H * s)), Image.BILINEAR).crop(
                    (int((W * s - W) / 2), int((H * s - H) / 2), int((W * s - W) / 2) + W, int((H * s - H) / 2) + H))
            if si == 0 and beat < 8:
                HL = lay("hook", lambda: text_layer("LOOKING FOR A\nQUIET PLACE\nTO CHILL?", 108, stroke=10))
                SL = lay("hooksub", lambda: text_layer("MOVE YOUR THUMB\nTO THE BEAT", 54, font=FONT_XB,
                                                       fill="#FFD84D", stroke=6))
                top = (H - HL.height - SL.height + 10) / 2
                paste(frame, HL, TEXT_X, top + HL.height / 2, back_out(gt / 0.35))
                paste(frame, SL, TEXT_X, top + HL.height + SL.height / 2 - 10, back_out((gt - 0.3) / 0.35))
            else:
                shown = [c for c in caps if beat >= beat0 + c[0]]
                if shown:
                    off, txt, size = shown[-1]
                    ct = (beat - beat0 - off) * B
                    L = lay(("cap", txt, size), lambda: text_layer(txt, size, stroke=12))
                    paste(frame, L, TEXT_X, H / 2, back_out(ct / 0.25), rot=-3 if len(shown) % 2 else 3)
            emit(frame)
        beat0 += beats
        print(f"scene {si} done", flush=True)

    # ---------------- triptych rapid cuts ----------------
    pw, gap = (W - 2 * 10) // 3, 10
    held = [None, None, None]
    for ri, (start, cap) in enumerate(RAPID):
        f0, f1 = round(beat0 * B * FPS), round((beat0 + 0.5) * B * FPS)
        clip = read_clip(start, f1 - f0, 1.0, sw, sh)
        slot = ri % 3
        for k in range(f1 - f0):
            frame = Image.new("RGBA", (W, H), (12, 8, 10, 255))
            for p in range(3):
                if p == slot:
                    im = panel(Image.fromarray(clip[k]), pw, H)
                    held[p] = im
                elif held[p] is not None:
                    im = Image.blend(held[p], Image.new("RGB", (pw, H), (0, 0, 0)), 0.55)
                else:
                    continue
                frame.paste(im, (p * (pw + gap), 0))
            if k < 2:
                flash = Image.new("RGBA", (pw, H), (255, 255, 255, 110))
                frame.alpha_composite(flash, (slot * (pw + gap), 0))
            L = lay(("rcap", cap), lambda: text_layer(cap, 190, stroke=14))
            new_cap = ri == 0 or cap != RAPID[ri - 1][1]
            paste(frame, L, W / 2, H / 2, back_out(k / FPS / 0.22) if new_cap else 1)
            emit(frame)
        beat0 += 0.5
    print("triptych done", flush=True)

    # ---------------- end card ----------------
    end_items = [
        (0.0, text_layer("NBHS\nMEDIA CENTER", 104, stroke=10), 175),
        (B * 2, text_layer("OPEN PERIODS", 56, font=FONT_XB, fill="#FFD84D", stroke=6), 365),
        (B * 3, text_layer("3–6  &  9–10", 128, stroke=11), 470),
        (B * 5, text_layer("LUNCH  •  STUDY HALL", 54, font=FONT_XB, stroke=6), 590),
        (B * 6, text_layer("NEW & TRENDING BOOKS\nGRAPHIC NOVELS  •  MANGA", 52, font=FONT_XB,
                           fill="#E9E9E9", stroke=6), 700),
        (B * 8, text_layer("PULL UP.", 136, fill="#FFD84D", stroke=12), 860),
        (B * 10, text_layer(IG_HANDLE, 64, font=FONT_XB, stroke=7), 990),
    ]
    es, ebeats, espeed = END
    f0, f1 = round(beat0 * B * FPS), round((beat0 + ebeats) * B * FPS)
    clip = read_clip(es, f1 - f0, espeed, sw, sh)
    n = f1 - f0
    for k in range(n):
        ts = k / FPS
        img = bg_treat(crop_h(Image.fromarray(clip[k]), 1.0 + 0.06 * k / n, 0.5, 0.55), blur=10, dark=0.55)
        frame = img.convert("RGBA")
        frame.alpha_composite(bruin(f0 + k))
        for st, L, y in end_items:
            p = (ts - st) / 0.3
            if p > 0:
                sc = back_out(p)
                if st == B * 8:
                    sc *= 1 + 0.05 * (1 - ease_out(((ts - st) % B) / B / 0.4))
                paste(frame, L, TEXT_X - 40, y, sc, alpha=min(1, p * 2))
        if k < 5:
            frame = Image.blend(frame, Image.new("RGBA", (W, H), (255, 255, 255, 255)), 1 - k / 5)
        emit(frame)

    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit("ffmpeg failed")
    print(f"Done: {OUTPUT} ({(beat0 + ebeats) * B:.1f}s, no audio)")


if __name__ == "__main__":
    main()
