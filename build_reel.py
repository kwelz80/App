#!/usr/bin/env python3
"""
NBHS Media Center Instagram Reel Builder
Combines audio + beat structure from reference_beat.mp4 with student-only
visual footage from media_center.mov, plus an animated 2D sticker hand
pulling a book off a shelf in Scene 6.
"""

import math
import os
import subprocess
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from scipy.io import wavfile
from scipy.signal import find_peaks

# =============================================================================
# USER CONFIGURATION
# =============================================================================
MEDIA_VIDEO = "media_center.mov"
REFERENCE_VIDEO = "reference_beat.mp4"
OUTPUT_VIDEO = "nbhs_media_center_reel.mp4"
PREVIEW_GRID = "preview_grid.png"

IG_HANDLE = "@nbhsmediacenter"  # <-- Replace with your actual IG handle (or "" to hide)

WIDTH = 1080
HEIGHT = 1920
FPS = 30
TOTAL_DURATION = 25.0  # Cuts cleanly before the TikTok outro in reference_beat.mp4

# Strict exclusion zones in media_center.mov (circulation desk, staff workspaces, rule signs)
EXCLUDED_RANGES = [
    (1.4, 15.5),   # Rotating rack, rule signs, circulation desk, staff desk & cords
    (21.2, 31.4),  # Staff workspace behind circulation desk
    (33.1, 46.0),  # Teaching workstation, staff podium, staff shelving
    (53.2, 66.0),  # Staff desks, printer cart, dual-monitor area behind desk
]


# =============================================================================
# UTILITIES: FONTS, EASING, SAFETY CHECK
# =============================================================================
def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = (
        [
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/Library/Fonts/Arial Bold.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            "C:/Windows/Fonts/arialbd.ttf",
        ]
        if bold
        else [
            "/System/Library/Fonts/Supplemental/Arial.ttf",
            "/System/Library/Fonts/Helvetica.ttc",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            "C:/Windows/Fonts/arial.ttf",
        ]
    )
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()


def clamp01(x: float) -> float:
    return max(0.0, min(1.0, x))


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 1.0 - (1.0 - t) ** 3


def ease_in_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 4 * t * t * t if t < 0.5 else 1 - ((-2 * t + 2) ** 3) / 2


def assert_student_area_only(start: float, end: float, label: str) -> None:
    for ex_start, ex_end in EXCLUDED_RANGES:
        if start < ex_end and end > ex_start:
            raise ValueError(
                f"SAFETY CHECK FAILED for '{label}' ({start}s-{end}s): "
                f"overlaps excluded staff/circulation-desk range ({ex_start}s-{ex_end}s)."
            )


# =============================================================================
# STEP 1: AUDIO EXTRACTION & BEAT DETECTION
# =============================================================================
def extract_audio_and_detect_beats(ref_video: str, tmpdir: str):
    wav_path = os.path.join(tmpdir, "audio.wav")
    aac_path = os.path.join(tmpdir, "audio_trimmed.m4a")

    # Extract trimmed AAC audio with clean fade-out for final muxing
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", ref_video,
            "-t", f"{TOTAL_DURATION:.3f}",
            "-vn",
            "-af", f"afade=t=out:st={TOTAL_DURATION - 0.4:.3f}:d=0.4",
            "-c:a", "aac", "-b:a", "192k",
            aac_path,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    # Extract mono 22050 Hz WAV for beat/onset analysis
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", aac_path,
            "-ac", "1", "-ar", "22050", "-f", "wav",
            wav_path,
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    sr, data = wavfile.read(wav_path)
    y = data.astype(np.float32)
    if y.ndim > 1:
        y = y.mean(axis=1)
    y /= max(np.max(np.abs(y)), 1e-6)

    # Short-time RMS energy onset envelope
    hop = 256
    win = 1024
    n_frames = (len(y) - win) // hop
    rms = np.array([
        np.sqrt(np.mean(y[i * hop : i * hop + win] ** 2))
        for i in range(max(n_frames, 1))
    ])
    flux = np.maximum(0.0, np.diff(rms, prepend=rms[0]))
    times = np.arange(len(flux)) * (hop / sr)

    # Detect intro woodblock clicks (0.0s - 3.25s)
    intro_mask = times <= 3.25
    intro_flux = flux[intro_mask]
    min_dist = int(0.22 * sr / hop)
    peaks, _ = find_peaks(
        intro_flux,
        distance=min_dist,
        prominence=np.percentile(intro_flux, 75) * 0.5,
    )
    intro_clicks = sorted(times[peaks].tolist())
    if len(intro_clicks) >= 8:
        # Pick the 8 strongest clicks, sorted chronologically
        top8 = sorted(peaks, key=lambda p: intro_flux[p], reverse=True)[:8]
        intro_clicks = sorted(times[top8].tolist())
    else:
        # Clean fallback if audio envelope differs
        intro_clicks = np.linspace(0.18, 2.98, 8).tolist()

    # Estimate beat spacing from intro clicks and project main beat grid after 3.2s
    intervals = np.diff(intro_clicks)
    beat_period = float(np.median(intervals)) if len(intervals) else 0.40
    beat_period = max(0.32, min(0.55, beat_period))

    beat_drop = intro_clicks[-1] + beat_period
    if not (2.9 <= beat_drop <= 3.6):
        beat_drop = 3.2

    main_beats = []
    t = beat_drop
    while t <= TOTAL_DURATION:
        main_beats.append(round(t, 3))
        t += beat_period

    print(f"Detected 8 intro clicks: {[round(c, 2) for c in intro_clicks]}")
    print(f"Estimated beat period: {beat_period:.3f}s (~{60.0 / beat_period:.1f} BPM)")
    print(f"Beat drop at: {beat_drop:.3f}s | Total main beats: {len(main_beats)}")
    return aac_path, intro_clicks, beat_drop, beat_period, main_beats


def snap_to_beat(target: float, main_beats: list[float]) -> float:
    return min(main_beats, key=lambda b: abs(b - target))


# =============================================================================
# STEP 2: VIDEO CLIP DECODING (WARM COLOR GRADE + 9:16 CROP)
# =============================================================================
def load_clip_frames(
    video_path: str,
    src_start: float,
    src_end: float,
    num_out_frames: int,
    zoom_crop: float = 1.0,
    x_bias: float = 0.5,
    y_bias: float = 0.5,
    blur_radius: float = 0.0,
    darken: float = 0.0,
) -> list[Image.Image]:
    """
    Decode [src_start, src_end] from video_path with warm cozy color grading,
    aspect-fill crop to 1080x1920, and resample smoothly to num_out_frames.
    """
    duration = max(0.1, src_end - src_start)
    # Apply extra zoom before cropping if requested (e.g., to crop out a cart/pillar)
    scaled_w = int(WIDTH * zoom_crop)
    scaled_h = int(HEIGHT * zoom_crop)
    crop_x = f"(iw-{WIDTH})*{x_bias:.3f}"
    crop_y = f"(ih-{HEIGHT})*{y_bias:.3f}"

    vf = (
        f"scale={scaled_w}:{scaled_h}:force_original_aspect_ratio=increase,"
        f"crop={WIDTH}:{HEIGHT}:{crop_x}:{crop_y},"
        "eq=brightness=0.03:contrast=1.05:saturation=1.08,"
        "colorbalance=rs=0.04:gs=0.015:bs=-0.035"
    )

    cmd = [
        "ffmpeg", "-y",
        "-ss", f"{src_start:.3f}",
        "-t", f"{duration:.3f}",
        "-i", video_path,
        "-an",
        "-vf", vf,
        "-r", str(FPS),
        "-f", "rawvideo",
        "-pix_fmt", "rgb24",
        "-",
    ]
    proc = subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    raw = proc.stdout
    frame_bytes = WIDTH * HEIGHT * 3
    n_src = len(raw) // frame_bytes
    if n_src == 0:
        raise RuntimeError(f"Decoded 0 frames for {video_path} [{src_start}-{src_end}].")

    src_imgs = []
    for i in range(n_src):
        chunk = raw[i * frame_bytes : (i + 1) * frame_bytes]
        img = Image.frombytes("RGB", (WIDTH, HEIGHT), chunk)
        if blur_radius > 0:
            img = img.filter(ImageFilter.GaussianBlur(radius=blur_radius))
        if darken > 0:
            arr = (np.asarray(img, dtype=np.float32) * (1.0 - darken)).clip(0, 255).astype(np.uint8)
            img = Image.fromarray(arr, mode="RGB")
        src_imgs.append(img)

    # Smoothly map source frames onto requested output frame count (slow-mo if needed)
    out_imgs = []
    for k in range(num_out_frames):
        frac = k / max(num_out_frames - 1, 1)
        idx = int(round(frac * (n_src - 1)))
        out_imgs.append(src_imgs[idx])
    return out_imgs


def apply_scale_pulse(img: Image.Image, scale: float) -> Image.Image:
    if abs(scale - 1.0) < 0.001:
        return img
    nw = int(round(WIDTH * scale))
    nh = int(round(HEIGHT * scale))
    resized = img.resize((nw, nh), Image.Resampling.BILINEAR)
    left = (nw - WIDTH) // 2
    top = (nh - HEIGHT) // 2
    return resized.crop((left, top, left + WIDTH, top + HEIGHT))


# =============================================================================
# STEP 3: GRAPHICS, STICKERS, TEXT & SCENE 6 BOOK-PULL ANIMATION
# =============================================================================
def draw_outlined_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    font: ImageFont.FreeTypeFont,
    fill=(255, 255, 255, 255),
    stroke_fill=(18, 18, 18, 255),
    stroke_width: int = 8,
    anchor: str = "mm",
) -> None:
    draw.text(
        xy,
        text,
        font=font,
        fill=fill,
        stroke_width=stroke_width,
        stroke_fill=stroke_fill,
        anchor=anchor,
    )


def draw_caption_pill(
    canvas: Image.Image,
    text: str,
    y_center: int = 1440,
    alpha: float = 1.0,
) -> None:
    """Clean, soothing caption pill inside Instagram Reels safe zone."""
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    font = load_font(54, bold=True)

    # Wrap if needed so text stays well inside left/right safe zones (x: 90..920)
    max_w = 820
    words = text.split()
    lines = []
    curr = ""
    for w in words:
        test = (curr + " " + w).strip()
        if draw.textlength(test, font=font) <= max_w:
            curr = test
        else:
            if curr:
                lines.append(curr)
            curr = w
    if curr:
        lines.append(curr)

    line_h = 68
    block_h = len(lines) * line_h
    block_w = max(draw.textlength(ln, font=font) for ln in lines)

    pad_x, pad_y = 44, 26
    x0 = WIDTH // 2 - block_w / 2 - pad_x
    y0 = y_center - block_h / 2 - pad_y
    x1 = WIDTH // 2 + block_w / 2 + pad_x
    y1 = y_center + block_h / 2 + pad_y

    a_bg = int(175 * clamp01(alpha))
    a_fg = int(255 * clamp01(alpha))
    draw.rounded_rectangle(
        [x0, y0, x1, y1],
        radius=34,
        fill=(24, 19, 16, a_bg),
        outline=(255, 244, 224, int(110 * clamp01(alpha))),
        width=3,
    )

    for idx, ln in enumerate(lines):
        ly = y_center - block_h / 2 + idx * line_h + line_h / 2 - 4
        draw.text((WIDTH // 2, ly), ln, font=font, fill=(255, 250, 242, a_fg), anchor="mm")

    canvas.alpha_composite(overlay)


def draw_vignette(canvas: Image.Image, strength: float = 0.35) -> None:
    overlay = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    steps = 18
    for i in range(steps):
        frac = i / steps
        alpha = int(255 * strength * ((1.0 - frac) ** 2))
        margin_x = int(WIDTH * 0.22 * frac)
        margin_y = int(HEIGHT * 0.16 * frac)
        draw.rectangle(
            [margin_x, margin_y, WIDTH - margin_x, HEIGHT - margin_y],
            outline=(15, 10, 8, alpha),
            width=max(2, int(28 / steps * 2)),
        )
    canvas.alpha_composite(overlay)


def render_sticker_hand_pointer() -> Image.Image:
    """
    High-res (2x supersampled) friendly white-outlined sticker hand pointing left/up
    for the Scene 1 'Move Your Thumb to the Beat' intro.
    """
    w, h = 640, 440
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    skin = (242, 198, 164, 255)
    skin_shade = (224, 174, 138, 255)
    cuff = (122, 28, 36, 255)  # NBHS maroon sleeve
    outline_dark = (45, 28, 22, 255)
    sticker_white = (255, 255, 255, 255)

    def draw_hand_shapes(offset_expand: int, fill_override=None):
        e = offset_expand
        # Sleeve / wrist on right
        draw.rounded_rectangle(
            [455 - e, 150 - e, 635 + e, 310 + e],
            radius=36 + e,
            fill=fill_override or cuff,
        )
        # Palm
        draw.rounded_rectangle(
            [215 - e, 140 - e, 480 + e, 325 + e],
            radius=75 + e,
            fill=fill_override or skin,
        )
        # Extended thumb pointing up-left
        draw.rounded_rectangle(
            [220 - e, 52 - e, 318 + e, 185 + e],
            radius=46 + e,
            fill=fill_override or skin,
        )
        # Index finger pointing left
        draw.rounded_rectangle(
            [48 - e, 146 - e, 285 + e, 222 + e],
            radius=38 + e,
            fill=fill_override or skin,
        )
        # Curled middle/ring/pinky fingers
        for fy in (216, 254, 288):
            draw.rounded_rectangle(
                [145 - e, fy - e, 258 + e, fy + 44 + e],
                radius=22 + e,
                fill=fill_override or skin_shade,
            )

    # Thick white sticker border
    draw_hand_shapes(18, fill_override=sticker_white)
    # Crisp dark inner outline
    draw_hand_shapes(4, fill_override=outline_dark)
    # Actual colored shapes
    draw_hand_shapes(0, fill_override=None)

    # Subtle knuckle lines & gold cuff stripe
    draw.rectangle([476, 154, 496, 306], fill=(230, 185, 78, 255))
    draw.arc([242, 74, 296, 128], start=190, end=350, fill=outline_dark, width=5)

    return img.resize((w // 2, h // 2), Image.Resampling.LANCZOS)


def render_mini_book_badge() -> Image.Image:
    """Small white-outlined open book icon that gently bounces in the safe zone."""
    s = 180
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # White sticker halo
    draw.rounded_rectangle([14, 34, 166, 148], radius=24, fill=(255, 255, 255, 245))
    # Maroon cover base
    draw.rounded_rectangle([24, 46, 156, 138], radius=16, fill=(122, 28, 36, 255))
    # Left & right cream pages
    draw.rounded_rectangle([32, 52, 88, 128], radius=10, fill=(255, 249, 236, 255))
    draw.rounded_rectangle([92, 52, 148, 128], radius=10, fill=(255, 249, 236, 255))
    # Page text lines
    for y in (68, 84, 100, 114):
        draw.line([(42, y), (78, y)], fill=(170, 155, 138, 255), width=4)
        draw.line([(102, y), (138, y)], fill=(170, 155, 138, 255), width=4)
    # Center spine crease
    draw.line([(90, 50), (90, 132)], fill=(122, 28, 36, 255), width=5)

    return img.resize((92, 92), Image.Resampling.LANCZOS)


def draw_sparkle(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, alpha: int) -> None:
    if r <= 1 or alpha <= 0:
        return
    pts = [
        (cx, cy - r),
        (cx + r * 0.28, cy - r * 0.28),
        (cx + r, cy),
        (cx + r * 0.28, cy + r * 0.28),
        (cx, cy + r),
        (cx - r * 0.28, cy + r * 0.28),
        (cx - r, cy),
        (cx - r * 0.28, cy - r * 0.28),
    ]
    draw.polygon(pts, fill=(255, 236, 160, alpha))


def render_scene6_book_pull_overlay(progress: float) -> Image.Image:
    """
    2D vector/sticker animation of an illustrated hand reaching in, gripping the
    center NBHS hero book off a wooden shelf, and pulling it smoothly toward the viewer.
    Rendered at 1080x1920 RGBA (with 2x supersampled sub-elements for crisp anti-aliasing).
    """
    canvas = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
    # Work inside a centered 920x920 stage at 2x resolution for crisp vector quality
    stage_w, stage_h = 920, 920
    S = 2
    hi = Image.new("RGBA", (stage_w * S, stage_h * S), (0, 0, 0, 0))
    draw = ImageDraw.Draw(hi)

    shelf_y = 650 * S
    shelf_left = 70 * S
    shelf_right = 850 * S

    # --- 1. Wooden shelf with sticker outline & drop shadow ---
    draw.rounded_rectangle(
        [shelf_left + 8 * S, shelf_y + 14 * S, shelf_right + 8 * S, shelf_y + 62 * S],
        radius=16 * S,
        fill=(10, 8, 6, 110),
    )
    draw.rounded_rectangle(
        [shelf_left - 8 * S, shelf_y - 8 * S, shelf_right + 8 * S, shelf_y + 56 * S],
        radius=20 * S,
        fill=(255, 255, 255, 245),
    )
    draw.rounded_rectangle(
        [shelf_left, shelf_y, shelf_right, shelf_y + 48 * S],
        radius=14 * S,
        fill=(136, 88, 52, 255),
        outline=(74, 44, 24, 255),
        width=4 * S,
    )
    # Warm wood highlight strip
    draw.rounded_rectangle(
        [shelf_left + 12 * S, shelf_y + 6 * S, shelf_right - 12 * S, shelf_y + 16 * S],
        radius=5 * S,
        fill=(172, 118, 76, 200),
    )

    # --- 2. Row of standing books on the shelf (leaving gap for center hero book) ---
    books = [
        # (x_left, width, height, body_color, accent_color)
        (115, 76, 275, (72, 108, 92), (222, 205, 165)),    # Sage green
        (198, 84, 305, (64, 86, 118), (235, 212, 152)),    # Slate blue
        (289, 72, 260, (186, 114, 76), (250, 238, 210)),   # Terracotta
        # Hero book slot: x = 370..464 (width 94, height 330)
        (476, 78, 285, (194, 152, 68), (68, 48, 26)),      # Mustard gold
        (561, 88, 310, (78, 64, 102), (236, 220, 184)),    # Plum
        (656, 74, 268, (54, 102, 110), (242, 232, 205)),   # Deep teal
        (737, 70, 290, (148, 92, 74), (245, 228, 192)),    # Warm sienna
    ]

    for bx, bw, bh, col, acc in books:
        x0, y0 = bx * S, shelf_y - bh * S
        x1, y1 = (bx + bw) * S, shelf_y
        # White sticker backing
        draw.rounded_rectangle(
            [x0 - 6 * S, y0 - 6 * S, x1 + 6 * S, y1 + 2 * S],
            radius=14 * S,
            fill=(255, 255, 255, 240),
        )
        # Book spine body
        draw.rounded_rectangle(
            [x0, y0, x1, y1],
            radius=10 * S,
            fill=(*col, 255),
            outline=(38, 28, 24, 255),
            width=4 * S,
        )
        # Decorative horizontal spine bands
        draw.rectangle([x0 + 6 * S, y0 + 28 * S, x1 - 6 * S, y0 + 42 * S], fill=(*acc, 230))
        draw.rectangle([x0 + 6 * S, y1 - 44 * S, x1 - 6 * S, y1 - 30 * S], fill=(*acc, 230))
        # Subtle spine sheen
        draw.rectangle([x0 + 10 * S, y0 + 10 * S, x0 + 20 * S, y1 - 10 * S], fill=(255, 255, 255, 45))

    # --- 3. Animation Phases for Hero Book + Hand ---
    # Phase A (0.00 -> 0.28): Hand reaches in from right/bottom toward hero book top
    # Phase B (0.28 -> 0.54): Fingers grip top of spine & tilt/lift book out of slot
    # Phase C (0.54 -> 0.86): Book glides forward & scales up into front-cover hero view
    # Phase D (0.86 -> 1.00): Gentle settle with sparkles
    p_reach = ease_out_cubic(progress / 0.28)
    p_lift = ease_in_out_cubic((progress - 0.28) / 0.26)
    p_pull = ease_out_cubic((progress - 0.54) / 0.32)
    p_settle = ease_out_cubic((progress - 0.86) / 0.14)

    # Subtle dark slot behind hero book once lifted
    if p_lift > 0.05:
        slot_alpha = int(125 * clamp01(p_lift))
        draw.rounded_rectangle(
            [372 * S, shelf_y - 322 * S, 464 * S, shelf_y],
            radius=8 * S,
            fill=(24, 18, 16, slot_alpha),
        )

    # Hero book geometry & morph (spine -> front cover showcase as pulled toward viewer)
    book_cx = (418 + 32 * p_pull) * S
    book_cy = (shelf_y / S - 165 - 48 * p_lift - 75 * p_pull + 10 * p_settle) * S
    book_w = (96 + 174 * p_pull) * S
    book_h = (330 + 60 * p_pull) * S
    book_angle = -9.0 * p_lift + 3.0 * p_pull  # slight playful tilt

    # Build hero book on its own RGBA tile so it rotates smoothly
    tile_s = int(620 * S)
    book_tile = Image.new("RGBA", (tile_s, tile_s), (0, 0, 0, 0))
    bd = ImageDraw.Draw(book_tile)
    tc = tile_s // 2
    bx0, by0 = tc - book_w / 2, tc - book_h / 2
    bx1, by1 = tc + book_w / 2, tc + book_h / 2

    # Warm golden glow as it lifts and pulls forward
    glow_strength = clamp01(p_lift * 0.6 + p_pull * 0.8)
    if glow_strength > 0.05:
        for g in (34, 22, 12):
            bd.rounded_rectangle(
                [bx0 - g * S, by0 - g * S, bx1 + g * S, by1 + g * S],
                radius=(22 + g) * S,
                fill=(255, 224, 140, int(36 * glow_strength)),
            )

    # Soft drop shadow once lifted forward
    if p_pull > 0.02:
        sh = int(18 * p_pull * S)
        bd.rounded_rectangle(
            [bx0 + sh, by0 + sh + 8 * S, bx1 + sh, by1 + sh + 8 * S],
            radius=18 * S,
            fill=(12, 8, 8, int(115 * p_pull)),
        )

    # Thick white sticker outline
    bd.rounded_rectangle(
        [bx0 - 9 * S, by0 - 9 * S, bx1 + 9 * S, by1 + 9 * S],
        radius=20 * S,
        fill=(255, 255, 255, 250),
    )

    # Cream page edge on right side as front cover reveals
    if p_pull > 0.15:
        page_w = int(18 * p_pull * S)
        bd.rounded_rectangle(
            [bx1 - page_w - 6 * S, by0 + 10 * S, bx1 + 2 * S, by1 - 10 * S],
            radius=8 * S,
            fill=(248, 240, 222, 255),
            outline=(180, 165, 140, 255),
            width=2 * S,
        )

    # Hero maroon cover
    cover_right = bx1 - int(12 * p_pull * S)
    bd.rounded_rectangle(
        [bx0, by0, cover_right, by1],
        radius=14 * S,
        fill=(128, 28, 38, 255),
        outline=(52, 14, 18, 255),
        width=5 * S,
    )
    # Spine crease on left side
    bd.line(
        [(bx0 + 22 * S, by0 + 8 * S), (bx0 + 22 * S, by1 - 8 * S)],
        fill=(88, 18, 24, 220),
        width=4 * S,
    )

    # Gold trim bands & cover lettering
    gold = (240, 198, 92, 255)
    bd.rectangle([bx0 + 14 * S, by0 + 30 * S, cover_right - 14 * S, by0 + 44 * S], fill=gold)
    bd.rectangle([bx0 + 14 * S, by1 - 46 * S, cover_right - 14 * S, by1 - 32 * S], fill=gold)

    if p_pull > 0.35:
        txt_alpha = int(255 * clamp01((p_pull - 0.35) / 0.4))
        f_title = load_font(int(48 * S), bold=True)
        f_sub = load_font(int(24 * S), bold=True)
        center_x = (bx0 + 22 * S + cover_right) / 2
        bd.text((center_x, tc - 24 * S), "NBHS", font=f_title, fill=(248, 214, 120, txt_alpha), anchor="mm")
        bd.text((center_x, tc + 28 * S), "READS", font=f_sub, fill=(255, 244, 220, txt_alpha), anchor="mm")

    book_rot = book_tile.rotate(book_angle, resample=Image.Resampling.BICUBIC)
    hi.alpha_composite(book_rot, (int(book_cx - tile_s // 2), int(book_cy - tile_s // 2)))

    # --- 4. Illustrated Hand Reaching, Gripping, and Pulling ---
    # Target anchor: top-right corner of hero book while gripping
    hx_start, hy_start = 890 * S, 640 * S
    hx_grip = book_cx + book_w * 0.36
    hy_grip = book_cy - book_h * 0.42

    if progress < 0.28:
        hx = hx_start + (hx_grip - hx_start) * p_reach
        hy = hy_start + (hy_grip - hy_start) * p_reach
        hand_angle = 22.0 * (1.0 - p_reach)
    else:
        # Follow the book smoothly as it lifts & pulls forward, then relax slightly at end
        hx = hx_grip + 38 * S * p_settle
        hy = hy_grip + 28 * S * p_settle
        hand_angle = -6.0 * p_lift + 8.0 * p_settle

    hand_tile_s = 560 * S
    hand_tile = Image.new("RGBA", (hand_tile_s, hand_tile_s), (0, 0, 0, 0))
    hd = ImageDraw.Draw(hand_tile)
    hc = hand_tile_s // 2

    skin = (242, 198, 164, 255)
    skin_shade = (224, 174, 138, 255)
    cuff = (122, 28, 36, 255)
    dark = (45, 28, 22, 255)
    white = (255, 255, 255, 250)

    def draw_pull_hand(exp: int, override=None):
        e = exp * S
        # Forearm/cuff extending right-down
        hd.rounded_rectangle(
            [hc + 100 * S - e, hc - 10 * S - e, hc + 265 * S + e, hc + 100 * S + e],
            radius=28 * S + e,
            fill=override or cuff,
        )
        # Palm
        hd.rounded_rectangle(
            [hc - 25 * S - e, hc - 30 * S - e, hc + 125 * S + e, hc + 105 * S + e],
            radius=48 * S + e,
            fill=override or skin,
        )
        # Index & middle fingers gripping over the top of the book spine
        hd.rounded_rectangle(
            [hc - 95 * S - e, hc - 36 * S - e, hc + 28 * S + e, hc + 16 * S + e],
            radius=24 * S + e,
            fill=override or skin,
        )
        hd.rounded_rectangle(
            [hc - 78 * S - e, hc + 10 * S - e, hc + 18 * S + e, hc + 56 * S + e],
            radius=22 * S + e,
            fill=override or skin_shade,
        )
        # Thumb pinching from front-bottom
        hd.rounded_rectangle(
            [hc - 62 * S - e, hc + 54 * S - e, hc + 32 * S + e, hc + 102 * S + e],
            radius=22 * S + e,
            fill=override or skin,
        )

    draw_pull_hand(10, override=white)
    draw_pull_hand(3, override=dark)
    draw_pull_hand(0, override=None)
    # Gold cuff accent
    hd.rectangle([hc + 115 * S, hc - 6 * S, hc + 129 * S, hc + 96 * S], fill=(235, 192, 85, 255))

    hand_rot = hand_tile.rotate(hand_angle, resample=Image.Resampling.BICUBIC)
    hi.alpha_composite(hand_rot, (int(hx - hand_tile_s // 2), int(hy - hand_tile_s // 2)))

    # --- 5. Cozy Golden Sparkle Burst during Pull ---
    if progress > 0.56:
        sp = clamp01((progress - 0.56) / 0.34)
        fade = 1.0 - clamp01((progress - 0.88) / 0.12)
        sp_alpha = int(245 * math.sin(sp * math.pi * 0.85) * fade)
        sparkles = [
            (book_cx - book_w * 0.58, book_cy - book_h * 0.50, 26 * S * sp),
            (book_cx + book_w * 0.55, book_cy - book_h * 0.56, 20 * S * sp),
            (book_cx - book_w * 0.62, book_cy + book_h * 0.25, 16 * S * sp),
        ]
        for sx, sy, sr in sparkles:
            draw_sparkle(draw, sx, sy, sr, sp_alpha)

    stage_final = hi.resize((stage_w, stage_h), Image.Resampling.LANCZOS)
    canvas.alpha_composite(stage_final, ((WIDTH - stage_w) // 2, 430))
    return canvas


# =============================================================================
# STEP 4: SCENE RENDERERS
# =============================================================================
def build_reel() -> None:
    for f in (MEDIA_VIDEO, REFERENCE_VIDEO):
        if not os.path.exists(f):
            raise FileNotFoundError(f"Required input file not found: {f}")

    with tempfile.TemporaryDirectory() as tmpdir:
        aac_path, intro_clicks, beat_drop, beat_period, main_beats = (
            extract_audio_and_detect_beats(REFERENCE_VIDEO, tmpdir)
        )

        # Beat-snapped scene timeline (total = 25.0s)
        t_intro_end = beat_drop                           # ~3.2s
        t_s2a_end = snap_to_beat(4.6, main_beats)         # Doors -> Fairy lights
        t_s2b_end = snap_to_beat(6.2, main_beats)         # Fairy lights -> Quiet tables
        t_s3a_end = snap_to_beat(8.3, main_beats)         # Quiet tables
        t_s3b_end = snap_to_beat(10.5, main_beats)        # Sunlit columns/tables
        t_s4a_end = snap_to_beat(12.2, main_beats)        # Tall bookshelves 1
        t_s4b_end = snap_to_beat(13.8, main_beats)        # Tall bookshelves 2
        t_s4c_end = snap_to_beat(15.5, main_beats)        # Sunlit book aisle
        t_s5a_end = snap_to_beat(17.7, main_beats)        # Back window tables
        t_s5b_end = snap_to_beat(19.9, main_beats)        # Maroon window armchairs
        t_s6_end = snap_to_beat(22.2, main_beats)         # Animated hand pulling book
        t_end = TOTAL_DURATION                            # 25.0s CTA card

        # Verified 100% student-accessible segments (zero staff desk/circulation footage)
        segments = [
            # (label, out_start, out_end, src_start, src_end, opts)
            ("Scene 1: Intro Hook", 0.0, t_intro_end, 0.0, 0.9,
             {"blur": 12.0, "darken": 0.28, "mode": "intro"}),
            ("Scene 2A: Doors", t_intro_end, t_s2a_end, 0.0, 1.1,
             {"caption": "Need a break from the hallway noise?", "zoom_in": 0.07}),
            ("Scene 2B: Fairy Lights", t_s2a_end, t_s2b_end, 15.6, 17.1,
             {"caption": "Step into quiet.", "zoom_crop": 1.20, "x_bias": 0.65, "y_bias": 0.25}),
            ("Scene 3A: Quiet Tables", t_s2b_end, t_s3a_end, 17.8, 19.3,
             {"caption": "Soft lights. Quiet tables."}),
            ("Scene 3B: Sunlit Space", t_s3a_end, t_s3b_end, 19.3, 20.9,
             {"caption": "A calm space to reset."}),
            ("Scene 4A: Bookshelves 1", t_s3b_end, t_s4a_end, 31.6, 32.8,
             {"caption": "Browse the shelves."}),
            ("Scene 4B: Bookshelves 2", t_s4a_end, t_s4b_end, 51.6, 52.4,
             {"caption": "Find your next read.", "zoom_crop": 1.25, "x_bias": 0.95, "y_bias": 0.45}),
            ("Scene 4C: Book Aisle", t_s4b_end, t_s4c_end, 52.3, 53.1,
             {"caption": "Fiction. Graphic novels. Nonfiction.", "zoom_crop": 1.28, "x_bias": 0.98, "y_bias": 0.45}),
            ("Scene 5A: Window Tables", t_s4c_end, t_s5a_end, 46.2, 47.7,
             {"caption": "Grab a cozy chair by the window."}),
            ("Scene 5B: Maroon Armchairs", t_s5a_end, t_s5b_end, 47.9, 49.8,
             {"caption": "Read. Study. Unwind."}),
            ("Scene 6: Book Pull Animation", t_s5b_end, t_s6_end, 52.1, 53.1,
             {"caption": "Pick a book & check it out today.", "blur": 5.0, "darken": 0.25,
              "zoom_crop": 1.30, "x_bias": 0.98, "y_bias": 0.45, "mode": "book_pull"}),
            ("Scene 7: CTA End Card", t_s6_end, t_end, 48.4, 49.4,
             {"blur": 10.0, "darken": 0.45, "mode": "cta"}),
        ]

        # Enforce zero excluded frames before rendering
        for label, _, _, s0, s1, _ in segments:
            assert_student_area_only(s0, s1, label)
        print("Verified: 0 frames overlap excluded circulation desk / staff areas.")

        # Pre-render reusable stickers & fonts
        hand_sticker = render_sticker_hand_pointer()
        mini_book = render_mini_book_badge()
        font_hook = load_font(86, bold=True)
        font_hook_sub = load_font(54, bold=True)
        font_cta_title = load_font(82, bold=True)
        font_cta_sub = load_font(48, bold=False)
        font_cta_btn = load_font(44, bold=True)
        font_handle = load_font(38, bold=True)

        # Open FFmpeg output encoder pipe
        total_frames = int(round(TOTAL_DURATION * FPS))
        ffmpeg_out = subprocess.Popen(
            [
                "ffmpeg", "-y",
                "-f", "rawvideo",
                "-vcodec", "rawvideo",
                "-pix_fmt", "rgb24",
                "-s", f"{WIDTH}x{HEIGHT}",
                "-r", str(FPS),
                "-i", "-",
                "-i", aac_path,
                "-map", "0:v:0",
                "-map", "1:a:0",
                "-c:v", "libx264",
                "-pix_fmt", "yuv420p",
                "-crf", "18",
                "-preset", "medium",
                "-movflags", "+faststart",
                "-c:a", "copy",
                "-shortest",
                OUTPUT_VIDEO,
            ],
            stdin=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )

        # Pick 16 evenly spaced frame indices for the 4x4 visual preview grid
        grid_indices = set(np.linspace(5, total_frames - 5, 16, dtype=int).tolist())
        grid_samples: list[Image.Image] = []

        global_frame = 0
        for seg_idx, (label, t0, t1, src0, src1, opts) in enumerate(segments):
            f_start = int(round(t0 * FPS))
            f_end = int(round(t1 * FPS)) if seg_idx < len(segments) - 1 else total_frames
            n_frames = max(1, f_end - f_start)
            print(f"Rendering {label:30s} | {t0:5.2f}s -> {t1:5.2f}s ({n_frames} frames)")

            clips = load_clip_frames(
                MEDIA_VIDEO,
                src_start=src0,
                src_end=src1,
                num_out_frames=n_frames,
                zoom_crop=opts.get("zoom_crop", 1.0),
                x_bias=opts.get("x_bias", 0.5),
                y_bias=opts.get("y_bias", 0.5),
                blur_radius=opts.get("blur", 0.0),
                darken=opts.get("darken", 0.0),
            )

            mode = opts.get("mode", "tour")
            caption = opts.get("caption", "")

            for local_i in range(n_frames):
                t_now = (f_start + local_i) / FPS
                prog = local_i / max(n_frames - 1, 1)
                base = clips[local_i]

                # Gentle beat-synced pulse for tour clips
                if mode == "tour":
                    beat_phase = ((t_now - beat_drop) / beat_period) % 1.0
                    pulse = 1.0 + 0.025 * math.exp(-beat_phase * 5.5)
                    extra_zoom = opts.get("zoom_in", 0.02) * prog
                    base = apply_scale_pulse(base, pulse + extra_zoom)
                elif mode == "cta":
                    base = apply_scale_pulse(base, 1.0 + 0.05 * prog)

                frame = base.convert("RGBA")

                if mode == "intro":
                    draw_vignette(frame, strength=0.35)
                    d = ImageDraw.Draw(frame)

                    # Centered upper-third hook text (inside IG safe zone)
                    draw_outlined_text(d, (WIDTH // 2, 370), "MOVE YOUR THUMB", font_hook, stroke_width=10)
                    draw_outlined_text(d, (WIDTH // 2, 470), "TO THE BEAT", font_hook, stroke_width=10)

                    sub_txt = "NBHS MEDIA CENTER"
                    draw_outlined_text(d, (WIDTH // 2, 565), sub_txt, font_hook_sub, stroke_width=8)
                    sub_w = d.textlength(sub_txt, font=font_hook_sub)
                    d.line(
                        [(WIDTH // 2 - sub_w / 2, 602), (WIDTH // 2 + sub_w / 2, 602)],
                        fill=(255, 255, 255, 255),
                        width=6,
                    )

                    # Bouncing sticker hand synced strictly to the 8 detected intro clicks
                    bounce_offset = 0.0
                    for click_t in intro_clicks:
                        dt = t_now - click_t
                        if -0.05 <= dt <= 0.24:
                            # Crisp upward-then-downward tap bounce
                            phase = clamp01((dt + 0.05) / 0.29)
                            bounce_offset = max(bounce_offset, math.sin(phase * math.pi))

                    hx = WIDTH - hand_sticker.width - 10
                    hy = int(1080 - 145 * bounce_offset)
                    frame.alpha_composite(hand_sticker, (hx, hy))

                elif mode == "tour":
                    # Smooth fade-in on caption pill
                    cap_alpha = ease_out_cubic(min(1.0, local_i / 6.0))
                    if caption:
                        draw_caption_pill(frame, caption, y_center=1430, alpha=cap_alpha)

                    # Small unobtrusive bouncing book icon in bottom-right safe zone
                    beat_phase = ((t_now - beat_drop) / beat_period) % 1.0
                    hop_y = int(20 * math.exp(-beat_phase * 5.0))
                    frame.alpha_composite(mini_book, (WIDTH - 195, 1265 - hop_y))

                elif mode == "book_pull":
                    # Layer the 2D vector hand pulling a book off the shelf
                    overlay = render_scene6_book_pull_overlay(prog)
                    frame.alpha_composite(overlay)
                    cap_alpha = ease_out_cubic(min(1.0, local_i / 7.0))
                    draw_caption_pill(frame, caption, y_center=1445, alpha=cap_alpha)

                elif mode == "cta":
                    draw_vignette(frame, strength=0.45)
                    ov = Image.new("RGBA", (WIDTH, HEIGHT), (0, 0, 0, 0))
                    d = ImageDraw.Draw(ov)
                    fade = ease_out_cubic(min(1.0, local_i / 10.0))
                    a = int(255 * fade)

                    # Header
                    draw_outlined_text(
                        d, (WIDTH // 2, 740), "NBHS MEDIA CENTER",
                        font_cta_title,
                        fill=(255, 250, 240, a),
                        stroke_fill=(28, 16, 14, a),
                        stroke_width=8,
                    )
                    # Subhead
                    d.text(
                        (WIDTH // 2, 845),
                        "Quiet.  Soothing.  Yours.",
                        font=font_cta_sub,
                        fill=(248, 224, 174, a),
                        anchor="mm",
                    )

                    # Warm maroon CTA pill button
                    btn_text = "Come read & check out a book"
                    bw = d.textlength(btn_text, font=font_cta_btn) + 96
                    bh = 104
                    bx0, by0 = WIDTH // 2 - bw / 2, 955
                    d.rounded_rectangle(
                        [bx0, by0, bx0 + bw, by0 + bh],
                        radius=52,
                        fill=(128, 28, 38, int(240 * fade)),
                        outline=(245, 206, 114, a),
                        width=5,
                    )
                    d.text(
                        (WIDTH // 2, by0 + bh / 2 - 2),
                        btn_text,
                        font=font_cta_btn,
                        fill=(255, 252, 245, a),
                        anchor="mm",
                    )

                    # Optional Instagram handle
                    if IG_HANDLE.strip():
                        d.text(
                            (WIDTH // 2, 1135),
                            IG_HANDLE.strip(),
                            font=font_handle,
                            fill=(255, 255, 255, int(225 * fade)),
                            anchor="mm",
                        )

                    # Gentle sparkles near header
                    sp_pulse = 0.65 + 0.35 * math.sin(t_now * 5.0)
                    draw_sparkle(d, 210, 690, 20 * sp_pulse, int(210 * fade))
                    draw_sparkle(d, 870, 705, 16 * sp_pulse, int(210 * fade))
                    frame.alpha_composite(ov)

                rgb = frame.convert("RGB")
                ffmpeg_out.stdin.write(rgb.tobytes())

                if global_frame in grid_indices:
                    thumb = rgb.resize((270, 480), Image.Resampling.LANCZOS)
                    td = ImageDraw.Draw(thumb)
                    td.rectangle([0, 0, 125, 34], fill=(0, 0, 0))
                    td.text((8, 6), f"{t_now:05.2f}s", fill=(255, 255, 255))
                    grid_samples.append(thumb)

                global_frame += 1

            # Free clip buffer before next scene
            del clips

        ffmpeg_out.stdin.close()
        rc = ffmpeg_out.wait()
        if rc != 0:
            raise RuntimeError(f"FFmpeg encoding failed with exit code {rc}.")

        # Save 4x4 visual verification grid
        if grid_samples:
            gw, gh = 270 * 4, 480 * 4
            grid = Image.new("RGB", (gw, gh), (20, 20, 20))
            for idx, th in enumerate(grid_samples[:16]):
                r, c = divmod(idx, 4)
                grid.paste(th, (c * 270, r * 480))
            grid.save(PREVIEW_GRID)
            print(f"Saved visual inspection grid: {PREVIEW_GRID}")

        print(f"Done! Exported final Instagram Reel: {OUTPUT_VIDEO}")


if __name__ == "__main__":
    build_reel()
