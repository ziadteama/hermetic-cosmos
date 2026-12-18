"""Ouro's Shore. Render a local sky and an optional snapshot of the garden."""

import argparse
from datetime import datetime, timedelta
import json
import math
import os
from pathlib import Path
import random
import time

from PIL import Image, ImageChops, ImageDraw, ImageFilter

GOLD, LIGHT, TEAL, MINT = "#d4af37", "#ffe28a", "#4fb3a9", "#7fd1c8"
PAPER, SILVER, ROSE, EMBER = "#ece6d6", "#c0c8d8", "#c77d9b", "#e07a5f"
INK, MOSS, LEAF, BARK = "#181934", "#48775c", "#8fb963", "#995e45"
MOODS = ("greet", "sleep", "think", "error", "dj", "bloom")
EMBLEMS = ("ouroboros", "tree", "eclipse", "constellation", "hexagram")
# Zenith, upper sky, horizon, distant and near water, nebula.
SKIES = {
    "night": ((7, 6, 26), (26, 20, 64), (42, 31, 85),
              (17, 42, 51), (5, 8, 15), (33, 25, 55)),
    "dawn": ((24, 20, 66), (93, 80, 139), (241, 194, 119),
             (122, 93, 104), (10, 23, 47), (35, 27, 45)),
    "day": ((9, 37, 68), (22, 86, 113), (90, 162, 165),
            (37, 108, 128), (6, 27, 50), (15, 34, 44)),
    "dusk": ((28, 15, 60), (91, 52, 120), (199, 106, 132),
             (92, 58, 100), (13, 14, 42), (42, 24, 59)),
}
FESTIVALS = {
    "north": {1221, 201, 320, 501, 621, 801, 922, 1031},
    "south": {621, 801, 920, 1101, 1221, 201, 322, 430},
}


def sky(local, hemisphere):
    hour = local.hour
    if 5 <= hour < 8:
        bucket = "dawn"
    elif 8 <= hour < 17:
        bucket = "day"
    elif 17 <= hour < 20:
        bucket = "dusk"
    else:
        bucket = "night"

    month = (local.month + 5) % 12 + 1 if hemisphere == "south" else local.month
    date = month * 100 + local.day
    if date < 320 or date >= 1221:
        season = "winter"
    elif date < 621:
        season = "spring"
    elif date < 922:
        season = "summer"
    else:
        season = "autumn"
    # Compare local dates so eves work across short months and DST changes.
    festival = any(d.month * 100 + d.day in FESTIVALS[hemisphere]
                   for d in (local, local + timedelta(days=1)))
    return bucket, season, festival


def read_snapshot(path):
    if path:
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(value, dict):
                return value
        except (OSError, ValueError):
            pass
    return {}


def scene_state(args, local):
    state = read_snapshot(args.state)
    updated = state.get("updated")
    cutoff = (args.now - 900) * 1000
    if not isinstance(updated, (float, int)) or not cutoff <= updated < math.inf:
        state = {}
    mood = state.get("mood")
    if mood not in MOODS:
        mood = "sleep" if local.hour < 5 else "greet"
    music = isinstance(state.get("music"), dict) if args.music is None else args.music
    stage = read_snapshot(args.garden).get("stage")
    if type(stage) is not int or not 0 <= stage <= 4:
        stage = 0
    return ("dj" if music else args.mood or mood), stage


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def box(x, y, rx, ry=None):
    ry = rx if ry is None else ry
    return x - rx, y - ry, x + rx, y + ry


def haze(image, x, y, rx, ry, color, blur):
    """Add light on a small gradient image before enlarging it."""
    mask = Image.new("L", image.size)
    ImageDraw.Draw(mask).ellipse(box(x, y, rx, ry), fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(blur))
    light = Image.new("RGB", image.size)
    light.paste(color, mask=mask)
    return ImageChops.add(image, light)


def gradient(w, h, hz, bucket, season):
    top, mid, bottom, far, near, nebula = SKIES[bucket]
    image = Image.new("RGB", (w, h))
    # Resize each half separately to preserve the crisp waterline.
    sw = max(1, w // 4)
    for water, height in ((False, hz), (True, h - hz)):
        sh = max(1, height // 4)
        strip = Image.new("RGB", (1, sh))
        for y in range(sh):
            t = y / sh
            if water:
                color = mix(far, near, t)
            elif t < .7:
                color = mix(top, mid, t / .7)
            else:
                color = mix(mid, bottom, (t - .7) / .3)
            strip.putpixel((0, y), color)
        field = strip.resize((sw, sh))
        if not water:
            field = haze(field, sw*.68, sh*.35, sw*.3, sw*.18, nebula, sw*.08)
        warmth = (57, 29, 7) if season == "summer" else (27, 17, 8)
        field = haze(field, sw*.5, 0 if water else sh, sw*.32, sh*.08,
                     warmth, sh*.09)
        image.paste(field.resize((w, height)), (0, hz if water else 0))
    return image


def hexagram(image, hz, festival):
    w, h = image.size
    r = min(h*.2, w*.32)
    half = math.ceil(r * 1.38)
    size = 2 * half
    origin = (w//2 - half, hz - half)
    # Supersample just the symbol. Each stroke has its own tinted halo.
    scale = 3 if r < 300 else 2
    c, radius = half * scale, r * scale
    stroke = max(1, round(max(1.15, r / 107) * scale))
    for sign, color, alpha in ((1, GOLD, 245), (-1, TEAL, 235), (0, PAPER, 62)):
        mask = Image.new("L", (size * scale, size * scale))
        draw = ImageDraw.Draw(mask)
        if sign:
            y = c + sign * radius / 2
            x = radius * math.sqrt(3) / 2
            points = [(c, c - sign * radius), (c + x, y), (c - x, y)]
            draw.line(points + points[:1], 255, stroke, joint="curve")
            if sign == 1:
                draw.ellipse(box(c, c, radius*.05), 255)
        else:
            draw.ellipse(box(c, c, radius*1.12), outline=255, width=max(1, stroke//2))
        mask = mask.resize((size, size), Image.Resampling.LANCZOS)
        if sign:
            glow = mask.filter(ImageFilter.GaussianBlur(r * .04))
            image.paste(color, origin, glow.point(lambda v: min(255, v * (5 if festival else 2))))
            if festival:
                halo = mask.filter(ImageFilter.GaussianBlur(r * .11))
                image.paste(color, origin, halo.point(lambda v: min(255, v * 5)))
        image.paste(color, origin, mask.point(lambda v: v * alpha / 255))


class Emblem:
    """Supersampled light masks, in units of 1/800 height above the horizon."""

    def __init__(self, image, hz, festival):
        w, h = image.size
        self.image = image
        self.festival = festival
        self.radius = max(1, round(min(h*.3, w*.48)))
        self.unit = self.radius / 240
        self.origin = (w//2 - self.radius, hz - self.radius)
        self.water = (self.origin[0], hz + 1)
        self.size = (2*self.radius, self.radius)
        self.ink = Image.new("L", (1920, 960))
        self.light = Image.new("L", self.ink.size)
        self.draw = ImageDraw.Draw(self.ink)
        self.highlights = ImageDraw.Draw(self.light)

    @staticmethod
    def xy(x, y):
        return round(960 + 4*x), round(960 - 4*y)

    def line(self, points, width=1, alpha=200):
        self.draw.line([self.xy(*p) for p in points], alpha,
                       max(1, round(width*4)), joint="curve")

    def star(self, x, y, r):
        x, y = self.xy(x, y)
        self.draw.ellipse(box(x, y, 2.5*r), 230)
        self.highlights.ellipse(box(x, y, 1.75*r), 220)
        if r > 2:
            self.highlights.polygon([(x+dx*r, y+dy*r) for dx, dy in
                                     ((0,-6), (1,-1), (4,0), (1,1),
                                      (0,6), (-1,1), (-4,0), (-1,-1))], 216)

    def ouroboros(self):
        # Distances along and across the coil, measured from the jaws.
        def coil(s, offset):
            a = .84 + s/133
            return (133+offset)*math.sin(a), (133+offset)*math.cos(a)

        def edge(s):
            return 4.7 if s < -6 else .25 + 4.45*math.sin((s+6)*.0145)

        # The tail narrows as it returns from the water into the open mouth.
        for start, end in ((-325, -26), (-6, 103)):
            for sign in (-1, 1):
                self.line([coil(s, sign*edge(s)) for s in range(start, end+1)],
                          1.15, 194 if sign == 1 else 155)
            for s in range(start+3, end-2, 6):
                k = edge(s)
                self.line([coil(s, k*.83), coil(s+1.7, k*.33),
                           coil(s+1.9, 0), coil(s, -k*.73)], .65, 119)
                self.line([coil(s+2.5, k*.55), coil(s+3.5, k*.25)], .55, 94)

        head = [(-26,4.7), (-21,5.6), (-16,8), (-11,8.3), (-6,6.8),
                (2,4.5), (4,3), (3,1.6), (-3,1.1), (-11,-1), (-6,-1.2),
                (2,-2.4), (1,-4), (-6,-6), (-14,-7), (-21,-5), (-26,-4.7)]
        self.line([coil(*p) for p in head], 1.2, 220)
        for path in [[(-23,4), (-16,5.5), (-11,5), (-6,3.5)],
                     [(-21,-4), (-15,-3.5), (-11,-1)], [(-18,3), (-15,0), (-11,-1)]]:
            self.line([coil(*p) for p in path], .75, 164)
        self.draw.ellipse(box(*self.xy(*coil(0, 3.1)), 2.6), 211)
        self.highlights.ellipse(box(*self.xy(*coil(-11, 2.3)), 7), 255)

    def tree(self):
        rng = random.Random(508)

        def branch(x, y, angle, length, depth):
            bend = rng.uniform(-.4, .4)
            points = [(x, y)]
            for i in range(5):
                a = angle + bend*(i/4-.5)
                x += math.sin(a)*length/5
                y += math.cos(a)*length/5
                points.append((x, y))
            self.line(points, .65 + depth*.22, 152 + depth*12)
            if depth:
                for side in (-1, 1):
                    branch(x, y, angle*.82 + bend*.5 + side*rng.uniform(.26, .75),
                           length*rng.uniform(.56, .81), depth-1)
            elif rng.random() < .29:
                self.star(x, y, rng.uniform(1, 3))

        # Sweep the main limbs out from a common, gently twisting trunk.
        limbs = [
            ((0,0), (-14,48), (12,76), (-2,107), -.22, 28, 3),
            ((-4,25), (-3,65), (-48,43), (-71,72), -1.13, 33, 3),
            ((-4,32), (1,63), (50,49), (66,82), 1.05, 32, 3),
            ((-2.5,51), (-1,79), (-35,78), (-41,106), -.67, 25, 3),
            ((.5,68), (7,95), (34,87), (38,113), .48, 28, 3),
            ((-36,54), (-49,60), (-58,80), (-78,92), -.65, 20, 2),
            ((35,59), (46,63), (49,85), (51,91), .12, 17, 2),
        ]
        for start, a, b, end, angle, length, depth in limbs:
            points = []
            for i in range(25):
                t = i/24
                points.append(tuple(p*(1-t)**3 + 3*q*t*(1-t)**2 + 3*r*t*t*(1-t) + s*t**3
                                    for p, q, r, s in zip(start, a, b, end)))
            self.line(points, 1.65, 200)
            branch(*end, angle, length, depth)
        for x, y, angle, length in [
            (-58,61,-1.62,24), (-28,53,-.32,17), (-2,107,-.87,17),
            (2,84,.16,24), (42,61,1.56,26), (66,82,.47,23),
        ]:
            branch(x, y, angle, length, 2)

    def constellation(self):
        fork, bud = (-7, 65), (3, 117)
        paths = [
            [(0,0), (4,32), fork, bud],
            [fork, (-53,71), (-104,118), (-42,108), fork],
            [fork, (28,113), (98,135), (65,85), fork],
            [bud, (-17,146), (6,180), (20,151), bud],
        ]
        for path in paths:
            self.line(path, .9, 124)
        for x, y in dict.fromkeys(p for path in paths for p in path):
            self.star(x, y, 3.6 if (x, y) in (fork, (6,180), (-104,118), (98,135)) else 2)

    def eclipse(self):
        rng = random.Random(618)
        for _ in range(145):
            a = rng.random()*math.pi
            length = 105 + rng.random()**3*107
            width = rng.uniform(.5, 2.5)
            alpha = rng.randrange(25, 89)
            for i in range(8):
                radii = (102 + (length-102)*k/8 for k in (i, i+1))
                self.line([(r*math.cos(a), r*math.sin(a)) for r in radii],
                          width, round(alpha*(1-i/8)))
        rays = self.ink.resize(self.size).filter(ImageFilter.GaussianBlur(2*self.unit))
        self.image.paste(LIGHT, self.origin, rays)
        self.draw.rectangle((0, 0, *self.ink.size), 0)
        disc = box(*self.xy(0, 0), 408)
        self.draw.ellipse(disc, 243)
        self.image.paste("#0c0b22", self.origin, self.ink.resize(self.size))
        self.draw.ellipse(disc, 0, 230, 6)
        self.highlights.ellipse(disc, outline=145, width=3)

        # The corona scatters into shorter glints towards the foreground.
        glints = Image.new("L", self.ink.size)
        draw = ImageDraw.Draw(glints)
        for _ in range(210):
            t = rng.random()**1.6
            x = 960 + rng.gauss(0, 91 + t*59)
            y = 800*t
            width = rng.uniform(8, 120)*(1-.75*t)
            draw.ellipse(box(x, y, width, rng.uniform(1, 3.6)),
                         round(rng.uniform(75, 194)*(1-t**2)))
        glints = glints.resize(self.size, Image.Resampling.LANCZOS)
        self.image.paste(GOLD, self.water, glints.filter(ImageFilter.GaussianBlur(6*self.unit)))
        self.image.paste(LIGHT, self.water, glints)

    def reflect(self, mask):
        reflected = mask.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        rng = random.Random(71)
        for y in range(4, 203, 9):
            top = round((y+rng.uniform(-3, 3))*self.unit)
            bottom = top + max(1, round(rng.uniform(1, 3)*self.unit))
            band = (0, top, reflected.width, bottom)
            strip = reflected.crop(band)
            reflected.paste(0, band)
            dx = round(rng.choice((-1, 1))*rng.uniform(2, 7)*self.unit)
            reflected.paste(strip.point(lambda v: v*.62), (dx, top))
        return reflected.filter(ImageFilter.GaussianBlur(.65*self.unit))

    def paint(self, name):
        getattr(self, name)()
        ink = self.ink.resize(self.size, Image.Resampling.LANCZOS)
        light = self.light.resize(self.size, Image.Resampling.LANCZOS)
        glow = ink.filter(ImageFilter.GaussianBlur(5*self.unit))
        glow = glow.point(lambda v: v * (3.2 if self.festival else 1.45))
        if self.festival or name == "eclipse":
            halo = ink.filter(ImageFilter.GaussianBlur(18*self.unit))
            self.image.paste(GOLD, self.origin, halo.point(lambda v: v*4))
        self.image.paste(GOLD, self.origin, glow)
        self.image.paste(LIGHT if name == "eclipse" else GOLD, self.origin, ink)
        self.image.paste(MINT if name == "ouroboros" else PAPER, self.origin, light)
        if name != "eclipse":
            mirror = self.reflect(ImageChops.lighter(ink, light))
            water_glow = glow.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            self.image.paste(TEAL, self.water, water_glow.point(lambda v: v*.55))
            self.image.paste(MINT, self.water, mirror.point(lambda v: v*.65))
            if name == "ouroboros":
                self.image.paste(GOLD, self.water, mirror.point(lambda v: v*.2))


def render_base(w, h, bucket, season, festival, emblem):
    hz = int(h*.56)
    image = gradient(w, h, hz, bucket, season)
    draw = ImageDraw.Draw(image, "RGBA")
    rng = random.Random(42)
    s = w / 1920
    day = bucket == "day"
    for _ in range(int(hz * (.45 if day else 2.13))):
        x, y = rng.random()*w, rng.random()**1.3 * hz*.95
        radius = rng.uniform(.2, .9)*s
        alpha = int(rng.uniform(.3, 1) * (82 if day else 255))
        gold = rng.random() < .1
        color = (212, 175, 55) if gold else (236, 230, 214)
        draw.ellipse(box(x, y, radius), color + (alpha,))
        ry = hz + (hz-y)*.85
        reflection = (79, 179, 169) if gold else (192, 200, 216)
        draw.rectangle(box(x, ry, radius*1.6, radius*.4), reflection + (alpha//5,))
    for _ in range(60):
        y = rng.uniform(hz + 6*s, h)
        width, x = rng.uniform(10*s, w*.12), rng.random()*w
        draw.rectangle((x, y, x+width, y+s), (127, 209, 200, rng.randrange(10, 26)))
    for x in range(w):
        draw.point((x, hz), (212, 175, 55, int(230*(1-abs(2*x/w-1)))))
    if emblem == "hexagram":
        hexagram(image, hz, festival)
    else:
        Emblem(image, hz, festival).paint(emblem)
    return image


def base_image(w, h, bucket, season, festival, cache, emblem):
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
        path = cache / f"shore-{w}x{h}-{bucket}-{season}-{int(festival)}-{emblem}.png"
        try:
            with Image.open(path) as cached:
                if cached.size == (w, h) and cached.mode == "RGB":
                    cached.load()
                    # Keep the decoded image, without copying its pixels.
                    return cached
        except OSError:
            pass
    image = render_base(w, h, bucket, season, festival, emblem)
    if cache:
        temp = path.with_suffix(f".{os.getpid()}.tmp")
        try:
            image.save(temp, format="PNG", optimize=False, compress_level=3)
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)
    return image


def moon(image, now, south, bucket):
    w, h = image.size
    hz = int(h*.56)
    x, y = round(w*.22), round(hz*.3)
    r = max(2, round(min(w*.018, h*.04)))
    phase = ((now - 947182440) % 2551443) / 2551443
    cosine = math.cos(math.tau * phase)
    right = (phase < .5) != south
    alpha = 104 if bucket == "day" else 255

    # At each latitude the terminator is the limb scaled by cos(phase).
    # Keep the dark side translucent, and scatter the same lit spans below.
    n = r * 4
    mask = Image.new("L", (2*n, 2*n))
    draw = ImageDraw.Draw(mask)
    for row in range(2*n):
        limb = math.sqrt(n*n - (row+.5-n)**2)
        a, b = (limb*cosine, limb) if right else (-limb, -limb*cosine)
        if round(b) > round(a):
            draw.line((n+round(a), row, n+round(b)-1, row), alpha)
    mask = mask.resize((2*r, 2*r), Image.Resampling.LANCZOS)
    glow = Image.new("L", (6*r, 6*r))
    glow.paste(mask, (2*r, 2*r))
    glow = glow.filter(ImageFilter.GaussianBlur(.65*r))
    image.paste(SILVER, (x-3*r, y-3*r), glow.point(lambda v: v*.34))
    ImageDraw.Draw(image, "RGBA").ellipse(box(x, y, r), (25, 23, 60, alpha//4))
    image.paste("#e5e7e5", (x-r, y-r), mask)

    rng = random.Random(113)
    ry = hz + (hz-y)*.9
    for k in range(15):
        row = round((14-k)*(2*r-1)/14)
        band = mask.crop((0, row, 2*r, row+1))
        width = round(r*rng.uniform(2.1, 3.3))
        band = band.resize((width, max(1, round(r*.067))))
        dx = round(rng.uniform(-.17, .17)*r)
        image.paste(SILVER, (x-width//2+dx, round(ry + (k-7)*r*.16)),
                    band.point(lambda v: v*(.45-.02*k)))


class Shore:
    """Local drawing coordinates in thousandths of image height, rooted at Ouro."""

    def __init__(self, image):
        w, h = image.size
        self.image = image
        self.unit = min(h, w / 1.32) / 1000
        self.x, self.y = round(w*.26), round(h*.803)
        self.scale = max(3, math.ceil(self.unit*1.5))
        self.layer = Image.new("RGBA", (580*self.scale, 420*self.scale))
        self.draw = ImageDraw.Draw(self.layer)

    def finish(self):
        size = (max(1, round(580*self.unit)), max(1, round(420*self.unit)))
        layer = self.layer.resize(size, Image.Resampling.LANCZOS)
        self.image.paste(layer, (self.x-round(344*self.unit), self.y-round(270*self.unit)), layer)

    def xy(self, x, y):
        return round((344+x)*self.scale), round((270+y)*self.scale)

    def oval(self, x, y, rx, ry, fill, edge=None, width=1):
        bounds = self.xy(x-rx, y-ry) + self.xy(x+rx, y+ry)
        self.draw.ellipse(bounds, fill, edge, max(1, round(width*self.scale)))

    def rounded(self, x, y, w, h, radius, fill, edge=None, width=1):
        bounds = self.xy(x, y) + self.xy(x+w, y+h)
        self.draw.rounded_rectangle(bounds, radius*self.scale, fill, edge,
                                    max(1, round(width*self.scale)))

    def polygon(self, points, color):
        self.draw.polygon([self.xy(*p) for p in points], color)

    def line(self, points, color, width=2):
        self.draw.line([self.xy(*p) for p in points], color,
                       max(1, round(width*self.scale)), joint="curve")
        for x, y in (points[0], points[-1]):
            self.oval(x, y, width/2, width/2, color)

    def curve(self, start, control, end, color, width=2):
        points = []
        for i in range(17):
            t = i / 16
            points.append(tuple(a*(1-t)**2 + 2*b*(1-t)*t + c*t*t
                                for a, b, c in zip(start, control, end)))
        self.line(points, color, width)

    def leaf(self, x, y, dx, dy, size, color, vein=None):
        # A tapered blade with its midrib pointing towards the tip.
        length = math.hypot(dx, dy)
        nx, ny = -dy/length, dx/length
        points = []
        for i in range(16):
            t = (1 - math.cos(i*math.pi/8))/2
            offset = math.sin(i*math.pi/8) * size * (1.22-t*.55)
            points.append((x + t*dx + nx*offset, y + t*dy + ny*offset))
        self.polygon(points, color)
        if vein:
            self.line([(x, y), (x+.72*dx, y+.72*dy)], vein, size*.16)

    def flower(self, x, y, r, color=ROSE):
        for i in range(5):
            a = math.tau*i/5
            self.oval(x+.57*r*math.sin(a), y-.57*r*math.cos(a), r*.48, r*.48, color)
        self.oval(x, y, r*.36, r*.36, LIGHT)

    def star(self, x, y, r, color, rays=4):
        points = []
        for i in range(2*rays):
            a = math.pi*i/rays
            size = r if i % 2 == 0 else r*.3
            points.append((x+size*math.sin(a), y+size*math.cos(a)))
        self.polygon(points, color)

    def glow(self, x, y, radius, color, strength=100):
        # Diffuse light goes behind the ink, directly on the underlying water.
        r = max(1, round(radius*self.unit))
        mask = Image.new("L", (2*r, 2*r))
        ImageDraw.Draw(mask).ellipse(box(r, r, r*.31), strength)
        mask = mask.filter(ImageFilter.GaussianBlur(r*.23))
        self.image.paste(color, (self.x+round(x*self.unit)-r, self.y+round(y*self.unit)-r), mask)

    def roots(self, x, spread, length):
        for sign in (-1, 1):
            for i in range(3):
                start = (x + sign*spread*.3, 18)
                end = (x + sign*spread*(.19+i*.41), 18+length*(1-i*.17))
                mid = (x + sign*spread*(.32+i*.19), 18+length*.34)
                color = GOLD if i == 0 else TEAL
                self.line([start, mid], "#805f49", 2.6)
                bend = (mid[0], end[1]-length*.18)
                self.curve(mid, bend, end, "#805f49", 2.6)
                self.curve(mid, bend, end, color, 1.2)
                ex, ey = end
                self.glow(ex, ey+7, 16, color, 145)
                self.star(ex, ey+7, 4+i%2*2, LIGHT if i == 0 else MINT)
                self.oval(ex+sign*5, ey+17, 1.3, 1.3, GOLD)
        self.glow(x, 32+length, 26, GOLD, 150)
        self.star(x, 32+length, 9, LIGHT, 6)

    def garden(self, stage):
        if not stage:
            return
        x = -190
        if stage <= 2:
            top = -38 if stage == 1 else -84
            self.curve((x, 2), (x+9, top*.45), (x, top), MOSS, 4)
            for i in range(1 if stage == 1 else 3):
                y = top + 9 + i*22
                self.leaf(x+2, y, -22-i*3, -16, 7, LEAF, MOSS)
                self.leaf(x+2, y+3, 24+i*3, -19, 8, "#70a065", MOSS)
            self.leaf(x, top+3, 5, -19, 5, "#bbce74")
            return

        s = .63 if stage == 3 else 1
        self.polygon([(x-23*s, 5), (x-9*s, -20*s), (x-16*s, -81*s),
                      (x+3*s, -135*s), (x+10*s, -132*s), (x, -75*s),
                      (x+10*s, -25*s), (x+26*s, 4)], "#5e4241")
        self.line([(x+6*s, -5), (x-7*s, -74*s), (x+5*s, -132*s)], BARK, 5*s)
        rng = random.Random(308)
        branches = [(-70, -108, 39), (56, -116, 39), (-43, -156, 50),
                    (37, -163, 46), (-4, -196, 51), (-8, -130, 36)]
        for dx, dy, _ in branches:
            self.curve((x-5*s, -44*s), (x+dx*s, -69*s),
                       (x+dx*s, dy*s), "#714638", 8*s)
        for dx, dy, radius in branches:
            cx, cy, r = x+dx*s, dy*s, radius*s
            self.oval(cx, cy, r, r*.86, "#245459")
            for i in range(11):
                a = math.tau*i/11
                color = "#346859" if i < 6 else MOSS
                self.oval(cx+math.cos(a)*r*.72, cy+math.sin(a)*r*.52, r*.46, r*.45, color)
            for _ in range(18):
                px, py = cx+rng.uniform(-.83, .83)*r, cy+rng.uniform(-.7, .45)*r
                self.leaf(px, py, rng.choice((-8, 8))*s, -7*s, 3*s,
                          rng.choice((LEAF, "#68995e", "#559575")))
            self.star(cx-7*s, cy-3*s, 5*s, LIGHT)

    def island(self, season, stage, dj):
        rng = random.Random(52)
        # Waterline, broken reflection and the roots beneath the soil.
        self.oval(-54, 28, 277, 17, "#070e22ac")
        for i in range(22):
            x, y = rng.uniform(-298, 161), rng.uniform(32, 70)
            self.oval(x, y, rng.uniform(8, 37), .85, "#55999869")
        if dj:
            self.glow(5, 37, 133, TEAL, 195)
            for i, color in enumerate(("#7fd1c8ce", "#4fb3a99c", "#4fb3a96b")):
                rx, ry = 126+i*37, 28+13*i
                self.oval(0, 24, rx, ry, None, "#4fb3a920", 8)
                self.oval(0, 24, rx, ry, None, color, 2)
        self.roots(0, 55, 69)
        if stage == 4:
            self.roots(-190, 47, 51)
        self.oval(-54, 22, 258, 14, "#332634")
        self.oval(-54, 14, 246, 16, "#624037")
        for _ in range(42):
            x = rng.uniform(-272, 169)
            self.oval(x, rng.uniform(15, 21), rng.uniform(2, 9), 1.2, "#976043")
        self.oval(-54, 8, 253, 12, "#29504b")
        self.oval(-44, 5, 229, 11, MOSS)
        for i in range(43):
            x = -299+i*11.4
            y = 5 + 12*((x+59)/245)**2 - rng.uniform(0, 6)
            self.oval(x, y, rng.uniform(8, 20), rng.uniform(4, 9), MOSS if i%3 else "#547e51")

        self.garden(stage)
        for i in range(94):
            x = rng.uniform(-297, 179)
            y = 6 + 10*((x+58)/244)**2 + rng.uniform(-5, 5)
            height = rng.uniform(6, 24) if abs(x) > 60 else rng.uniform(3, 7)
            dx = rng.uniform(-10, 10)
            self.leaf(x, y, dx, -height, height*.16,
                      rng.choice(("#375e48", "#73a15d", LEAF, "#acba69")))
            if season == "winter":
                self.line([(x+dx*.74, y-height*.74), (x+dx, y-height)], "#e2f1ef", 1.7)
            if season == "spring" and i % 5 == 0:
                self.flower(x+dx, y-height, rng.uniform(3.2, 5.6), "#ed9db2")
        # A little ember mushroom, with a flared cap and pale flecks.
        self.rounded(102, -26, 10, 33, 5, "#edc999", INK, 2)
        self.oval(107, -24, 22, 7, "#8c4245")
        self.polygon([(85, -24), (91, -36), (104, -46), (110, -46),
                      (123, -36), (129, -24)], EMBER)
        self.oval(107, -25, 22, 4, EMBER)
        for dx, dy, r in ((-9, -31, 3), (3, -38, 2.5), (11, -29, 2)):
            self.oval(107+dx, dy, r, r*.82, PAPER)
        if season == "summer":
            for _ in range(24):
                x, y = rng.uniform(-300, 195), rng.uniform(-107, -12)
                if abs(x) > 83:
                    self.glow(x, y, 18, GOLD, 172)
                    self.oval(x, y, 1.9, 1.9, LIGHT)

    def sprout(self, mood):
        if mood in ("error", "sleep"):
            stem, blade = (BARK, "#bd794a") if mood == "error" else (MOSS, LEAF)
            self.curve((0, -134), (-3, -206), (-42, -175), stem, 5)
            self.leaf(-41, -176, -23, 12, 8, blade, stem)
            self.leaf(-38, -178, 5, 26, 8, blade, stem)
            self.leaf(-23, -182, -17, -15, 7, blade, stem)
            return
        self.curve((0, -135), (3, -158), (-7, -181), MOSS, 6)
        self.leaf(-5, -174, -35, -16, 10, LEAF, MOSS)
        self.leaf(-4, -170, 33, -23, 10, "#70a962", MOSS)
        self.leaf(-6, -178, -7, -34, 9, "#abca6b", MOSS)
        if mood == "bloom":
            self.flower(-10, -202, 17, "#efa0ba")
            self.flower(-38, -185, 10)
            self.flower(28, -191, 11)
            self.star(53, -185, 12, LIGHT)
            self.star(66, -167, 5, GOLD)

    def face(self, mood):
        for sign in (-1, 1):
            x, y = sign*26, -82
            self.oval(x+sign*12, y+11, 8, 4, "#efaf9b")
            eye = "#ae761e"
            if mood == "sleep":
                self.line([(x-9, y+2), (x+9, y+2)], eye, 4)
            elif mood == "error":
                for d in (-6, 6):
                    self.line([(x-6, y-d), (x+6, y+d)], eye, 4)
            elif mood == "think":
                self.oval(x, y, 5, 6, eye)
            else:
                bend = -1 if mood == "bloom" else 1
                self.curve((x-9, y-3*bend), (x, y+13*bend), (x+9, y-3*bend), eye, 4.2)
        if mood == "sleep":
            self.oval(0, -67, 3.5, 4, BARK)
        else:
            bend = -1 if mood == "error" else 1
            self.curve((-9, -68), (0, -68+10*bend), (9, -68), BARK, 3)

    def accents(self, mood):
        violet = "#b49afa"
        if mood == "sleep":
            for x, y, r in ((73, -130, 6), (91, -150, 8), (107, -177, 10)):
                self.line([(x-r, y-r), (x+r, y-r), (x-r, y+r), (x+r, y+r)], violet, 3.5)
        elif mood == "think":
            self.curve((79, -145), (82, -162), (98, -155), violet, 5)
            self.curve((98, -155), (109, -147), (94, -138), violet, 5)
            self.line([(94, -138), (91, -132)], violet, 5)
            self.oval(90, -122, 3.5, 3.5, violet)
        elif mood == "dj":
            angles = (i*math.pi/32 for i in range(33))
            band = [(70*math.cos(a), -93-61*math.sin(a)) for a in angles]
            self.line(band, INK, 11)
            self.line(band, TEAL, 6)
            for sign in (-1, 1):
                x = sign*68
                self.leaf(x*.95, -116, sign*12, -19, 5, LEAF)
                self.oval(x, -91, 16, 21, INK)
                self.flower(x, -91, 16, "#e085a6")
            for x, y, color in ((-85, -159, MINT), (95, -152, "#efa0ba")):
                self.oval(x, y, 7, 5, color)
                self.line([(x+5, y), (x+5, y-24)], color, 3)
                self.curve((x+5, y-24), (x+8, y-16), (x+16, y-16), color, 4)

    def ouro(self, mood):
        self.glow(0, -83, 165, LIGHT, 72)
        self.oval(0, 4, 54, 7, "#223a39")
        self.sprout(mood)
        for sign in (-1, 1):
            raised = mood == "bloom" or (mood == "greet" and sign == 1)
            x, y = (sign*89, -80) if raised else (sign*65, -24)
            for color, width in ((INK, 15), (MOSS, 10)):
                self.curve((sign*31, -36), (sign*75, -27), (x, y), color, width)
            self.oval(x, y, 10, 11, PAPER, INK, 2.5)
            if raised:
                self.leaf(x-sign*6, y+16, sign*20, -5, 5, LEAF)
        self.rounded(-38, -63, 76, 70, 16, "#d5bc95", INK, 3)
        self.rounded(-34, -53, 65, 54, 13, PAPER)
        self.star(0, -26, 15, "#ba8026", 6)
        self.star(0, -26, 8, LIGHT, 6)
        self.rounded(-65, -134, 130, 86, 30, "#d6bd96", INK, 3)
        self.rounded(-61, -126, 122, 71, 26, "#fff0d4")
        self.face(mood)
        # Scalloped moss cap, leaves and the two flowers of the crown.
        self.rounded(-69, -147, 138, 46, 21, "#305849", INK, 3)
        for i in range(-2, 3):
            self.oval(i*23, -128 + i*i, 20, 21, MOSS)
            self.leaf(i*23-10, -126+i*i, 20, -13, 7, "#73a35c", MOSS)
        for x in (-42, 42):
            self.flower(x, -121, 15, "#ed95af")
        self.accents(mood)


def seasonal_water(image, season):
    w, h = image.size
    rng = random.Random(247)
    draw = ImageDraw.Draw(image, "RGBA")
    if season == "winter":
        for _ in range(115):
            x, y = rng.random()*w, rng.random()*h*.9
            r = rng.uniform(.0007, .0024)*h
            draw.ellipse(box(x, y, r, r*1.15), (232, 242, 255, rng.randrange(82, 199)))
    elif season == "autumn":
        for _ in range(23):
            x, y = rng.random()*w, rng.uniform(.59, .98)*h
            r = rng.uniform(.004, .012)*h
            dy = rng.uniform(-.6, .6)*r
            draw.ellipse(box(x, y+r*.35, r*1.4, .6), (236, 230, 214, 66))
            draw.polygon([(x-r, y-dy), (x-r*.44, y-r*.5-dy*.44),
                          (x+r*.3, y-r*.42+dy*.3), (x+r, y+dy),
                          (x+r*.26, y+r*.33+dy*.26), (x-r*.6, y+r*.3-dy*.6)],
                         rng.choice((BARK, EMBER, "#b46b41")))
            draw.line((x-r*1.4, y-dy*1.4, x+r*.55, y+dy*.55),
                      (153, 94, 69, 215), max(1, round(h/1400)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("width", type=int)
    parser.add_argument("height", type=int)
    parser.add_argument("out", type=Path)
    parser.add_argument("--now", type=int, default=int(time.time()))
    parser.add_argument("--state", type=Path)
    parser.add_argument("--garden", type=Path)
    parser.add_argument("--mood", choices=MOODS)
    parser.add_argument("--music", type=int, choices=(0, 1))
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--emblem", choices=EMBLEMS,
                        default=os.getenv("COSMOS_EMBLEM") or "tree")
    parser.add_argument("--hemisphere", choices=("north", "south"),
                        default=os.getenv("COSMOS_HEMISPHERE", "north"))
    args = parser.parse_args()
    if args.emblem not in EMBLEMS:
        parser.error(f"invalid COSMOS_EMBLEM: {args.emblem!r}")
    if args.width < 1 or args.height < 2:
        parser.error("expected width >= 1 and height >= 2")
    local = datetime.fromtimestamp(args.now)
    bucket, season, festival = sky(local, args.hemisphere)
    mood, stage = scene_state(args, local)
    image = base_image(args.width, args.height, bucket, season, festival, args.cache, args.emblem)
    moon(image, args.now, args.hemisphere == "south", bucket)
    seasonal_water(image, season)
    shore = Shore(image)
    shore.island(season, stage, mood == "dj")
    shore.ouro(mood)
    shore.finish()
    image.save(args.out, optimize=False, compress_level=3)
    print("saved", args.out)


if __name__ == "__main__":
    main()
