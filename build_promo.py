#!/usr/bin/env python3
"""
NBHS Media Center promo reel (merged version).

- Footage: media_center.mov, steadied with vidstab, student areas only
  (same exclusion ranges as build_reel.py).
- Music: original synthesized 128 BPM beat from make_beat.py.
- Graphics: tapping hand + book-pull animation from build_reel.py,
  beat-synced punch cuts and captions, end card with hours and IG handle.

Run from a folder that holds media_center.mov:
    python3 /path/to/build_promo.py
"""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from build_reel import (  # noqa: E402
    EXCLUDED_RANGES,
    assert_student_area_only,
    render_scene6_book_pull_overlay,
    render_sticker_hand_pointer,
)

MEDIA_VIDEO = "media_center.mov"
STAB_VIDEO = "media_center_stab.mp4"
MUSIC = "promo_beat.wav"
OUTPUT = "nbhs_media_center_promo.mp4"
IG_HANDLE = "@nbhs_bruins"

W, H, FPS = 1080, 1920, 30
BPM = 128
B = 60 / BPM

FONT_BLACK = "/usr/share/fonts/opentype/inter/InterDisplay-Black.otf"
FONT_XB = "/usr/share/fonts/opentype/inter/InterDisplay-ExtraBold.otf"
for _f in (FONT_BLACK, FONT_XB):
    if not os.path.exists(_f):
        FONT_BLACK = FONT_XB = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

# (src_start, beats, caption, kind, opts)
# opts: zoom=(scale, cx, cy), speed=playback speed
SHOTS = [
    (0.0, 4, None, "hook", {"speed": 0.75}),
    (16.0, 1, None, "hook", {}),
    (19.5, 1, None, "hook", {}),
    (32.0, 1, None, "hook", {}),
    (48.6, 1, None, "hook", {"zoom": (1.4, 1.0, 0.68)}),

    (51.3, 2, "BORROW\nBOOKS", "body", {}),
    (31.6, 2, "BORROW\nBOOKS", "body", {}),
    (18.2, 2, "STUDY", "body", {}),
    (46.3, 2, "STUDY", "body", {}),
    (48.7, 2, "CHILL OUT", "body", {"zoom": (1.4, 1.0, 0.68)}),
    (49.6, 2, "CHILL OUT", "body", {"zoom": (1.2, 1.0, 0.6)}),
    (15.5, 2, "VIBE", "body", {"zoom": (1.4, 0.1, 0.15)}),
    (16.6, 2, "VIBE", "body", {"zoom": (1.3, 0.3, 0.25)}),
    (20.2, 2, "QUIET\nSPACE", "body", {}),
    (52.2, 2, "QUIET\nSPACE", "body", {}),
    (17.4, 2, "BRING YOUR\nFRIENDS", "body", {}),
    (47.0, 2, "BRING YOUR\nFRIENDS", "body", {}),

    (50.2, 6, "CHECK ONE OUT", "bookpull", {}),

    (0.5, 0.5, "LUNCH?", "rapid", {}),
    (16.3, 0.5, "LUNCH?", "rapid", {}),
    (18.8, 0.5, "LUNCH?", "rapid", {}),
    (32.6, 0.5, "LUNCH?", "rapid", {}),
    (47.3, 0.5, "STUDY HALL?", "rapid", {}),
    (50.8, 0.5, "STUDY HALL?", "rapid", {}),
    (20.6, 0.5, "STUDY HALL?", "rapid", {}),
    (52.8, 0.5, "STUDY HALL?", "rapid", {}),

    (17.4, 16, None, "end", {"speed": 0.5}),
]


def beat_marks():
    total = sum(s[1] for s in SHOTS)
    build = sum(s[1] for s in SHOTS if s[3] not in ("rapid", "end"))
    end = total - SHOTS[-1][1]
    return int(round(total)), int(round(build)), int(round(end))


def prepare_inputs():
    if not os.path.exists(MEDIA_VIDEO):
        sys.exit(f"Missing {MEDIA_VIDEO}")
    if not os.path.exists(STAB_VIDEO):
        print("Steadying footage (one time)...")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", MEDIA_VIDEO, "-vf",
                        "vidstabdetect=shakiness=8:accuracy=15:result=stab.trf",
                        "-f", "null", "-"], check=True)
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", MEDIA_VIDEO, "-vf",
                        "vidstabtransform=input=stab.trf:smoothing=20:zoom=6:optzoom=0,"
                        "unsharp=5:5:0.6,eq=contrast=1.08:saturation=1.3:brightness=0.01,"
                        "colorbalance=rs=0.04:bs=-0.04:rm=0.03:bm=-0.03",
                        "-an", "-c:v", "libx264", "-crf", "14", "-preset", "fast", STAB_VIDEO],
                       check=True)
    total, build, end = beat_marks()
    subprocess.run([sys.executable, os.path.join(HERE, "make_beat.py"), MUSIC,
                    str(total), str(build), str(end)], check=True)
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                            "-show_entries", "stream=width,height", "-of", "csv=p=0",
                            STAB_VIDEO], capture_output=True, text=True, check=True)
    sw, sh = map(int, probe.stdout.strip().split(","))
    return sw, sh


def read_clip(start, nframes, speed, sw, sh):
    src_len = nframes * speed / FPS
    assert_student_area_only(start, start + src_len, f"clip@{start}")
    need = int(np.ceil(nframes * speed)) + 1
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", STAB_VIDEO,
                          "-frames:v", str(need), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, sh, sw, 3)
    idx = np.minimum((np.arange(nframes) * speed).astype(int), len(fr) - 1)
    return fr[idx]


def zoom(img, s, cx, cy):
    sw, sh = img.size
    cw, ch = sw / s, sh / s
    x0, y0 = (sw - cw) * cx, (sh - ch) * cy
    return img.resize((W, H), Image.LANCZOS, box=(x0, y0, x0 + cw, y0 + ch))


def ease_out(x):
    x = min(max(x, 0), 1)
    return 1 - (1 - x) ** 3


def back_out(x):
    x = min(max(x, 0), 1)
    c = 1.9
    return 1 + (c + 1) * (x - 1) ** 3 + c * (x - 1) ** 2


def text_layer(txt, size, font=FONT_BLACK, fill="white", stroke=10):
    f = ImageFont.truetype(font, size)
    lines = txt.split("\n")
    lh = int(size * 1.02)
    boxes = [f.getbbox(l) for l in lines]
    widths = [b[2] - b[0] for b in boxes]
    tw = max(widths) + stroke * 4 + 40
    th = lh * len(lines) + stroke * 4 + 40
    lay = Image.new("RGBA", (tw, th), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    for i, l in enumerate(lines):
        d.text(((tw - widths[i]) / 2 - boxes[i][0], 20 + stroke + i * lh), l, font=f,
               fill=fill, stroke_width=stroke, stroke_fill="black")
    shadow = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    shadow.putalpha(lay.getchannel("A").filter(ImageFilter.GaussianBlur(14)).point(lambda a: a * 0.7))
    out = Image.new("RGBA", lay.size, (0, 0, 0, 0))
    out.alpha_composite(shadow, (0, 10))
    out.alpha_composite(lay)
    return out


def paste(frame, lay, cx, cy, s=1.0, alpha=1.0, rot=0.0):
    if s <= 0.01 or alpha <= 0:
        return
    l = lay if abs(s - 1) < 1e-3 else lay.resize(
        (max(1, int(lay.width * s)), max(1, int(lay.height * s))), Image.LANCZOS)
    if rot:
        l = l.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1:
        l = l.copy()
        l.putalpha(l.getchannel("A").point(lambda a: int(a * alpha)))
    frame.alpha_composite(l, (int(cx - l.width / 2), int(cy - l.height / 2)))


def main():
    sw, sh = prepare_inputs()
    cache = {}

    def lay(key, fn):
        if key not in cache:
            cache[key] = fn()
        return cache[key]

    hand = render_sticker_hand_pointer()
    hand = hand.resize((int(hand.width * 1.5), int(hand.height * 1.5)), Image.LANCZOS)

    end_items = [
        (0.0, text_layer("NBHS\nMEDIA CENTER", 132, stroke=10), 430),
        (B * 2, text_layer("OPEN PERIODS", 74, font=FONT_XB, fill="#FFD84D", stroke=7), 700),
        (B * 3, text_layer("3–6  &  9–10", 150, stroke=11), 840),
        (B * 5, text_layer("LUNCH  •  STUDY HALL", 70, font=FONT_XB, stroke=7), 1030),
        (B * 6, text_layer("BOOKS  •  STUDY  •  CHILL", 58, font=FONT_XB, fill="#E9E9E9", stroke=6), 1125),
        (B * 8, text_layer("PULL UP.", 170, fill="#FFD84D", stroke=13), 1340),
        (B * 10, text_layer(IG_HANDLE, 88, font=FONT_XB, stroke=8), 1545),
    ]

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", MUSIC,
                            "-c:v", "libx264", "-preset", "medium", "-crf", "17",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-shortest", "-movflags", "+faststart", OUTPUT],
                           stdin=subprocess.PIPE)

    beat_cursor = 0.0
    for si, (start, beats, cap, kind, opts) in enumerate(SHOTS):
        t0 = beat_cursor * B
        beat_cursor += beats
        f0, f1 = round(t0 * FPS), round(beat_cursor * B * FPS)
        n = f1 - f0
        clip = read_clip(start, n, opts.get("speed", 1.0), sw, sh)
        bz, zcx, zcy = opts.get("zoom", (1.0, 0.5, 0.5))
        prev_cap = SHOTS[si - 1][2] if si else None
        cap_new = cap != prev_cap

        for k in range(n):
            u = k / n
            ts = k / FPS
            gt = (f0 + k) / FPS
            src = Image.fromarray(clip[k])

            if kind == "end":
                img = zoom(src, 1.12 + 0.08 * u, 0.5, 0.5).filter(ImageFilter.GaussianBlur(9))
                img = Image.blend(img, Image.new("RGB", (W, H), (20, 8, 14)), 0.55)
            elif kind == "bookpull":
                img = zoom(src, 1.1, 0.5, 0.5).filter(ImageFilter.GaussianBlur(6))
                img = Image.blend(img, Image.new("RGB", (W, H), (20, 8, 14)), 0.3)
            elif kind == "rapid":
                img = zoom(src, 1.12 + 0.04 * (si % 2), 0.5, 0.5)
            else:
                punch = 1 - ease_out(ts / (B * 0.9))
                img = zoom(src, (1.04 + 0.14 * punch + 0.03 * u) * bz, zcx, zcy)
            frame = img.convert("RGBA")

            flash = 0.0
            if kind == "end" and k < 5:
                flash = 1 - k / 5
            if kind == "rapid" and k < 2:
                flash = 0.35

            if kind == "hook":
                paste(frame, lay("hook", lambda: text_layer("MOVE YOUR THUMB\nTO THE BEAT", 90, stroke=8)),
                      W / 2, 260, back_out(gt / 0.35))
                paste(frame, lay("hooksub", lambda: text_layer("NBHS MEDIA CENTER", 56, font=FONT_XB, stroke=6)),
                      W / 2, 420, back_out((gt - 0.25) / 0.35))
                # thumb taps on every beat
                ph = (gt % B) / B
                bounce = np.sin(min(ph / 0.45, 1) * np.pi)
                frame.alpha_composite(hand, (W - hand.width - 20, int(1000 - 120 * bounce)))
            elif kind in ("body", "rapid"):
                size = 150 if kind == "body" else 140
                if "\n" not in cap and len(cap) > 8:
                    size = 132
                L = lay(("cap", cap, size), lambda: text_layer(cap, size, stroke=12))
                if cap_new:
                    sc = back_out(ts / 0.22)
                elif kind == "body":
                    sc = 1 + 0.06 * (1 - ease_out(ts / 0.2))
                else:
                    sc = 1.0
                rot = (-3 if si % 2 else 3) if kind == "body" else 0
                paste(frame, L, W / 2, 1380, sc, rot=rot)
            elif kind == "bookpull":
                frame.alpha_composite(render_scene6_book_pull_overlay(min(1.0, u / 0.85)))
                L = lay(("cap", cap), lambda: text_layer(cap, 120, fill="#FFD84D", stroke=11))
                paste(frame, L, W / 2, 330, back_out(ts / 0.25))
            elif kind == "end":
                for st, L, y in end_items:
                    p = (ts - st) / 0.3
                    if p > 0:
                        sc = back_out(p)
                        if st == B * 8:
                            sc *= 1 + 0.05 * (1 - ease_out(((ts - st) % B) / B / 0.4))
                        paste(frame, L, W / 2, y, sc, alpha=min(1, p * 2))

            if flash:
                frame = Image.blend(frame, Image.new("RGBA", (W, H), (255, 255, 255, 255)), flash)
            enc.stdin.write(frame.convert("RGB").tobytes())
        print(f"shot {si:2d} {kind:8s} {str(cap)!r:24s} src {start:5.1f}s  {n} frames", flush=True)

    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit("ffmpeg failed")
    print(f"Done: {OUTPUT} ({beat_cursor * B:.1f}s). Excluded ranges respected: {EXCLUDED_RANGES}")


if __name__ == "__main__":
    main()
