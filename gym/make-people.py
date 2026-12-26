"""Draw every move as a flat, coloured illustration of a person on a pastel circle. Run from gym/:
    python3 make-people.py              # all 77 pictures (tai chi, posture, library)
    python3 make-people.py cat-cow      # only the names you give

Version 2 replaced the gold stick figures with these. The poses are not new: they come from the
joint positions in make-illustrations.py (tai chi, posture) and make-library-illustrations.py
(library). This script only changes how a pose is drawn:
  - a person with skin, hair, a face, a top with sleeves, trousers and shoes, not lines
  - limbs that taper (wide at the hip or shoulder, narrow at the wrist or ankle)
  - the far arm and leg in a darker shade, so a side-on figure has depth
  - a small cast of original characters (nobody's likeness), chosen per move
  - a pastel circle behind the figure, one colour per body area, transparent outside it
  - the figure is fitted to the circle from the space it moves in, so floor moves fill it too
Output: photos/<set>/<name>.webp (animated, 600x600) and photos/<set>/thumbs/<name>.webp (200x200).
"""
import importlib.util
import json
import math
import os
import sys
import zlib
from multiprocessing import Pool

from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


base = _load('base', 'make-illustrations.py')
lib = _load('lib', 'make-library-illustrations.py')

W, H = base.W, base.H           # pose coordinates are fractions of this 640x760 canvas
S = 600                         # output size (square)
SS = 3                          # supersampling for smooth edges
FPS = base.FPS

# ---- look -------------------------------------------------------------------------------------

BG = {  # one pastel per body area
    'tai-chi': (252, 238, 200), 'neck': (232, 226, 248), 'shoulders': (220, 235, 250),
    'upper-back': (253, 228, 214), 'chest': (250, 221, 230), 'lower-back': (252, 241, 201),
    'hips': (221, 243, 228), 'hamstrings': (226, 240, 236), 'quads': (253, 230, 207),
    'calves': (230, 236, 252), 'wrists': (243, 229, 245), 'full-body': (225, 241, 220),
}

# Original characters: skin, darker skin (far limbs, ears), hair, hair style, top, trousers, shoes
CAST = [
    dict(skin=(198, 140, 98), hair=(46, 30, 24), style='bun', top=(240, 124, 92), legs=(46, 53, 86), shoe=(250, 250, 250)),
    dict(skin=(244, 202, 170), hair=(150, 70, 38), style='short', top=(58, 168, 156), legs=(58, 58, 70), shoe=(245, 245, 240)),
    dict(skin=(124, 78, 52), hair=(28, 22, 20), style='curly', top=(234, 180, 62), legs=(78, 48, 82), shoe=(250, 250, 250)),
    dict(skin=(236, 190, 150), hair=(196, 196, 204), style='bob', top=(150, 134, 214), legs=(40, 46, 76), shoe=(240, 240, 245)),
    dict(skin=(160, 108, 74), hair=(30, 24, 22), style='pony', top=(92, 140, 226), legs=(54, 54, 62), shoe=(250, 250, 250)),
]
TAI_CHI_CAST = 3                # the same calm teacher for all 15 tai chi moves

# moves drawn lying on the back: the face looks up, not at the floor
FACE_UP = {'glute-bridge', 'knee-to-chest', 'pelvic-tilt', 'figure-four-lying', 'lying-hamstring-stretch'}

PROP = (214, 196, 172)          # chair, table, bench: light wood


def shade(c, f):
    return tuple(max(0, min(255, round(v * f))) for v in c)


# ---- vector helpers ---------------------------------------------------------------------------

def sub(a, b): return (a[0] - b[0], a[1] - b[1])
def addv(a, b): return (a[0] + b[0], a[1] + b[1])
def mul(a, k): return (a[0] * k, a[1] * k)
def length(a): return math.hypot(a[0], a[1])


def unit(a, fallback=(0, -1)):
    n = length(a)
    return (a[0] / n, a[1] / n) if n > 1e-6 else fallback


def lerp(a, b, t): return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


class Pen:
    """Draws in pose space (canvas pixels of 640x760) onto the supersampled output."""

    def __init__(self, img, scale, ox, oy):
        self.d = ImageDraw.Draw(img)
        self.k, self.ox, self.oy = scale * SS, ox * SS, oy * SS

    def P(self, p):
        return (p[0] * self.k + self.ox, p[1] * self.k + self.oy)

    def circle(self, c, r, fill):
        x, y = self.P(c)
        r *= self.k
        self.d.ellipse([x - r, y - r, x + r, y + r], fill=fill)

    def limb(self, a, b, ra, rb, fill):
        """A tapered capsule: radius ra at a, rb at b."""
        A, B = self.P(a), self.P(b)
        ra, rb = ra * self.k, rb * self.k
        d = sub(B, A)
        n = unit((-d[1], d[0]), (1, 0))
        self.d.polygon([addv(A, mul(n, ra)), addv(B, mul(n, rb)), addv(B, mul(n, -rb)), addv(A, mul(n, -ra))], fill=fill)
        for c, r in ((A, ra), (B, rb)):
            self.d.ellipse([c[0] - r, c[1] - r, c[0] + r, c[1] + r], fill=fill)

    def poly(self, pts, fill):
        self.d.polygon([self.P(p) for p in pts], fill=fill)

    def rect(self, x1, y1, x2, y2, fill, radius=4):
        a, b = self.P((x1, y1)), self.P((x2, y2))
        self.d.rounded_rectangle([min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])],
                                 radius=radius * self.k, fill=fill)

    def ellipse(self, c, rx, ry, fill):
        x, y = self.P(c)
        self.d.ellipse([x - rx * self.k, y - ry * self.k, x + rx * self.k, y + ry * self.k], fill=fill)


# ---- the person -------------------------------------------------------------------------------

R_HEAD = 47


def px(pose, k):
    x, y = pose[k]
    return (x * W, y * H)


def is_side(pose):
    return length(sub(px(pose, 'l_shoulder'), px(pose, 'r_shoulder'))) < 22


def draw_head(pen, c, up, face, who, front_view, turn=0.0):
    r = R_HEAD
    back = mul(face, -1)
    skin, hair = who['skin'], who['hair']
    # hair that sits behind the head
    if who['style'] == 'bun':
        pen.circle(addv(c, addv(mul(up, r * 0.78), mul(back, 0 if front_view else r * 0.55))), r * 0.42, hair)
    if who['style'] == 'pony' and not front_view:
        pen.limb(addv(c, addv(mul(back, r * 0.8), mul(up, r * 0.2))), addv(c, addv(mul(back, r * 1.25), mul(up, -r * 0.6))), r * 0.3, r * 0.2, hair)
    if who['style'] == 'bob' or (who['style'] == 'pony' and front_view):
        pen.ellipse(addv(c, mul(up, -r * 0.15)), r * 1.12, r * 1.05, hair) if front_view else \
            pen.circle(addv(c, addv(mul(back, r * 0.25), mul(up, -r * 0.1))), r * 1.02, hair)
    if who['style'] == 'curly':
        for i in range(9):
            a = math.radians(-120 + i * 30)
            dirv = addv(mul(up, math.cos(a)), mul(back if not front_view else (up[1], -up[0]), math.sin(a)))
            pen.circle(addv(c, mul(dirv, r * 0.9)), r * 0.36, hair)
    # hair cap, then the face circle offset forward and down so the hair shows on top and behind
    if front_view:
        pen.circle(addv(c, mul(up, r * 0.1)), r * 1.04, hair)
        fc = addv(c, mul(up, -r * 0.14))
        pen.circle(fc, r * 0.9, skin)
        side_ = (-up[1], up[0])     # picture right, for a head that is upright
        # fringe: a chord across the top of the face
        pts = []
        for i in range(13):
            a = math.radians(-78 + i * 13)
            pts.append(addv(fc, addv(mul(up, r * 0.92 * math.cos(a)), mul(side_, r * 0.92 * math.sin(a)))))
        pen.poly(pts, hair)
        ex = r * 0.32
        eye_c = addv(fc, addv(mul(up, r * 0.02), mul(side_, turn * r * 0.35)))
        for s in (-1, 1):
            if abs(turn) > 0.6 and s == -math.copysign(1, turn):
                continue    # turned away: the far eye is out of sight
            pen.circle(addv(eye_c, mul(side_, s * ex)), r * 0.075, (40, 32, 30))
            pen.circle(addv(eye_c, addv(mul(side_, s * ex * 1.25), mul(up, -r * 0.28))), r * 0.11, shade(skin, 0.92))
        # small smile
        m = addv(eye_c, mul(up, -r * 0.4))
        pen.limb(addv(m, mul(side_, -r * 0.13)), addv(m, mul(side_, r * 0.13)), r * 0.035, r * 0.035, shade(skin, 0.7))
    else:
        pen.circle(addv(c, addv(mul(back, r * 0.12), mul(up, r * 0.08))), r * 1.04, hair)
        fc = addv(c, addv(mul(face, r * 0.2), mul(up, -r * 0.14)))
        pen.circle(fc, r * 0.84, skin)
        pen.circle(addv(fc, addv(mul(face, r * 0.82), mul(up, -r * 0.08))), r * 0.16, skin)        # nose
        pen.circle(addv(fc, addv(mul(face, r * 0.45), mul(up, r * 0.12))), r * 0.08, (40, 32, 30))  # eye
        pen.circle(addv(fc, addv(mul(back, r * 0.12), mul(up, -r * 0.02))), r * 0.2, shade(skin, 0.88))  # ear
        pen.circle(addv(c, addv(mul(face, r * 0.05), mul(up, r * 0.62))), r * 0.5, hair)            # fringe
        pen.circle(addv(c, addv(mul(back, r * 0.45), mul(up, r * 0.35))), r * 0.62, hair)


def foot_dir(pose, s, body_face):
    """Which way the shoe points: the given toe, along a shin that lies on the floor, or forward."""
    f, k = px(pose, s + '_foot'), px(pose, s + '_knee')
    toe = px(pose, s + '_toe') if s + '_toe' in pose else f
    if length(sub(toe, f)) > 3:
        return unit(sub(toe, f))
    shin = unit(sub(f, k))
    if f[1] > 0.92 * H and abs(shin[1]) < 0.45:
        return shin                         # shin flat on the floor: the top of the foot lies flat too
    a, b = (shin[1], -shin[0]), (-shin[1], shin[0])
    return a if a[0] * body_face[0] + a[1] * body_face[1] >= b[0] * body_face[0] + b[1] * body_face[1] else b


def draw_person(pen, pose, who, face_up=False, band=False):
    side = is_side(pose)
    P = lambda k: px(pose, k)
    neck, pelvis = P('neck'), P('pelvis')
    midp = P('mid') if 'mid' in pose else lerp(neck, pelvis, 0.5)
    up_t = unit(sub(neck, pelvis))
    head = P('head')
    up_h = unit(sub(head, neck), up_t)
    face = (up_h[1], -up_h[0])              # side-on figures face left when upright
    body_face = (up_t[1], -up_t[0])
    if face_up and face[1] > 0:
        face = mul(face, -1)
    if face_up and body_face[1] > 0:
        body_face = mul(body_face, -1)
    skin, top, legs, shoe = who['skin'], who['top'], who['legs'], who['shoe']
    far = 0.8 if side else 0.93

    def elbow(s):
        return P(s + '_elbow') if s + '_elbow' in pose else lerp(P(s + '_shoulder'), P(s + '_hand'), 0.5)

    def leg(s, f=1.0):
        hip = pelvis
        if not side:
            sw = unit(sub(P('r_shoulder'), P('l_shoulder')), (1, 0))
            hip = addv(pelvis, mul(sw, -21 if s == 'l' else 21))
        knee, foot = P(s + '_knee'), P(s + '_foot')
        pen.limb(hip, knee, 31, 23, shade(legs, f))
        pen.limb(knee, foot, 23, 15, shade(legs, f))
        fd = foot_dir(pose, s, body_face)
        if side or abs(fd[0]) > 0.5 or abs(fd[1]) < 0.9:
            pen.limb(foot, addv(foot, mul(fd, 30 if side else 18)), 14, 11, shade(shoe, f * 0.97))
        else:
            pen.ellipse(addv(foot, (0, 5)), 19, 12, shade(shoe, f * 0.97))
        pen.limb(foot, lerp(foot, knee, 0.08), 12, 12, shade(skin, f * 0.95))   # ankle

    def arm(s, f=1.0):
        sh, el, hand = P(s + '_shoulder'), elbow(s), P(s + '_hand')
        pen.limb(sh, el, 19, 15, shade(skin, f))
        pen.limb(el, hand, 15, 11, shade(skin, f))
        tip = P(s + '_tip') if s + '_tip' in pose else hand
        if length(sub(tip, hand)) > 3:
            pen.limb(hand, tip, 13, 9, shade(skin, f))
        else:
            pen.circle(hand, 14, shade(skin, f))
        pen.limb(sh, lerp(sh, el, 0.6), 21.5, 18.5, shade(top, f * 0.9))   # short sleeve

    def torso():
        waist = lerp(pelvis, neck, 0.22)
        if side:
            pen.limb(neck, midp, 38, 35, top)
            pen.limb(midp, waist, 35, 34, top)
            pen.limb(waist, pelvis, 34, 33, legs)
            pen.limb(lerp(waist, midp, 0.15), waist, 34.5, 34.5, top)
        else:
            L, R = P('l_shoulder'), P('r_shoulder')
            sw = unit(sub(R, L), (1, 0))
            half = max(14, length(sub(R, L)) / 2)
            hw = max(16, min(half * 0.78, 42))
            wl, wr = addv(waist, mul(sw, -hw)), addv(waist, mul(sw, hw))
            hl, hr = addv(pelvis, mul(sw, -hw)), addv(pelvis, mul(sw, hw))
            pen.poly([hl, wl, wr, hr], legs)
            pen.limb(addv(pelvis, mul(sw, -hw + 22)), addv(pelvis, mul(sw, hw - 22)), 24, 24, legs)
            ml = addv(lerp(neck, waist, 0.55), mul(sw, -hw * 1.02))
            mr = addv(lerp(neck, waist, 0.55), mul(sw, hw * 1.02))
            pen.poly([L, ml, wl, wr, mr, R], top)
            pen.limb(L, R, 19, 19, top)
            pen.limb(wl, wr, 6, 6, top)

    def neck_():
        pen.limb(neck, lerp(neck, head, 0.6), 13, 13, skin)

    if side:
        leg('r', far); arm('r', far)
        neck_(); torso()
        leg('l'); draw_head(pen, head, up_h, face, who, False)
        arm('l')
    else:
        leg('l'); leg('r')
        neck_(); torso()
        turn = 0.0
        if 'nose' in pose:
            n = sub(P('nose'), head)
            turn = max(-1, min(1, n[0] / 27))
        draw_head(pen, head, up_h, (0, 1), who, True, turn)
        arm('l'); arm('r')
    if band:
        pen.limb(P('l_hand'), P('r_hand'), 4, 4, (230, 92, 110))


def draw_props(pen, props, bg):
    wall_c = shade(bg, 0.9)
    for x1, y1, x2, y2 in props:
        x1, x2, y1, y2 = x1 * W, x2 * W, y1 * H, y2 * H
        w, h = x2 - x1, y2 - y1
        if h > 0.8 * H and w > 0.3 * W:          # a wall behind the figure
            pen.rect(x1, y1, x2, y2, wall_c, 8)
        elif h > 0.8 * H:                         # a wall seen edge on: make it a solid block
            cx = (x1 + x2) / 2
            if cx < W / 2:
                pen.rect(cx - 400, y1, cx + 6, y2, wall_c, 4)
            else:
                pen.rect(cx - 6, y1, cx + 400, y2, wall_c, 4)
        else:
            pen.rect(x1, y1, x2, y2, PROP, 5)


def hand_frame(pen, curl, who):
    """Tendon glides: one large open hand, fingers straight (0) or hooked (1)."""
    skin, line = who['skin'], shade(who['skin'], 0.82)
    U = lambda x, y: (x * W, y * H)
    pen.limb(U(0.5, 1.05), U(0.5, 0.80), 70, 66, who['top'])
    pen.limb(U(0.5, 0.74), U(0.5, 0.60), 54, 52, skin)
    pen.rect(0.34 * W, 0.38 * H, 0.66 * W, 0.66 * H, line, 34)
    pen.rect(0.345 * W, 0.385 * H, 0.655 * W, 0.655 * H, skin, 32)
    pen.limb(U(0.37, 0.58), U(0.24, 0.44), 23, 18, line)
    pen.limb(U(0.37, 0.58), U(0.24, 0.44), 20, 15, skin)
    for i, x in enumerate((0.385, 0.462, 0.538, 0.615)):
        top, ln = 0.41, (0.20, 0.23, 0.22, 0.18)[i]
        segs = [(x, top), (x, top - ln * 0.45), (x, top - ln * 0.12)] if curl else [(x, top), (x, top - ln)]
        for a, b in zip(segs, segs[1:]):
            pen.limb(U(*a), U(*b), 19, 18, line)
        for a, b in zip(segs, segs[1:]):
            pen.limb(U(*a), U(*b), 16, 15, skin)


# ---- one move ---------------------------------------------------------------------------------

def poses_of(spec):
    """The (pose, milliseconds) list for one loop, from either generator's spec format."""
    spec = dict(spec)
    if 'path' in spec and spec['path']:
        n = round(spec.get('seconds', 3.0) * FPS)
        return [(spec['path'](i / n), round(1000 / FPS)) for i in range(n)]
    keys, move, hold, loop = spec['keys'], spec.get('move', 0.8), spec.get('hold', 0.25), spec.get('loop', False)
    seq = keys + [keys[0]] if loop else keys + keys[-2::-1]
    out = []
    for a, b in zip(seq, seq[1:]):
        if hold > 0:
            out.append((a, round(hold * 1000)))
        n = max(2, round(move * FPS))
        for i in range(1, n):
            out.append((base.blend(a, b, base.ease(i / n)), round(1000 / FPS)))
    return out


def fit(poses, ground):
    """Scale and offset so the space the figure moves in fills the circle."""
    xs, ys = [], []
    for p, _ in poses:
        for k, (x, y) in p.items():
            xs.append(x * W); ys.append(y * H)
    pad = R_HEAD + 14
    x1, x2, y1, y2 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + 18
    if ground:
        y2 = max(y2, 0.97 * H + 6)
    bw, bh = x2 - x1, y2 - y1
    scale = min(0.96 * S / math.hypot(bw, bh), 0.86 * S / bw, 0.84 * S / bh)
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    return scale, S / 2 - cx * scale, S / 2 - cy * scale + 0.02 * S


def render(poses, who, bg, scale, ox, oy, ground=True, props=(), face_up=False, band=False, art=None):
    big = S * SS
    layer = Image.new('RGBA', (big, big), (0, 0, 0, 0))
    pen = Pen(layer, scale, ox, oy)
    pen.d.rectangle([0, 0, big, big], fill=bg + (255,))
    draw_props(pen, props, bg)
    frames = []
    clean = layer.copy()
    mask = Image.new('L', (big, big), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, big - 1, big - 1], fill=255)
    mask = mask.resize((S, S), Image.LANCZOS)
    xs = None
    if ground:
        xs = [x * W for p, _ in poses for k, (x, y) in p.items() if y * H > 0.8 * H] or \
             [x * W for p, _ in poses for k, (x, y) in p.items()]
    for p, ms in poses:
        img = clean.copy()
        pen = Pen(img, scale, ox, oy)
        if ground and xs:
            cx = (min(xs) + max(xs)) / 2
            pen.ellipse((cx, 0.965 * H + 6), (max(xs) - min(xs)) / 2 + 40, 12, shade(bg, 0.9))
        if art:
            art(pen)
        else:
            draw_person(pen, p, who, face_up=face_up, band=band)
        small = img.resize((S, S), Image.LANCZOS)
        small.putalpha(mask)
        frames.append((small, ms))
    return frames


def job(item):
    folder, name, area, cast_i = item
    spec = SPECS[folder][name]
    who = CAST[cast_i]
    bg = BG.get(area, BG['full-body'])
    spec = dict(spec)
    ground = spec.get('ground', True)
    props = spec.get('props', ())
    if 'frames' in spec:   # tendon glides: hand pictures, not a pose
        poses = [(base.STAND, ms) for _, ms in spec['frames']]
        curls = [0 if i == 0 else 1 for i in range(len(spec['frames']))]
        scale, ox, oy = 0.62, S / 2 - 0.5 * W * 0.62, S / 2 - 0.52 * H * 0.62
        frames = []
        for c, (_, ms) in zip(curls, spec['frames']):
            frames += render([(base.STAND, ms)], who, bg, scale, ox, oy, ground=False,
                             art=lambda pen, c=c: hand_frame(pen, c, who))
    else:
        poses = poses_of(spec)
        scale, ox, oy = fit(poses, ground)
        frames = render(poses, who, bg, scale, ox, oy, ground=ground, props=props,
                        face_up=name in FACE_UP, band=spec.get('band', False))
    os.makedirs(f'{folder}/thumbs', exist_ok=True)
    out = f'{folder}/{name}.webp'
    imgs = [f for f, _ in frames]
    imgs[0].save(out, save_all=True, append_images=imgs[1:], duration=[ms for _, ms in frames], loop=0,
                 quality=82, method=4, lossless=False)
    # the thumbnail shows the pose the move is named for: a quarter of the way through, not the start
    ti = min(len(imgs) - 1, len(imgs) // 4) if 'path' not in spec else 0
    if 'frames' in spec:
        t = imgs[-1]
    else:   # fitted to that one pose, so a small thumbnail shows the person, not the empty space they move through
        one = [poses[ti]]
        t = render(one, who, bg, *fit(one, ground), ground=ground, props=props,
                   face_up=name in FACE_UP, band=spec.get('band', False))[0][0]
    t.resize((200, 200), Image.LANCZOS).save(f'{folder}/thumbs/{name}.webp', quality=85)
    return f'{out} ({len(imgs)} frames, {os.path.getsize(out) // 1024} KB)'


SPECS = {'photos/tai-chi': base.TAI_CHI, 'photos/posture': base.POSTURE, 'photos/library': lib.LIB}


def jobs():
    areas = {e['id']: e['area'] for e in json.load(open(os.path.join(HERE, '..', 'exercises', 'library.json')))['exercises']}
    posture = {m['image'].split('/')[-1][:-5]: m['area'] for m in json.load(open(os.path.join(HERE, 'posture.json')))['movements']}
    pick = lambda name: zlib.crc32(name.encode()) % len(CAST)
    out = []
    for name, spec in base.TAI_CHI.items():
        out.append(('photos/tai-chi', name, 'tai-chi', TAI_CHI_CAST))
    for name, spec in base.POSTURE.items():
        out.append(('photos/posture', name, posture.get(name, 'full-body'), pick(name)))
    for name, spec in lib.LIB.items():
        out.append(('photos/library', name, areas.get(name, 'full-body'), pick(name)))
    return out


if __name__ == '__main__':
    os.chdir(HERE)
    only = set(sys.argv[1:])
    todo = [j for j in jobs() if not only or j[1] in only]
    with Pool(max(1, (os.cpu_count() or 2) - 1)) as pool:
        for line in pool.imap_unordered(job, todo):
            print('wrote', line, flush=True)
