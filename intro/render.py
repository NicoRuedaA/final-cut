"""Render the FINAL CUT intro frames (960x720, 4:3).

Usage:
    python render.py stream          # raw RGB24 frames to stdout (pipe into ffmpeg)
    python render.py preview T [T..] # save PNG stills to previews/
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from timeline import *  # noqa: F401,F403

W, H, S = 960, 720, 2
SUP = "/System/Library/Fonts/Supplemental/"

CREAM = (241, 232, 208)
PAPER = (228, 216, 188)
WHITE = (252, 248, 236)
MINT = (170, 212, 188)
MINT_D = (122, 172, 150)
BUTTER = (246, 214, 124)
TEAL = (82, 138, 138)
TEAL_D = (44, 82, 86)
NIGHT = (30, 52, 58)
RED = (196, 62, 50)
INK = (38, 42, 42)
PEACH = (236, 198, 164)
GOLD = (224, 174, 56)

# --------------------------------------------------------------------------- helpers

_fonts = {}


def font(file, size, idx=0):
    key = (file, size, idx)
    if key not in _fonts:
        path = file if file.startswith("/") else SUP + file
        _fonts[key] = ImageFont.truetype(path, int(size * S), index=idx)
    return _fonts[key]


def headline(size):
    return font("Futura.ttc", size, 4)


def futura_bold(size):
    return font("Futura.ttc", size, 2)


def rockwell(size):
    return font("Rockwell.ttc", size, 2)


def mono(size):
    return font("/System/Library/Fonts/Menlo.ttc", size, 1)


def clamp01(x):
    return max(0.0, min(1.0, x))


def seg(t, a, b):
    return clamp01((t - a) / (b - a))


def ease(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def back_out(x, k=2.2):
    x = clamp01(x) - 1
    return 1 + x * x * ((k + 1) * x + k)


def lerp(a, b, x):
    return a + (b - a) * x


def mix(c1, c2, x):
    return tuple(int(round(lerp(a, b, x))) for a, b in zip(c1, c2))


class Pen:
    """Supersampled drawing surface addressed in base 960x720 coordinates."""

    def __init__(self, bg, mode="RGB"):
        self.im = Image.new(mode, (W * S, H * S), bg)
        self.d = ImageDraw.Draw(self.im)

    @staticmethod
    def _w(w):
        return max(1, int(round(w * S))) if w else 1

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, w=0, r=0):
        box = [x0 * S, y0 * S, x1 * S, y1 * S]
        if r:
            self.d.rounded_rectangle(box, radius=r * S, fill=fill, outline=outline, width=self._w(w))
        else:
            self.d.rectangle(box, fill=fill, outline=outline, width=self._w(w))

    def ellipse(self, cx, cy, rx, ry, fill=None, outline=None, w=0):
        self.d.ellipse([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S],
                       fill=fill, outline=outline, width=self._w(w))

    def circle(self, cx, cy, r, **kw):
        self.ellipse(cx, cy, r, r, **kw)

    def poly(self, pts, fill=None, outline=None, w=0):
        self.d.polygon([(x * S, y * S) for x, y in pts], fill=fill, outline=outline, width=self._w(w))

    def line(self, pts, fill, w):
        self.d.line([(x * S, y * S) for x, y in pts], fill=fill, width=self._w(w), joint="curve")

    def arc(self, cx, cy, rx, ry, a0, a1, fill, w):
        self.d.arc([(cx - rx) * S, (cy - ry) * S, (cx + rx) * S, (cy + ry) * S], a0, a1,
                   fill=fill, width=self._w(w))

    def pie(self, cx, cy, r, a0, a1, fill):
        self.d.pieslice([(cx - r) * S, (cy - r) * S, (cx + r) * S, (cy + r) * S], a0, a1, fill=fill)

    def text(self, x, y, s, f, fill, anchor="mm", track=0):
        if not track:
            self.d.text((x * S, y * S), s, font=f, fill=fill, anchor=anchor)
            return
        widths = [f.getlength(c) for c in s]
        total = sum(widths) + track * S * (len(s) - 1)
        cx = x * S - total / 2 if anchor[0] == "m" else x * S
        for c, wd in zip(s, widths):
            self.d.text((cx, y * S), c, font=f, fill=fill, anchor="l" + anchor[1])
            cx += wd + track * S

    def composite(self, layer):
        self.im = Image.alpha_composite(self.im.convert("RGBA"), layer.im).convert("RGB")
        self.d = ImageDraw.Draw(self.im)

    def paste(self, sprite, cx, cy):
        self.im.paste(sprite, (int(cx * S - sprite.width / 2), int(cy * S - sprite.height / 2)), sprite)

    def result(self):
        return self.im.resize((W, H), Image.LANCZOS)


def star_pts(cx, cy, ro, ri, rot=-90):
    pts = []
    for i in range(10):
        r = ro if i % 2 == 0 else ri
        a = math.radians(rot + i * 36)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def diagram_bg(p, color=CREAM):
    p.rect(0, 0, W, H, fill=color)
    grid = mix(color, TEAL, 0.10)
    for gx in range(0, W + 1, 40):
        p.line([(gx, 0), (gx, H)], grid, 1)
    for gy in range(0, H + 1, 40):
        p.line([(0, gy), (W, gy)], grid, 1)


# --------------------------------------------------------------------------- characters

def shoes(p, x, y, s, color=INK):
    for lx in (-13, 13):
        p.ellipse(x + lx * s, y - 4 * s, 12 * s, 6.5 * s, fill=color)


def employee(p, x, y, s=1.0, arm=0.0, left_arm=0.0, body=TEAL, bob=0.0, silhouette=False):
    """Flat cel-style employee standing with feet at (x, y)."""
    skin = INK if silhouette else PEACH
    if silhouette:
        body = INK

    def P(dx, dy):
        return (x + dx * s, y + (dy - bob) * s)

    lw = 3 * s
    for lx in (-10, 10):
        p.rect(*P(lx - 6, -46), *P(lx + 6, -6), fill=INK)
    for lx in (-13, 13):
        cx, cy = P(lx, -4)
        p.ellipse(cx, cy, 12 * s, 6.5 * s, fill=INK)
    p.rect(*P(-28, -114), *P(28, -40), fill=body, outline=INK, w=lw, r=14 * s)
    if not silhouette:
        p.line([P(-26, -54), P(26, -54)], INK, 2 * s)
        p.rect(*P(7, -98), *P(20, -82), fill=WHITE, outline=INK, w=1.5 * s)
        p.rect(*P(7, -98), *P(20, -93), fill=RED)

    def limb(theta_deg, side):
        sh = P(24 * side, -104)
        th = math.radians(theta_deg)
        end = (sh[0] + side * math.sin(th) * 44 * s, sh[1] + math.cos(th) * 44 * s)
        p.line([sh, end], INK, 13 * s)
        p.line([sh, end], body, 7 * s)
        p.circle(*end, 7 * s, fill=skin, outline=INK, w=2 * s)
        return end

    limb(left_arm + 12, -1)
    hand = limb(arm + 12, 1)
    p.rect(*P(-7, -122), *P(7, -110), fill=skin, outline=INK, w=2 * s)
    hx, hy = P(0, -142)
    p.circle(hx, hy, 27 * s, fill=skin, outline=INK, w=lw)
    p.rect(*P(-25, -174), *P(25, -152), fill=INK if silhouette else BUTTER, outline=INK, w=lw, r=10 * s)
    p.line([P(-30, -153), P(36, -153)], INK, 4 * s)
    if not silhouette:
        for ex in (-9, 9):
            p.circle(*P(ex, -142), 3.2 * s, fill=INK)
        for cx in (-17, 17):
            p.circle(*P(cx, -131), 4.5 * s, fill=(232, 156, 140))
        p.arc(*P(0, -137), 12 * s, 9 * s, 20, 160, INK, 3 * s)
    return hand


def robodog(p, x, y, s=1.0, look=0.0, jerk=0.0, alert=False):
    """Chunky retro robot dog facing right. Returns lens centre."""
    def P(dx, dy):
        return (x + dx * s, y + dy * s)

    lw = 4 * s
    p.line([P(-82, -96), P(-114, -138)], INK, 5 * s)
    p.circle(*P(-114, -138), 8 * s, fill=RED, outline=INK, w=3 * s)
    for lx in (-62, -32, 26, 56):
        p.rect(*P(lx - 11, -50), *P(lx + 11, -8), fill=TEAL, outline=INK, w=3 * s, r=5 * s)
        p.rect(*P(lx - 16, -13), *P(lx + 16, 0), fill=INK, r=4 * s)
    p.rect(*P(-88, -120), *P(82, -38), fill=BUTTER, outline=INK, w=lw, r=32 * s)
    for i in range(4):
        p.rect(*P(-62 + i * 14, -102), *P(-54 + i * 14, -70), fill=mix(BUTTER, INK, 0.3), r=3 * s)
    p.circle(*P(8, -82), 18 * s, fill=CREAM, outline=INK, w=3 * s)
    ang = math.radians(150 - (110 if alert else 40))
    p.line([P(8, -82), P(8 + 13 * math.cos(ang), -82 - 13 * math.sin(ang))], RED, 3 * s)
    # chest rosette ribbon
    p.poly([P(44, -68), P(38, -40), P(48, -46), P(54, -38), P(56, -66)], fill=RED, outline=INK, w=2 * s)
    p.circle(*P(50, -74), 14 * s, fill=RED, outline=GOLD, w=4 * s)
    p.circle(*P(50, -74), 5 * s, fill=GOLD)
    p.rect(*P(56, -146), *P(80, -110), fill=TEAL, outline=INK, w=3 * s)
    hx, hy = 94 + jerk * 9, -162 - jerk * 6
    for ex in (-30, 4):
        p.poly([P(hx + ex, hy - 34), P(hx + ex + 13, hy - 64), P(hx + ex + 26, hy - 34)],
               fill=TEAL, outline=INK, w=3 * s)
    p.rect(*P(hx - 46, hy - 38), *P(hx + 46, hy + 38), fill=MINT, outline=INK, w=lw, r=20 * s)
    p.rect(*P(hx + 36, hy + 6), *P(hx + 60, hy + 30), fill=TEAL, outline=INK, w=3 * s, r=6 * s)
    for gy in (12, 18, 24):
        p.line([P(hx + 44, hy + gy), P(hx + 56, hy + gy)], INK, 2 * s)
    p.line([P(hx - 34, hy + 22), P(hx - 10, hy + 22)], INK, 3 * s)
    lx, ly = P(hx + 4 + look * 10, hy - 6)
    p.circle(lx, ly, 29 * s, fill=INK)
    p.circle(lx, ly, 20 * s, fill=TEAL_D)
    p.circle(lx, ly, 9 * s, fill=(255, 90, 70) if alert else RED)
    p.circle(lx - 6 * s, ly - 7 * s, 4 * s, fill=WHITE)
    return lx, ly


def reel_logo(p, cx, cy, r):
    p.circle(cx, cy, r, fill=TEAL, outline=INK, w=4)
    for i in range(5):
        a = math.radians(-90 + i * 72)
        p.circle(cx + 0.55 * r * math.cos(a), cy + 0.55 * r * math.sin(a), 0.2 * r, fill=CREAM, outline=INK, w=2)
    p.circle(cx, cy, 0.13 * r, fill=INK)


def survey_cam(p, x, y, a):
    """Boxy surveillance camera; a=0 faces right, a=1 faces left toward the employee."""
    p.rect(x - 7, y + 20, x + 7, y + 40, fill=INK)
    p.rect(x - 48, y - 26, x + 48, y + 26, fill=MINT, outline=INK, w=4, r=16)
    p.rect(x - 54, y - 34, x + 54, y - 20, fill=TEAL, outline=INK, w=3, r=6)
    p.circle(x + 30, y - 8, 5, fill=RED, outline=INK, w=2)
    lx = x + 42 * math.cos(math.pi * a)
    lr = 12 + 7 * math.sin(math.pi * a)
    p.circle(lx, y + 4, lr + 6, fill=INK)
    p.circle(lx, y + 4, lr, fill=TEAL_D)
    p.circle(lx - lr * 0.3, y + 4 - lr * 0.3, lr * 0.28, fill=WHITE)


# --------------------------------------------------------------------------- sprites

def _ink_alpha(img, seed):
    a = np.array(img).astype(np.float32)
    rng = np.random.default_rng(seed)
    blot = Image.fromarray((rng.random(a.shape[:2]) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))
    b = np.array(blot).astype(np.float32)
    b = (b - b.mean()) / (b.std() + 1e-6)
    speck = rng.random(a.shape[:2]) > 0.965
    k = np.clip(0.82 + 0.2 * b, 0.45, 1.0)
    k[speck] = 0.0
    a[..., 3] *= k
    return Image.fromarray(a.astype(np.uint8))


def make_unauthorized_stamp():
    w, h = 720 * S, 250 * S
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([6 * S, 6 * S, w - 6 * S, h - 6 * S], radius=18 * S, outline=RED, width=10 * S)
    d.rounded_rectangle([22 * S, 22 * S, w - 22 * S, h - 22 * S], radius=10 * S, outline=RED, width=3 * S)
    size = 96
    while rockwell(size).getlength("UNAUTHORIZED") > w - 90 * S:
        size -= 2
    d.text((w / 2, h * 0.33), "UNAUTHORIZED", font=rockwell(size), fill=RED, anchor="mm")
    d.text((w / 2, h * 0.70), "ENDING", font=rockwell(size), fill=RED, anchor="mm")
    return _ink_alpha(img, 7)


def make_approval_stamp():
    r = 96 * S
    img = Image.new("RGBA", (2 * r + 8, 2 * r + 8), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = r + 4
    d.ellipse([c - r, c - r, c + r, c + r], outline=TEAL_D, width=9 * S)
    d.ellipse([c - r + 16 * S, c - r + 16 * S, c + r - 16 * S, c + r - 16 * S], outline=TEAL_D, width=3 * S)
    for i in range(8):
        a = math.radians(i * 45 + 22.5)
        sx, sy = c + (r - 8 * S) * math.cos(a), c + (r - 8 * S) * math.sin(a)
        pts = [(sx + 6 * S * math.cos(math.radians(-90 + j * 36)) * (1 if j % 2 == 0 else 0.45),
                sy + 6 * S * math.sin(math.radians(-90 + j * 36)) * (1 if j % 2 == 0 else 0.45)) for j in range(10)]
        d.polygon(pts, fill=TEAL_D)
    d.line([(c - 42 * S, c + 2 * S), (c - 10 * S, c + 36 * S), (c + 48 * S, c - 40 * S)],
           fill=TEAL_D, width=22 * S, joint="curve")
    return _ink_alpha(img, 3)


STAMP_SPRITE = None
APPROVE_SPRITE = None


def place_stamp(p, sprite, cx, cy, scale, angle):
    sp = sprite
    if abs(scale - 1) > 1e-3:
        sp = sp.resize((max(1, int(sp.width * scale)), max(1, int(sp.height * scale))), Image.BICUBIC)
    sp = sp.rotate(angle, resample=Image.BICUBIC, expand=True)
    p.paste(sp, cx, cy)


# --------------------------------------------------------------------------- shot 1 / 5 : exterior

def wave_angle(t):
    return 132 + 26 * math.sin(2 * math.pi * (t - 2.4) / 0.8)


def exterior(t, arm, cam_a):
    p = Pen(CREAM)
    for i in range(0, 520, 8):
        p.rect(0, i, W, i + 8, fill=mix(TEAL_D, MINT, i / 520))
    p.circle(820, 110, 34, fill=BUTTER)
    p.circle(804, 100, 31, fill=mix(TEAL_D, MINT, 100 / 520))
    for sx, sy in ((90, 70), (210, 140), (520, 60), (660, 120), (900, 210), (360, 200)):
        p.poly(star_pts(sx, sy, 6, 2.5), fill=CREAM)
    p.ellipse(160, 540, 260, 60, fill=MINT_D)
    p.ellipse(900, 545, 200, 40, fill=MINT_D)
    p.rect(0, 530, W, H, fill=PAPER)
    p.rect(0, 524, W, 540, fill=MINT_D)
    for lx in range(-40, W, 120):
        p.line([(lx, 640), (lx + 60, 720)], mix(PAPER, INK, 0.12), 2)

    bx0, bx1, by0, by1 = 380, 920, 250, 534
    p.rect(bx0, by0, bx1, by1, fill=CREAM, outline=INK, w=4, r=36)
    p.rect(bx0, by0, bx1, by0 + 60, fill=TEAL, outline=INK, w=4, r=36)
    p.rect(bx0 + 3, by0 + 34, bx1 - 3, by0 + 58, fill=TEAL)
    p.line([(bx0 + 2, by0 + 60), (bx1 - 2, by0 + 60)], INK, 4)
    for i in range(7):
        p.circle(bx0 + 60 + i * 70, by0 + 30, 5, fill=BUTTER, outline=INK, w=2)
    reel_logo(p, 650, by0 - 18, 44)
    for wx in (420, 510, 740, 830):
        for wy in (338, 430):
            p.rect(wx, wy, wx + 64, wy + 68, fill=TEAL_D, outline=INK, w=3, r=8)
            for k in range(3):
                p.line([(wx + 8, wy + 16 + k * 18), (wx + 56, wy + 16 + k * 18)], mix(TEAL_D, INK, 0.5), 3)
                on = (int(t * 5) + wx // 10 + wy // 7 + k) % 3 != 0
                p.circle(wx + 50, wy + 12 + k * 18, 3, fill=BUTTER if on else mix(TEAL_D, INK, 0.3))
    p.rect(598, 410, 702, 534, fill=TEAL_D, outline=INK, w=4, r=6)
    p.line([(650, 412), (650, 532)], INK, 3)
    for dx in (624, 676):
        p.circle(dx, 446, 12, fill=BUTTER, outline=INK, w=3)
    p.rect(586, 396, 714, 412, fill=RED, outline=INK, w=3, r=4)

    p.rect(296, 260, 307, 540, fill=INK)
    p.rect(284, 532, 319, 544, fill=INK, r=3)
    survey_cam(p, 301, 232, cam_a)
    p.ellipse(190, 646, 70, 12, fill=mix(PAPER, INK, 0.18))
    employee(p, 190, 646, 1.25, arm=arm)
    return p


def title_card(t):
    p = Pen(CREAM)
    cx, cy = 480, 380
    for i in range(24):
        if i % 2:
            continue
        a0 = math.radians(i * 15 + t * 8)
        a1 = math.radians(i * 15 + 15 + t * 8)
        p.poly([(cx, cy), (cx + 1100 * math.cos(a0), cy + 1100 * math.sin(a0)),
                (cx + 1100 * math.cos(a1), cy + 1100 * math.sin(a1))], fill=mix(CREAM, BUTTER, 0.55))
    reel_logo(p, 480, 190, 60)
    p.rect(110, 290, 850, 530, fill=WHITE, outline=INK, w=5, r=20)
    p.rect(126, 306, 834, 514, outline=RED, w=3, r=12)
    p.text(480, 362, "YOUR SAFETY IS OUR", headline(56), TEAL_D, track=4)
    p.text(480, 450, "PRODUCTION", headline(112), RED, track=6)
    return p


def leader(t):
    p = Pen((70, 66, 60))
    cx, cy = 480, 360
    if t < 0.7:
        sweep = (t % 0.35) / 0.35 * 360
        p.pie(cx, cy, 330, -90, -90 + sweep, (104, 98, 88))
        p.circle(cx, cy, 250, outline=CREAM, w=5)
        p.circle(cx, cy, 214, outline=CREAM, w=3)
        p.line([(cx, 0), (cx, H)], CREAM, 3)
        p.line([(0, cy), (W, cy)], CREAM, 3)
        p.text(cx, cy + 6, "3" if t < LEADER_POP else "2", futura_bold(250), CREAM)
    return p


# --------------------------------------------------------------------------- shot 2 : teamwork

LANES = (226, 362, 498)


def lane_state(i, t):
    x, bob, bonk = 190.0, 0.0, 0.0
    for k, st in enumerate(STEPS):
        e = ease(seg(t, st, st + STEP_LEN))
        hop = math.sin(math.pi * seg(t, st, st + STEP_LEN))
        if i == 1 and k >= 1:
            x += 26 * hop
            if 0.35 < seg(t, st, st + STEP_LEN) < 0.85:
                bonk = 1.0
        else:
            x += 110 * e
            bob = max(bob, 8 * hop)
    return x, bob, bonk


def teamwork(t):
    p = Pen(CREAM)
    diagram_bg(p)
    push = sum(math.sin(math.pi * seg(t, st, st + STEP_LEN)) for st in STEPS)
    ax = 300 + 46 * push
    p.rect(150, 118, ax + 4, 134, fill=TEAL_D, outline=INK, w=2)
    p.rect(96, 84, 170, 168, fill=TEAL, outline=INK, w=4, r=12)
    for ry in (100, 152):
        p.circle(112, ry, 5, fill=BUTTER, outline=INK, w=2)
    p.circle(140, 126, 16, fill=CREAM, outline=INK, w=3)
    p.line([(140, 126), (140 + 12 * math.cos(push * 3), 126 - 12 * math.sin(push * 3))], RED, 3)
    pts = [(ax, 96), (ax + 250, 96), (ax + 250, 66), (ax + 350, 126), (ax + 250, 186), (ax + 250, 156), (ax, 156)]
    p.poly(pts, fill=BUTTER, outline=INK, w=5)
    for rx in range(int(ax + 24), int(ax + 240), 36):
        p.circle(rx, 108, 4, fill=mix(BUTTER, INK, 0.4))
        p.circle(rx, 144, 4, fill=mix(BUTTER, INK, 0.4))

    for i, ly in enumerate(LANES):
        p.rect(66, ly, 894, ly + 116, fill=MINT, outline=INK, w=4, r=10)
        p.line([(70, ly + 102), (890, ly + 102)], MINT_D, 3)
        p.circle(102, ly + 58, 19, fill=CREAM, outline=INK, w=3)
        p.text(102, ly + 60, str(i + 1), futura_bold(22), INK)
    wx, ly = 352, LANES[1]
    p.rect(wx, ly + 4, wx + 34, ly + 112, fill=RED, outline=INK, w=3)
    for by in range(int(ly + 22), int(ly + 112), 18):
        p.line([(wx, by), (wx + 34, by)], INK, 2)
        off = 17 if (by // 18) % 2 else 0
        p.line([(wx + off, by - 18), (wx + off, by)], INK, 2)

    for i, ly in enumerate(LANES):
        x, bob, bonk = lane_state(i, t)
        k = 0
        while 190 + 110 * k < x - 40:
            p.ellipse(190 + 110 * k, ly + 104, 9, 3, fill=MINT_D)
            k += 1
        employee(p, x, ly + 104, 0.5, arm=8, left_arm=8, bob=bob)
        if bonk:
            for a in (-40, 0, 40):
                r = math.radians(a + 180)
                p.line([(wx - 6 + 10 * math.cos(r), ly + 40 + 10 * math.sin(r)),
                        (wx - 6 + 26 * math.cos(r), ly + 40 + 26 * math.sin(r))], INK, 3)

    if t >= TEXT2:
        e = ease(seg(t, TEXT2, TEXT2 + 0.3))
        y = 668 + 20 * (1 - e)
        p.rect(170, y - 32, 790, y + 32, fill=CREAM)
        p.text(480, y, "TEAMWORK MEANS ONE INPUT", headline(54), TEAL_D, track=3)
        p.rect(480 - 300 * e, y + 30, 480 + 300 * e, y + 36, fill=RED)
    if t >= APPROVE:
        k = seg(t, APPROVE, APPROVE + 0.12)
        place_stamp(p, APPROVE_SPRITE, 800, 420, 1 + 0.7 * (1 - k) ** 2, 14)
    return p


# --------------------------------------------------------------------------- shot 3 : supervision

MARK = [(624, 586), (764, 586), (782, 626), (606, 626)]


def stage(t, phase):
    p = Pen(NIGHT)
    p.rect(0, 470, W, H, fill=mix(NIGHT, TEAL, 0.4))
    p.line([(0, 470), (W, 470)], INK, 3)
    lay = Pen((0, 0, 0, 0), "RGBA")
    lay.poly([(290, -10), (370, -10), (580, 640), (80, 640)], fill=BUTTER + (46,))
    lay.ellipse(330, 618, 250, 46, fill=BUTTER + (80,))
    p.composite(lay)
    p.poly(MARK, outline=BUTTER, w=6)
    for cx, cy in MARK:
        p.circle(cx, cy, 4, fill=BUTTER)

    show_emp = phase == "main"
    alert = phase == "main" and t >= LOCK
    jerk = math.exp(-(t - LOCK) * 10) if alert else 0.0
    banner_y = 236
    p.poly([(60, banner_y - 12), (118, banner_y - 12), (118, banner_y + 52), (60, banner_y + 52), (82, banner_y + 20)],
           fill=mix(RED, INK, 0.3), outline=INK, w=3)
    p.poly([(600, banner_y - 12), (542, banner_y - 12), (542, banner_y + 52), (600, banner_y + 52), (578, banner_y + 20)],
           fill=mix(RED, INK, 0.3), outline=INK, w=3)
    p.rect(96, banner_y - 30, 564, banner_y + 34, fill=RED, outline=INK, w=4)
    p.text(330, banner_y + 3, "EMPLOYEE OF THE MONTH", headline(40), CREAM, track=2)
    stars = [(290, 312, 1.0)]
    if phase == "back" and t >= STAR2:
        stars.append((370, 312, back_out(seg(t, STAR2, STAR2 + 0.35))))
    for sx, sy, k in stars:
        p.poly(star_pts(sx, sy, 26 * k, 11 * k), fill=GOLD, outline=INK, w=3)
    if phase == "back" and STAR2 <= t < STAR2 + 0.5:
        r = 34 + 40 * seg(t, STAR2, STAR2 + 0.5)
        for i in range(8):
            a = math.radians(i * 45)
            p.line([(370 + r * math.cos(a), 312 + r * math.sin(a)),
                    (370 + (r + 12) * math.cos(a), 312 + (r + 12) * math.sin(a))], BUTTER, 4)

    lens = robodog(p, 330, 618, 1.15, look=1.0 if alert else 0.0, jerk=jerk, alert=alert)

    if show_emp:
        ex = lerp(694, 846, ease(seg(t, *STRAY)))
        bob = 6 * math.sin(math.pi * seg(t, *STRAY))
        employee(p, ex, 612, 0.95, arm=4, left_arm=4, bob=bob)
        if t >= SWEEP[0]:
            c = lerp(470, ex, ease(seg(t, *SWEEP)))
            col = (RED + (120,)) if alert else (BUTTER + (70,))
            lay = Pen((0, 0, 0, 0), "RGBA")
            lay.poly([lens, (c - 80, 640), (c + 80, 640)], fill=col)
            lay.ellipse(c, 636, 84, 16, fill=col)
            p.composite(lay)
    return p


def silhouette(t):
    p = Pen(CREAM)
    diagram_bg(p)
    p.line([(140, 580), (820, 580)], INK, 4)
    p.poly([(400, 566), (560, 566), (572, 594), (388, 594)], outline=RED, w=4)
    if t < GLITCH_END:
        employee(p, 480, 584, 1.75, silhouette=True)
    else:
        shoes(p, 480, 584, 1.75)
    if FLASH <= t < FLASH + 0.14:
        r = 60 + 900 * seg(t, FLASH, FLASH + 0.14)
        pts = []
        for i in range(24):
            a = math.radians(i * 15)
            rr = r if i % 2 == 0 else r * 0.35
            pts.append((480 + rr * math.cos(a), 420 + rr * math.sin(a)))
        p.poly(pts, fill=WHITE)
    return p


# --------------------------------------------------------------------------- shot 4 : exit procedure

DOOR = (566, 236, 726, 560)


def exit_scene(t):
    p = Pen(MINT)
    p.rect(0, 420, W, 560, fill=mix(MINT, TEAL, 0.22))
    p.line([(0, 420), (W, 420)], INK, 3)
    p.rect(0, 556, W, H, fill=PAPER)
    p.line([(0, 556), (W, 556)], INK, 4)
    for lx in range(-200, W + 200, 110):
        p.line([(lx, 556), (lx - 120, 720)], mix(PAPER, INK, 0.12), 2)

    fold = ease(seg(t, *FOLD))
    lit = 1 - fold
    x0, y0, x1, y1 = DOOR
    if lit > 0:
        lay = Pen((0, 0, 0, 0), "RGBA")
        lay.ellipse(646, 400, 200, 240, fill=BUTTER + (int(70 * lit),))
        lay.poly([(x0, 560), (x1, 560), (x1 + 120, 720), (x0 - 60, 720)], fill=BUTTER + (int(90 * lit),))
        p.composite(lay)
    p.rect(x0 - 16, y0 - 16, x1 + 16, y1, fill=TEAL_D, outline=INK, w=4, r=4)
    p.rect(x0, y0, x1, y1, fill=mix(BUTTER, WHITE, 0.6))
    for k in range(5):
        p.rect(x0 + 10 + k * 6, y0 + 10 + k * 6, x1 - 10 - k * 6, y1 - 2, outline=mix(WHITE, BUTTER, 0.3 + k * 0.1), w=2)
    if fold > 0:
        n, wd = 6, (x1 - x0) / 6
        for k in range(n):
            xa = x0 + k * wd * fold
            xb = xa + wd * fold
            shade = MINT_D if k % 2 == 0 else mix(MINT_D, INK, 0.28)
            skew = 10 * (1 - fold) * (1 if k % 2 == 0 else -1)
            p.poly([(xa, y0 + skew), (xb, y0 - skew), (xb, y1 - skew), (xa, y1 + skew)], fill=shade, outline=INK, w=2)
        if fold >= 1:
            for k in range(1, n):
                p.line([(x0 + k * wd, y0 + 8), (x0 + k * wd, y1 - 8)], INK, 1)
    sign = (90, 176, 112) if lit > 0.5 else (56, 86, 74)
    p.rect(604, 168, 688, 214, fill=sign, outline=INK, w=3, r=6)
    fg = WHITE if lit > 0.5 else mix(sign, WHITE, 0.25)
    p.circle(624, 180, 5, fill=fg)
    p.line([(624, 186), (620, 198), (612, 208)], fg, 4)
    p.line([(620, 198), (630, 208)], fg, 4)
    p.line([(614, 190), (632, 188)], fg, 3)
    p.line([(644, 191), (674, 191)], fg, 4)
    p.poly([(672, 182), (682, 191), (672, 200)], fill=fg)

    s, ex_end = 1.5, 350
    ex = lerp(110, ex_end, ease(seg(t, *WALK)))
    walking = WALK[0] < t < WALK[1]
    bob = 6 * abs(math.sin(math.pi * (t - WALK[0]) / 0.28)) if walking else 0
    sh_x, sh_y = ex_end + 24 * s, 590 - 104 * s
    knob = (sh_x + 44, sh_y - 50)
    px_, py_ = knob[0], knob[1] + 42
    p.rect(px_ - 38, py_ - 70, px_ + 38, py_ + 56, fill=mix(PAPER, TEAL, 0.15), outline=INK, w=4, r=8)
    for k in range(4):
        p.poly([(px_ - 38 + k * 20, py_ + 36), (px_ - 28 + k * 20, py_ + 36), (px_ - 38 + k * 20 + 10, py_ + 56),
                (px_ - 38 + k * 20, py_ + 56)], fill=BUTTER)
    p.rect(px_ - 8, py_ - 50, px_ + 8, py_ + 20, fill=INK, r=6)
    p.line([(px_, py_), knob], INK, 10)
    p.circle(*knob, 13, fill=RED, outline=INK, w=3)

    reach = ease(seg(t, *REACH)) * (1 - ease(seg(t, FOLD[1] + 0.4, FOLD[1] + 0.9)))
    arm = lerp(4, 128, reach)
    employee(p, ex, 590, s, arm=arm, left_arm=4, bob=bob)

    if t >= STAMP:
        k = seg(t, STAMP, STAMP + 0.1)
        m = ease(seg(t, FOLD[0] - 0.35, FOLD[0]))
        cx, cy = lerp(470, 250, m), lerp(380, 110, m)
        sc = (1 + 0.6 * (1 - k) ** 2) * lerp(1.0, 0.5, m)
        place_stamp(p, STAMP_SPRITE, cx, cy, sc, lerp(9, 6, m))
    return p


# --------------------------------------------------------------------------- shot 5 : security camera

PITCH = math.radians(29)
FOCAL = 880


def proj(X, Y, Z):
    ry, rz = Y - 4.6, Z + 3.2
    c, s = math.cos(PITCH), math.sin(PITCH)
    yc = ry * c + rz * s
    zc = -ry * s + rz * c
    return (480 + FOCAL * X / zc, 340 - FOCAL * yc / zc)


def quad(p, pts, fill, outline=None, w=0):
    p.poly([proj(*q) for q in pts], fill=fill, outline=outline, w=w)


BAYS = (-3.0, 0.0, 3.0)
FLOOR = (64, 74, 72)
RACK = (30, 34, 36)
RACK_TOP = (52, 58, 60)


def led(t, key):
    return (int(t * 7) * 7 + key * 13) % 9 not in (0, 4)


def rack_front(p, x0, x1, z, h, t, key):
    quad(p, [(x0, 0, z), (x1, 0, z), (x1, h, z), (x0, h, z)], RACK, outline=(18, 20, 21), w=1)
    n = max(1, int(round((x1 - x0) / 0.6)))
    for i in range(n):
        xa = x0 + i * (x1 - x0) / n
        xb = xa + (x1 - x0) / n
        quad(p, [(xa + 0.04, 0.1, z), (xb - 0.04, 0.1, z), (xb - 0.04, h - 0.08, z), (xa + 0.04, h - 0.08, z)],
             (36, 41, 43), outline=(20, 22, 23), w=1)
        for j in range(6):
            yy = 0.4 + j * 0.25
            if led(t, key * 31 + i * 7 + j):
                col = (110, 220, 140) if (i + j) % 4 else (230, 180, 80)
                p.circle(*proj(xa + 0.12, yy, z), 1.6, fill=col)


def rack_side(p, x, z0, z1, h, t, key):
    quad(p, [(x, 0, z0), (x, 0, z1), (x, h, z1), (x, h, z0)], RACK, outline=(18, 20, 21), w=1)
    n = max(1, int(round((z1 - z0) / 0.6)))
    for i in range(n):
        za = z0 + i * (z1 - z0) / n
        zb = za + (z1 - z0) / n
        quad(p, [(x, 0.1, za + 0.04), (x, 0.1, zb - 0.04), (x, h - 0.08, zb - 0.04), (x, h - 0.08, za + 0.04)],
             (36, 41, 43), outline=(20, 22, 23), w=1)
        for j in range(6):
            if led(t, key * 17 + i * 5 + j):
                col = (110, 220, 140) if (i + 2 * j) % 5 else (230, 180, 80)
                p.circle(*proj(x, 0.4 + j * 0.25, za + 0.12), 1.4, fill=col)


def rack_row(p, x0, x1, z0, z1, h, t, key):
    """A rack row running toward the camera (between bays)."""
    if 0 > x1:
        rack_side(p, x1, z0, z1, h, t, key)
    elif 0 < x0:
        rack_side(p, x0, z0, z1, h, t, key)
    quad(p, [(x0, 0, z0), (x1, 0, z0), (x1, h, z0), (x0, h, z0)], (24, 27, 29))
    quad(p, [(x0, h, z0), (x1, h, z0), (x1, h, z1), (x0, h, z1)], RACK_TOP, outline=(30, 34, 36), w=1)


WORKERS = [
    dict(x=-3.1, z=4.4, jacket=(66, 76, 94), pants=(36, 40, 48), skin=(196, 158, 132), hair=(40, 34, 30), h=1.78),
    dict(x=0.25, z=3.7, jacket=(104, 104, 98), pants=(46, 48, 52), skin=(148, 108, 84), hair=(24, 22, 22), h=1.70),
    dict(x=3.05, z=4.8, jacket=(80, 90, 70), pants=(40, 42, 38), skin=(222, 186, 160), hair=(120, 92, 60), h=1.83),
]


def person(p, w, t, i):
    sway = 0.012 * math.sin(t * 1.4 + i * 2)
    fx, fy = proj(w["x"] + sway, 0, w["z"])
    hx, hy = proj(w["x"] + sway, w["h"], w["z"])
    h = fy - hy

    def P(dx, dy):
        return (fx + dx * h, fy - dy * h)

    p.ellipse(fx + 0.05 * h, fy, 0.2 * h, 0.045 * h, fill=(40, 46, 46))
    for lx in (-0.055, 0.055):
        p.poly([P(lx - 0.045, 0.47), P(lx + 0.045, 0.47), P(lx + 0.04, 0.03), P(lx - 0.04, 0.03)], fill=w["pants"])
        p.ellipse(*P(lx, 0.02), 0.05 * h, 0.022 * h, fill=(22, 22, 22))
    p.poly([P(-0.15, 0.80), P(0.15, 0.80), P(0.125, 0.45), P(-0.125, 0.45)], fill=w["jacket"])
    for side in (-1, 1):
        p.poly([P(side * 0.15, 0.80), P(side * 0.205, 0.76), P(side * 0.19, 0.47), P(side * 0.135, 0.47)],
               fill=mix(w["jacket"], (0, 0, 0), 0.15))
        p.ellipse(*P(side * 0.163, 0.44), 0.03 * h, 0.035 * h, fill=w["skin"])
    p.line([P(-0.05, 0.80), P(0.0, 0.66), P(0.05, 0.80)], (150, 40, 40), max(1, 0.012 * h))
    p.rect(*P(-0.025, 0.66), *P(0.025, 0.61), fill=(210, 214, 210))
    p.poly([P(0.0, 0.80), P(0.15, 0.80), P(0.125, 0.45), P(0.0, 0.45)], fill=mix(w["jacket"], (0, 0, 0), 0.22))
    p.rect(*P(-0.03, 0.85), *P(0.03, 0.79), fill=mix(w["skin"], (0, 0, 0), 0.2))
    p.ellipse(*P(0.0, 0.915), 0.062 * h, 0.075 * h, fill=w["skin"])
    p.ellipse(*P(0.018, 0.905), 0.044 * h, 0.07 * h, fill=mix(w["skin"], (0, 0, 0), 0.18))
    p.ellipse(*P(0.0, 0.965), 0.064 * h, 0.035 * h, fill=w["hair"])
    for ex in (-0.022, 0.022):
        p.ellipse(*P(ex, 0.92), 0.008 * h, 0.006 * h, fill=(30, 26, 24))


def door_progress(t, i):
    c = CLUNKS[i]
    return seg(t, c - 0.32, c) ** 2


def security_cam(t):
    p = Pen((22, 25, 26))
    quad(p, [(-9, 0, 0), (9, 0, 0), (9, 0, 8.4), (-9, 0, 8.4)], FLOOR)
    for bx in BAYS:
        for r, k in ((1.9, 0.18), (1.3, 0.34), (0.8, 0.5)):
            pts = [proj(bx + r * math.cos(a), 0, 4.5 + r * 0.8 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 28)]
            p.poly(pts, fill=mix(FLOOR, (150, 168, 160), k))
    for gx in np.arange(-9, 9.01, 0.6):
        p.line([proj(gx, 0, 0), proj(gx, 0, 8.4)], (52, 60, 58), 1)
    for gz in np.arange(0, 8.41, 0.6):
        p.line([proj(-9, 0, gz), proj(9, 0, gz)], (52, 60, 58), 1)
    quad(p, [(-9, 0, 8.4), (9, 0, 8.4), (9, 4.2, 8.4), (-9, 4.2, 8.4)], (36, 40, 42))
    for x0, x1 in ((-6.5, -0.8), (0.8, 6.5)):
        quad(p, [(x0, 3.25, 8.39), (x1, 3.25, 8.39), (x1, 3.36, 8.39), (x0, 3.36, 8.39)], (236, 244, 238))
    quad(p, [(-9, 2.75, 8.39), (9, 2.75, 8.39), (9, 2.85, 8.39), (-9, 2.85, 8.39)], (70, 66, 46))

    zf = 7.0
    for i, bx in enumerate(BAYS):
        g0, g1 = bx - 0.6, bx + 0.6
        quad(p, [(g0, 0, 8.3), (g1, 0, 8.3), (g1, 2.3, 8.3), (g0, 2.3, 8.3)], (120, 132, 126))
        quad(p, [(g0, 0, 7.4), (g1, 0, 7.4), (g1, 0, 8.3), (g0, 0, 8.3)], (96, 108, 102))
        dp = door_progress(t, i)
        if dp > 0:
            d0 = g0 - 1.25 * (1 - dp)
            d1 = d0 + 1.25
            quad(p, [(d0, 0, zf + 0.06), (d1, 0, zf + 0.06), (d1, 2.25, zf + 0.06), (d0, 2.25, zf + 0.06)],
                 (88, 96, 96), outline=(40, 44, 44), w=2)
            for yy in (0.6, 1.2, 1.8):
                quad(p, [(d0 + 0.05, yy, zf + 0.06), (d1 - 0.05, yy, zf + 0.06),
                         (d1 - 0.05, yy + 0.07, zf + 0.06), (d0 + 0.05, yy + 0.07, zf + 0.06)], (64, 70, 70))
            for k in range(6):
                xa = d0 + k * 1.25 / 6
                quad(p, [(xa, 0.05, zf + 0.06), (xa + 0.1, 0.05, zf + 0.06), (xa + 0.2, 0.25, zf + 0.06),
                         (xa + 0.1, 0.25, zf + 0.06)], (150, 132, 60))
        lamp_on = t >= CLUNKS[i]
        p.circle(*proj(bx, 2.45, zf), 4, fill=(240, 60, 40) if lamp_on else (70, 40, 38))
    edges = [-9, BAYS[0] - 0.6, BAYS[0] + 0.6, BAYS[1] - 0.6, BAYS[1] + 0.6, BAYS[2] - 0.6, BAYS[2] + 0.6, 9]
    for k in range(0, len(edges), 2):
        rack_front(p, edges[k], edges[k + 1], zf, 2.1, t, k)
        quad(p, [(edges[k], 2.1, zf), (edges[k + 1], 2.1, zf), (edges[k + 1], 2.1, zf + 0.9), (edges[k], 2.1, zf + 0.9)],
             RACK_TOP, outline=(30, 34, 36), w=1)

    for i, (x0, x1) in enumerate(((-4.8, -4.2), (-1.8, -1.2), (1.2, 1.8), (4.2, 4.8))):
        rack_row(p, x0, x1, 2.6, zf, 2.1, t, 40 + i)

    for i, w in enumerate(WORKERS):
        person(p, w, t, i)
    return p


# --------------------------------------------------------------------------- post-processing

rng_global = np.random.default_rng(11)
GRAIN = [rng_global.normal(0, 9, (H, W, 1)).astype(np.float32) for _ in range(8)]
yy, xx = np.mgrid[0:H, 0:W]
_r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
VIGNETTE = (1 - 0.32 * np.clip(_r, 0, 1.6) ** 2.4)[..., None].astype(np.float32)
_bn = Image.fromarray((rng_global.random((H // 8, W // 8)) * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
BURN_NOISE = (np.array(_bn.filter(ImageFilter.GaussianBlur(12))).astype(np.float32) / 255 - 0.5)
BURN_DIST = np.sqrt(((xx - 620) / W) ** 2 + ((yy - 300) / W) ** 2) + 0.35 * BURN_NOISE


def film_fx(img, t, f, jam=False):
    a = np.asarray(img).astype(np.float32)
    rng = np.random.default_rng(f * 7 + 1)
    dx = int(round(1.3 * math.sin(f * 0.37) + 0.7 * math.sin(f * 1.31)))
    dy = int(round(1.0 * math.sin(f * 0.53 + 1) + 0.6 * math.sin(f * 1.77)))
    a = np.roll(a, (dy, dx), axis=(0, 1))
    a[..., 0] = np.roll(a[..., 0], 2, axis=1)
    a[..., 2] = np.roll(a[..., 2], 1, axis=0)
    a = a * 0.92 + np.array([16, 12, 4], np.float32)
    amp = 0.09 if jam else 0.028
    a *= 1 + amp * math.sin(f * 2.1) + amp * 0.7 * rng.normal()
    a += GRAIN[f % len(GRAIN)]
    for _ in range(rng.integers(0, 4)):
        x, y = rng.integers(10, W - 10), rng.integers(10, H - 10)
        r = rng.integers(1, 4)
        a[y - r:y + r, x - r:x + r] = 30 if rng.random() < 0.7 else 235
    if (f // 20) % 5 == 2:
        sx = int(200 + 500 * ((f // 20) * 0.37 % 1) + (f % 20) * 0.4)
        a[:, sx:sx + 1] = a[:, sx:sx + 1] * 0.5 + 120
    a *= VIGNETTE
    return a


def cctv_fx(img, t, f):
    small = img.resize((640, 480), Image.BILINEAR).filter(ImageFilter.GaussianBlur(0.6)).resize((W, H), Image.BILINEAR)
    a = np.asarray(small).astype(np.float32)
    bright = np.clip(a.mean(axis=2, keepdims=True) - 170, 0, None)
    bloom = np.asarray(Image.fromarray(np.clip(bright * 3, 0, 255).astype(np.uint8)[..., 0])
                       .filter(ImageFilter.GaussianBlur(14))).astype(np.float32)[..., None]
    a += bloom * 0.6
    g = a.mean(axis=2, keepdims=True)
    a = g * 0.55 + a * 0.45
    a *= np.array([0.9, 1.0, 0.97], np.float32)
    rng = np.random.default_rng(f * 3 + 5)
    a += rng.normal(0, 7, (H, W, 1)).astype(np.float32)
    a[::2] *= 0.9
    band = int((f * 9) % (H + 60)) - 30
    if 0 <= band < H - 6:
        a[band:band + 4] += 18
    for c in CLUNKS:
        if 0 <= t - c < 0.06:
            a *= 0.85
    a *= VIGNETTE
    out = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(out)
    f1 = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 22, index=1)
    d.text((34, 28), "CAM 07", font=f1, fill=(225, 230, 222))
    secs = 7 + int(t - CAM)
    d.text((34, H - 52), f"2026-11-14  03:17:{secs:02d}", font=f1, fill=(225, 230, 222))
    cx, cy = W - 52, 42
    if t >= INDICATOR:
        glow = 0.75 + 0.25 * math.sin((t - INDICATOR) * 8)
        d.ellipse([cx - 13, cy - 13, cx + 13, cy + 13], fill=(int(235 * glow), 40, 30))
    else:
        d.ellipse([cx - 12, cy - 12, cx + 12, cy + 12], outline=(200, 205, 200), width=3)
    return np.asarray(out).astype(np.float32)


def glitch(a, f):
    rng = np.random.default_rng(f * 13)
    out = a.copy()
    y = 0
    while y < H:
        hgt = int(rng.integers(6, 40))
        if rng.random() < 0.55:
            out[y:y + hgt] = np.roll(out[y:y + hgt], int(rng.integers(-90, 90)), axis=1)
        y += hgt
    out[..., 0] = np.roll(out[..., 0], 8, axis=1)
    out[..., 2] = np.roll(out[..., 2], -8, axis=1)
    for _ in range(6):
        bx, by = rng.integers(0, W - 80), rng.integers(0, H - 30)
        out[by:by + int(rng.integers(8, 30)), bx:bx + int(rng.integers(30, 160))] = rng.choice([30, 240, 120])
    return out


def burn(a, t):
    r = lerp(-0.05, 1.5, ease(seg(t, BURN, CAM - 0.05)))
    d = BURN_DIST
    out = a.copy()
    hole = d < r - 0.07
    edge = (d >= r - 0.07) & (d < r - 0.03)
    char = (d >= r - 0.03) & (d < r)
    out[char] = out[char] * 0.35 + np.array([60, 26, 8], np.float32) * 0.65
    out[edge] = np.array([255, 150, 40], np.float32)
    out[hole] = np.array([255, 246, 222], np.float32)
    return out


# --------------------------------------------------------------------------- frame assembly

def build_sprites():
    global STAMP_SPRITE, APPROVE_SPRITE
    STAMP_SPRITE = make_unauthorized_stamp()
    APPROVE_SPRITE = make_approval_stamp()


def scene(t):
    """Return (PIL image, kind) for time t; kind selects post-processing."""
    if t < LEADER_END:
        return leader(t).result(), "film"
    if t < TITLE_END:
        return title_card(t).result(), "film"
    if t < XFADE_END:
        a = title_card(t).result()
        b = exterior(t, wave_angle(t), 0).result()
        return Image.blend(a, b, ease(seg(t, TITLE_END, XFADE_END))), "film"
    if t < SHOT2:
        return exterior(t, wave_angle(t), ease(seg(t, *CAM_SWIVEL))).result(), "film"
    if t < SHOT3:
        return teamwork(t).result(), "film"
    if t < SIL:
        return stage(t, "main").result(), "film"
    if t < BACK:
        return silhouette(t).result(), "film"
    if t < SHOT4:
        return stage(t, "back").result(), "film"
    if t < SHOT5:
        return exit_scene(t).result(), "film"
    if t < CAM:
        tj = t
        if t >= JAM:
            stutter = int((t - JAM) * FPS)
            tj = JAM - (1 / FPS if (t - JAM < 0.4 and stutter % 4 < 2) else 0)
        return exterior(tj, wave_angle(tj), 1).result(), "jam" if t >= JAM else "film"
    if t < TITLE:
        return security_cam(t).result(), "cctv"
    return None, "title"


def title_frame(t, f):
    p = Pen((8, 8, 8))
    if t < BLACK:
        k = ease(seg(t, TITLE, TITLE + 0.35))
        col = mix((8, 8, 8), CREAM, k)
        p.text(480, 360, "FINAL CUT", headline(150), col, track=16)
    a = np.asarray(p.result()).astype(np.float32)
    if t < BLACK:
        a += GRAIN[f % len(GRAIN)] * 0.6
    return a


def frame(f):
    t = f / FPS
    img, kind = scene(t)
    if kind == "title":
        a = title_frame(t, f)
    elif kind == "cctv":
        a = cctv_fx(img, t, f)
        if t - CAM < 0.04:
            a = a * 0.4 + 255 * 0.6
    else:
        a = film_fx(img, t, f, jam=kind == "jam")
        if FLASH <= t < FLASH + 0.2:
            k = 1 - seg(t, FLASH + 0.05, FLASH + 0.2)
            a = a * (1 - k) + 255 * k
        if FLASH + 0.06 <= t < GLITCH_END:
            a = glitch(a, f)
        if kind == "jam":
            if t > JAM + 0.25:
                off = int(((t - JAM - 0.25) / (BURN - JAM - 0.25)) ** 2 * 220)
                a = np.roll(a, off, axis=0)
                a[max(0, off - 16):off] = 10
            if t >= BURN:
                a = burn(a, t)
    return np.clip(a, 0, 255).astype(np.uint8)


def main():
    build_sprites()
    mode = sys.argv[1] if len(sys.argv) > 1 else "stream"
    if mode == "preview":
        os.makedirs("previews", exist_ok=True)
        for ts in sys.argv[2:]:
            f = int(round(float(ts) * FPS))
            Image.fromarray(frame(f)).save(f"previews/t{float(ts):05.2f}.png")
        return
    total = int(round(END * FPS))
    out = sys.stdout.buffer
    for f in range(total):
        out.write(frame(f).tobytes())
        if f % 48 == 0:
            print(f"frame {f}/{total}", file=sys.stderr)


if __name__ == "__main__":
    main()
