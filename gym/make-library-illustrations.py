"""Animated figures for the stretching library (exercises/library.json). Run from gym/:
    python3 make-library-illustrations.py            # all of them
    python3 make-library-illustrations.py cat-cow    # just one

Same look as make-illustrations.py (gold pictogram on a dark gradient, original drawings, nobody's
likeness), with four additions that stretching needs and the tai chi moves did not:
  - an optional elbow in each arm (shoulder -> elbow -> hand); straight by default
  - a spine mid point, so a back can round (cat) or arch (cow); straight by default
  - optional finger and toe segments (wrists and ankles)
  - an optional nose dot, so a head turn reads from the front
Poses are built from angles rather than typed-in coordinates: `side()` for side-on figures that
face left and `front()` for figures that face you. Angles are in screen degrees: 0 points right,
90 down, -90 up, 180 left. Lengths are in pixels of the 640x760 canvas.
Also writes a 200x200 still thumbnail of each into photos/library/thumbs/.
"""
import importlib.util
import math
import os
import sys

from PIL import Image, ImageDraw

_spec = importlib.util.spec_from_file_location('base', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'make-illustrations.py'))
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)

W, H, SCALE, GOLD, PROP = base.W, base.H, base.SCALE, base.GOLD, base.PROP
TRUNK, NECK_HEAD, THIGH, SHIN, ARM = 270, 80, 160, 137, 190
# make-people.py draws every pose with an adult's shorter body (A_TRUNK) and brings the head in
# (A_NECK). Poses written with these lengths (tl=A_TRUNK, nl=A_NECK) are drawn exactly as written,
# which is what a pose needs when its hands must land on a wall, a chair or the floor.
A_TRUNK, A_NECK = 196, 64


def v(angle, length):
    a = math.radians(angle)
    return (math.cos(a) * length / W, math.sin(a) * length / H)


def add(p, d):
    return (p[0] + d[0], p[1] + d[1])


def mid(a, b, t=0.5):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


def finish(p, hands, elbows, tips, toes):
    for s in 'lr':
        p[s + '_hand'] = hands[s] if hands and s in hands else p[s + '_hand']
        p[s + '_elbow'] = elbows[s] if elbows and s in elbows else mid(p[s + '_shoulder'], p[s + '_hand'])
        p[s + '_tip'] = tips[s] if tips and s in tips else p[s + '_hand']
        p[s + '_toe'] = toes[s] if toes and s in toes else p[s + '_foot']
    return p


def side(pelvis, trunk=-90, arms=(170, 175), thighs=(90, 92), shins=(90, 92), alen=(ARM, ARM), tilt=0, curve=0,
         hands=None, elbows=None, knees=None, feet=None, tips=None, toes=None, nose=None, tl=TRUNK, nl=NECK_HEAD):
    """Side-on, facing left. 'l' is the near limb, 'r' the far one (drawn just behind).
    tilt turns the head: + tips it back to look up, - drops the chin."""
    neck = add(pelvis, v(trunk, tl))
    p = dict(pelvis=pelvis, neck=neck, head=add(neck, v(trunk + tilt, nl)),
             mid=add(mid(neck, pelvis), v(trunk + 90, curve)),  # + curve rounds the back up, - arches it
             l_shoulder=neck, r_shoulder=add(neck, (0.01, 0)))
    for i, s in enumerate('lr'):
        p[s + '_hand'] = add(p[s + '_shoulder'], v(arms[i], alen[i]))
        p[s + '_knee'] = knees[s] if knees and s in knees else add(pelvis, v(thighs[i], THIGH))
        p[s + '_foot'] = feet[s] if feet and s in feet else add(p[s + '_knee'], v(shins[i], SHIN))
    if nose is not None:
        p['nose'] = add(p['head'], v(nose, 34))
    return finish(p, hands, elbows, tips, toes)


def front(pelvis, trunk=-90, arms=(98, 82), thighs=(106, 74), shins=(96, 84), alen=(ARM, ARM), sw=64, tilt=0,
          twist=0.0, shrug=0.0, turn=None, hands=None, elbows=None, knees=None, feet=None, tips=None, toes=None,
          tl=TRUNK, nl=NECK_HEAD):
    """Facing you. 'l' is on the left of the picture. twist (-1..1) turns the shoulders; turn (-1..1) the head."""
    neck = add(pelvis, v(trunk, tl))
    width = sw * (1 - 0.45 * abs(twist))
    p = dict(pelvis=pelvis, neck=neck, head=add(add(neck, v(trunk + tilt, nl)), (twist * 0.015, 0)),
             mid=mid(neck, pelvis),
             l_shoulder=add(add(neck, v(trunk - 90, width)), (twist * 0.02, 0.01 + shrug)),
             r_shoulder=add(add(neck, v(trunk + 90, width)), (twist * 0.02, 0.01 + shrug)))
    for i, s in enumerate('lr'):
        p[s + '_hand'] = add(p[s + '_shoulder'], v(arms[i], alen[i]))
        p[s + '_knee'] = knees[s] if knees and s in knees else add(pelvis, v(thighs[i], THIGH))
        p[s + '_foot'] = feet[s] if feet and s in feet else add(p[s + '_knee'], v(shins[i], SHIN))
    if turn is not None:
        p['nose'] = add(p['head'], (turn * 0.042, 0.018))
    return finish(p, hands, elbows, tips, toes)


def with_(p, **kw):
    q = dict(p)
    q.update(kw)
    return q


# ---- drawing ---------------------------------------------------------------------------------

def draw(pose, ground=True, props=(), hand_art=None):
    s_w, s_h = W * SCALE, H * SCALE
    img, d = base.bg(s_w, s_h)

    def pt(k):
        x, y = pose[k]
        return (x * s_w, y * s_h)

    lw = max(2, int(s_h * 0.026))
    jr = lw * 0.62
    if ground:
        gy = 0.97 * s_h
        d.line([(0.08 * s_w, gy), (0.92 * s_w, gy)], fill=(60, 67, 82), width=max(1, int(s_h * 0.004)))
    for x1, y1, x2, y2 in props:
        d.rectangle([x1 * s_w, y1 * s_h, x2 * s_w, y2 * s_h], outline=PROP, width=max(1, int(s_h * 0.006)))
    if hand_art:
        hand_art(d, pt, lw, jr)
        return img.resize((W, H), Image.LANCZOS)

    cap = lambda a, b, w=lw, r=jr: base.capsule(d, pt(a), pt(b), w, r)
    # far side first, so the near limbs sit on top
    for s in 'rl':
        cap(s + '_knee', s + '_foot'); cap('pelvis', s + '_knee')
        cap(s + '_foot', s + '_toe', int(lw * 0.7), jr * 0.7)
    cap('neck', 'mid'); cap('mid', 'pelvis')
    for s in 'rl':
        cap(s + '_shoulder', s + '_elbow'); cap(s + '_elbow', s + '_hand')
        cap(s + '_hand', s + '_tip', int(lw * 0.7), jr * 0.7)
    hx, hy = pt('head')
    r = 0.072 * s_h
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=GOLD)
    inner = tuple(round(a + (b - a) * min(1, max(0, hy / s_h))) for a, b in zip(base.BG_TOP, base.BG_BOTTOM))
    d.ellipse([hx - r * 0.62, hy - r * 0.62, hx + r * 0.62, hy + r * 0.62], fill=inner)
    if 'nose' in pose:
        nx, ny = pt('nose')
        nr = r * 0.26
        d.ellipse([nx - nr, ny - nr, nx + nr, ny + nr], fill=GOLD)
    return img.resize((W, H), Image.LANCZOS)


def animate(keys, move=1.0, hold=0.6, loop=False, path=None, seconds=3.0, **opts):
    frames, durations = [], []
    if path:
        n = round(seconds * base.FPS)
        return [draw(path(i / n), **opts) for i in range(n)], [round(1000 / base.FPS)] * n
    seq = keys + [keys[0]] if loop else keys + keys[-2::-1]
    for a, b in zip(seq, seq[1:]):
        frames.append(draw(a, **opts)); durations.append(round(hold * 1000))
        n = max(2, round(move * base.FPS))
        for i in range(1, n):
            frames.append(draw(base.blend(a, b, base.ease(i / n)), **opts)); durations.append(round(1000 / base.FPS))
    return frames, durations


# ---- props -------------------------------------------------------------------------------------

def chair_side(px, seat=0.80):
    """A chair under a figure that faces left: seat, backrest on the right, two legs."""
    return [(px - 0.14, seat, px + 0.10, seat + 0.025), (px + 0.08, seat - 0.30, px + 0.10, seat),
            (px - 0.13, seat + 0.025, px - 0.115, 0.97), (px + 0.075, seat + 0.025, px + 0.09, 0.97)]


CHAIR_FRONT = [(0.34, 0.80, 0.66, 0.83), (0.37, 0.50, 0.63, 0.80), (0.35, 0.83, 0.37, 0.97), (0.63, 0.83, 0.65, 0.97)]


def wall(x):
    return [(x - 0.015, 0.02, x + 0.015, 0.97)]


def table(x1, x2, top):
    return [(x1, top, x2, top + 0.03), (x1 + 0.02, top + 0.03, x1 + 0.04, 0.97), (x2 - 0.04, top + 0.03, x2 - 0.02, 0.97)]


# ---- base poses ------------------------------------------------------------------------------

STAND_F = lambda **k: front((0.5, 0.57), **k)
STAND_S = lambda **k: side((0.5, 0.57), **k)
SEAT_F_LEGS = dict(knees={'l': (0.44, 0.84), 'r': (0.56, 0.84)}, feet={'l': (0.43, 0.96), 'r': (0.57, 0.96)})


def seat_f(**k):
    k = {**SEAT_F_LEGS, 'arms': (96, 84), 'alen': (170, 170), **k}
    return front((0.5, 0.79), **k)


def seat_s(px=0.62, **k):
    """Seated side-on: thighs forward, shins down, feet on the floor, hands resting on the thighs."""
    if 'arms' not in k and 'hands' not in k:
        k['hands'] = {'l': (px - 0.10, 0.745), 'r': (px - 0.09, 0.745)}
    k = {'thighs': (180, 182), 'shins': (90, 92), 'arms': (115, 118), 'alen': (160, 160), **k}
    return side((px, 0.78), **k)


# on all fours, side-on: hands under shoulders, knees under hips
QUAD = dict(neck=(0.30, 0.70), pelvis=(0.66, 0.72))


def all_fours(curve=0, tilt=20, pelvis=(0.66, 0.72), neck=(0.30, 0.70), hands=None, **k):
    trunk = math.degrees(math.atan2((neck[1] - pelvis[1]) * H, (neck[0] - pelvis[0]) * W))
    p = side(pelvis, trunk=trunk, tilt=tilt - trunk - 180 if False else 0, curve=curve,
             knees={'l': (pelvis[0] - 0.01, 0.955), 'r': (pelvis[0], 0.955)},
             feet={'l': (pelvis[0] + 0.20, 0.955), 'r': (pelvis[0] + 0.21, 0.955)},
             hands=hands or {'l': (neck[0], 0.955), 'r': (neck[0] + 0.01, 0.955)}, **k)
    p['neck'] = neck
    p['l_shoulder'], p['r_shoulder'] = neck, add(neck, (0.01, 0))
    p['mid'] = add(mid(neck, pelvis), v(trunk + 90, curve))
    p['head'] = add(neck, v(180 - tilt, NECK_HEAD))   # tilt: + looks down, - looks up
    return finish(p, None, None, None, None) if not hands else finish(p, hands, None, None, None)


def lying(head=(0.12, 0.895), neck=(0.24, 0.90), pelvis=(0.56, 0.93), **k):
    """On the back, side-on, head on the left."""
    p = dict(head=head, neck=neck, pelvis=pelvis, mid=mid(neck, pelvis), l_shoulder=neck, r_shoulder=add(neck, (0.01, 0)))
    p['l_hand'], p['r_hand'] = k.pop('hands', ((0.52, 0.955), (0.53, 0.955)))
    p['l_knee'], p['r_knee'] = k.pop('knees', ((0.72, 0.78), (0.74, 0.78)))
    p['l_foot'], p['r_foot'] = k.pop('feet', ((0.80, 0.955), (0.82, 0.955)))
    for key, val in k.items():
        p[key] = val
    return finish(p, None, k.get('elbows'), None, None)


# ---- the library ----------------------------------------------------------------------------

LIB = {}


def add_ex(name, keys=None, **spec):
    LIB[name] = dict(keys=keys, **spec)


# NECK (seated, facing you)
N0 = seat_f(turn=0)
add_ex('neck-rotation', [N0, seat_f(turn=1, twist=0.0), N0, seat_f(turn=-1)], loop=True, move=1.0, hold=0.8, props=CHAIR_FRONT)
add_ex('neck-side-tilt', [seat_f(turn=0, arms=(96, 80), alen=(170, 175)), seat_f(turn=0, tilt=-42, arms=(96, 80), alen=(170, 182))],
       move=1.4, hold=1.0, props=CHAIR_FRONT)
def _chin(dx):
    p = seat_s()
    p['head'] = add(p['neck'], (dx, -0.085))
    p['crown'] = add(p['head'], (0.0, -0.06))
    return p


add_ex('chin-tuck', [_chin(-0.05), _chin(0.012)], move=0.9, hold=0.7, props=chair_side(0.62))
add_ex('upper-trap-stretch', [seat_f(turn=0, arms=(96, 84), alen=(170, 182)),
                              seat_f(turn=-0.3, trunk=-96, tilt=-30, arms=(96, 86), alen=(170, 200))],
       move=1.4, hold=1.0, props=CHAIR_FRONT)
_lv_a = seat_f(turn=0)
_lv_a = finish(_lv_a, {'l': add(_lv_a['head'], (-0.01, -0.075))}, {'l': (0.29, 0.34)}, None, None)
_lv_b = seat_f(turn=-0.8, trunk=-94, tilt=-28)
_lv_b['head'] = add(_lv_b['head'], (0, 0.03)); _lv_b['nose'] = add(_lv_b['nose'], (0, 0.03))
_lv_b = finish(_lv_b, {'l': add(_lv_b['head'], (0.0, -0.07))}, {'l': (0.27, 0.37)}, None, None)
add_ex('levator-scapulae-stretch', [_lv_a, _lv_b], move=1.4, hold=1.0, props=CHAIR_FRONT)

# SHOULDERS
add_ex('shoulder-rolls', [STAND_F(shrug=-0.045), STAND_F(shrug=0.0, sw=72), STAND_F(shrug=0.02, sw=60)], loop=True, move=0.6, hold=0.15)
def _cb(hand_x, hand_y):
    p = STAND_F(hands={'l': (hand_x, hand_y), 'r': (0.53, 0.27)}, elbows={'r': (0.64, 0.36)})
    return p


add_ex('cross-body-shoulder-stretch', [_cb(0.64, 0.31), _cb(0.70, 0.27)], move=1.2, hold=1.0)
add_ex('overhead-triceps-stretch', [
    STAND_F(hands={'r': (0.64, -0.03)}, elbows={'r': (0.62, 0.10)}),
    STAND_F(hands={'r': (0.53, 0.13), 'l': (0.62, 0.01)}, elbows={'r': (0.64, 0.00), 'l': (0.46, 0.06)}),
], move=1.2, hold=1.0)
add_ex('wall-angels', [
    STAND_F(arms=(100, 80)),
    STAND_F(hands={'l': (0.18, 0.12), 'r': (0.82, 0.12)}, elbows={'l': (0.22, 0.25), 'r': (0.78, 0.25)}),
    STAND_F(hands={'l': (0.30, -0.03), 'r': (0.70, -0.03)}, elbows={'l': (0.31, 0.10), 'r': (0.69, 0.10)}),
], move=1.0, hold=0.4, props=[(0.14, 0.02, 0.86, 0.97)])
_tl_h = {'l': (0.30, 0.565), 'r': (0.31, 0.565)}
add_ex('table-lat-stretch', [
    side((0.62, 0.565), trunk=-125, tilt=10, hands=_tl_h, tl=A_TRUNK, nl=A_NECK),
    side((0.90, 0.565), trunk=-178, tilt=8, hands=_tl_h, tl=A_TRUNK, nl=A_NECK),
], move=1.5, hold=1.0, props=table(0.02, 0.34, 0.585))

# UPPER BACK
_crossed = lambda p: finish(p, {'l': add(p['r_shoulder'], (-0.02, 0.10)), 'r': add(p['l_shoulder'], (0.02, 0.11))},
                            {'l': add(p['l_shoulder'], (0.03, 0.12)), 'r': add(p['r_shoulder'], (-0.03, 0.13))}, None, None)
add_ex('seated-twist', [_crossed(seat_f(turn=0)), _crossed(seat_f(twist=0.9, turn=1)), _crossed(seat_f(turn=0)),
                        _crossed(seat_f(twist=-0.9, turn=-1))], loop=True, move=1.1, hold=0.8, props=CHAIR_FRONT)
add_ex('thread-the-needle', [
    all_fours(hands={'l': (0.33, 0.40), 'r': (0.31, 0.955)}, tilt=-10),
    all_fours(neck=(0.36, 0.86), hands={'l': (0.64, 0.93), 'r': (0.31, 0.955)}, tilt=-15),
], move=1.5, hold=1.0)
# Seen from above and in front of her: she lies on her left side on a mat, head on a pillow, the
# body along the picture with her chest and face towards you, top shoulder above the bottom one.
# Knees are drawn up in front and stacked, both arms rest in front of the chest. The top arm
# sweeps up over the chest to the ceiling and on to the floor behind her (up the picture), and her
# eyes follow it. Adult lengths, so drawn as written.
def _ob(top_hand, top_elbow, look):
    p = dict(head=(0.214, 0.57), neck=(0.314, 0.57), mid=(0.467, 0.575), pelvis=(0.62, 0.58),
             l_shoulder=(0.314, 0.658), r_shoulder=(0.314, 0.482),
             l_hand=(0.33, 0.85), r_hand=top_hand,
             l_knee=(0.797, 0.712), r_knee=(0.80, 0.685), l_foot=(0.949, 0.623), r_foot=(0.955, 0.595),
             nose=(0.214, 0.57 - 0.03 * look))
    return finish(p, None, {'l': (0.32, 0.755), 'r': top_elbow}, None,
                  {'l': (0.975, 0.61), 'r': (0.98, 0.582)})


add_ex('side-lying-rotation', [
    _ob((0.345, 0.835), (0.33, 0.66), 0.0),          # top arm resting on the bottom one, in front
    _ob((0.50, 0.46), (0.41, 0.47), 0.4),            # sweeping up over the chest
    _ob((0.32, 0.25), (0.318, 0.36), 0.9),           # pointing at the ceiling
    _ob((0.20, 0.33), (0.255, 0.40), 1.0),           # down to the floor behind her
], move=0.9, hold=0.7, ground=False, free=True,
   props=[(0.0, 0.36, 1.0, 0.93, 'mat'), (0.07, 0.47, 0.23, 0.70, 'pillow')])
_te_a = seat_s(elbows={'l': (0.50, 0.30), 'r': (0.51, 0.31)}, hands={'l': (0.64, 0.30), 'r': (0.65, 0.30)})
_te_b = seat_s(trunk=-72, tilt=22, curve=-14)
_te_b = finish(_te_b, {'l': add(_te_b['head'], (0.06, 0.0)), 'r': add(_te_b['head'], (0.065, 0.0))},
               {'l': add(_te_b['neck'], (-0.04, -0.16)), 'r': add(_te_b['neck'], (-0.03, -0.16))}, None, None)
add_ex('thoracic-extension-chair', [_te_a, _te_b], move=1.4, hold=1.0, props=chair_side(0.62))
add_ex('supported-cat-cow', [
    side((0.66, 0.57), trunk=-140, tilt=-55, curve=24, hands={'l': (0.30, 0.64), 'r': (0.31, 0.64)}, tl=A_TRUNK, nl=A_NECK),
    side((0.66, 0.57), trunk=-146, tilt=30, curve=-18, hands={'l': (0.30, 0.64), 'r': (0.31, 0.64)}, tl=A_TRUNK, nl=A_NECK),
], move=1.3, hold=0.8, props=table(0.02, 0.34, 0.66))

# CHEST
add_ex('seated-chest-stretch', [seat_s(px=0.56), seat_s(px=0.56, trunk=-92, curve=-12, tilt=8, arms=(20, 24), alen=(188, 188))],
       move=1.2, hold=1.0, props=chair_side(0.62))
# From the front, standing in a doorway: two jambs and a lintel. Upper arms out level with the
# shoulders, elbows bent to a right angle, forearms flat up the jambs. She steps one foot through
# and leans in, so the chest opens and the head lifts a little. Adult lengths, so drawn as written.
_dw_h = {'l': (0.255, 0.20), 'r': (0.745, 0.20)}
_dw_e = {'l': (0.255, 0.325), 'r': (0.745, 0.325)}
add_ex('doorway-chest-stretch', [
    front((0.5, 0.57), hands=_dw_h, elbows=_dw_e, tl=A_TRUNK, nl=A_NECK),
    front((0.5, 0.585), hands=_dw_h, elbows=_dw_e, tl=A_TRUNK, nl=A_NECK, tilt=0, sw=70,
          knees={'l': (0.44, 0.80), 'r': (0.57, 0.78)}, feet={'l': (0.41, 0.975), 'r': (0.59, 0.951)}),
], move=1.3, hold=1.0, props=[(0.265, 0.075, 0.735, 0.97, 'opening'), (0.215, 0.03, 0.265, 0.97, 'wood'),
                               (0.735, 0.03, 0.785, 0.97, 'wood'), (0.215, 0.03, 0.785, 0.075, 'wood')])
# Facing you, the wall on the right seen edge on: palm flat on it just below shoulder height with
# the fingers up and the arm straight, then the body and head turn away from the wall.
_wc_h = {'r': (0.905, 0.33)}
_wc_t = {'r': (0.905, 0.25)}
add_ex('wall-chest-stretch', [
    STAND_F(turn=0, hands=_wc_h, tips=_wc_t, arms=(98, 84), tl=A_TRUNK, nl=A_NECK),
    front((0.535, 0.57), turn=-1, twist=-0.7, hands=_wc_h, tips=_wc_t, arms=(100, 84), tl=A_TRUNK, nl=A_NECK,
          knees={'l': (0.45, 0.772), 'r': (0.59, 0.772)}, feet={'l': (0.409, 0.951), 'r': (0.591, 0.951)}, toes={'l': (0.37, 0.958)}),
], move=1.4, hold=1.0, props=wall(0.94))
add_ex('clasped-hands-chest-opener', [STAND_S(arms=(80, 82)), STAND_S(arms=(60, 62), curve=-12, tilt=6, alen=(190, 190))], move=1.2, hold=1.0)

# LOWER BACK
add_ex('cat-cow', [all_fours(curve=40, tilt=70), all_fours(curve=-30, tilt=-30)], move=1.4, hold=0.6)
add_ex('childs-pose', [
    all_fours(),
    finish(dict(head=(0.33, 0.905), neck=(0.43, 0.88), mid=(0.58, 0.835), pelvis=(0.73, 0.86), l_shoulder=(0.43, 0.88), r_shoulder=(0.44, 0.88),
                l_hand=(0.14, 0.955), r_hand=(0.15, 0.955), l_knee=(0.51, 0.955), r_knee=(0.52, 0.955), l_foot=(0.72, 0.955), r_foot=(0.73, 0.955)),
           None, None, None, None),
], move=1.8, hold=1.2)
_kr = dict(head=(0.5, 0.10), neck=(0.5, 0.21), mid=(0.5, 0.38), pelvis=(0.5, 0.55), l_shoulder=(0.42, 0.22), r_shoulder=(0.58, 0.22),
           l_hand=(0.14, 0.24), r_hand=(0.86, 0.24), l_knee=(0.45, 0.70), r_knee=(0.55, 0.70), l_foot=(0.45, 0.86), r_foot=(0.55, 0.86))
_kr = finish(_kr, None, None, None, None)
_kr_r = finish(with_(_kr, l_knee=(0.68, 0.64), r_knee=(0.74, 0.68), l_foot=(0.60, 0.84), r_foot=(0.66, 0.86)), None, None, None, None)
_kr_l = finish(with_(_kr, l_knee=(0.26, 0.68), r_knee=(0.32, 0.64), l_foot=(0.34, 0.86), r_foot=(0.40, 0.84)), None, None, None, None)
add_ex('knee-rolls', [_kr, _kr_r, _kr, _kr_l], loop=True, move=1.2, hold=0.6, ground=False, props=[(0.30, 0.02, 0.70, 0.96, 'mat')])
add_ex('knee-to-chest', [
    lying(),
    lying(knees=((0.44, 0.75), (0.72, 0.78)), feet=((0.63, 0.79), (0.80, 0.955)), hands=((0.46, 0.77), (0.47, 0.775))),
], move=1.4, hold=1.0)
add_ex('pelvic-tilt', [lying(mid=(0.40, 0.925)), lying(mid=(0.40, 0.885))], move=1.0, hold=0.6)
_sx_legs = dict(l_knee=(0.80, 0.94), r_knee=(0.80, 0.94), l_foot=(1.01, 0.95), r_foot=(1.01, 0.95))
add_ex('sphinx', [
    finish(dict(head=(0.16, 0.90), neck=(0.26, 0.915), mid=(0.41, 0.92), pelvis=(0.56, 0.925), l_shoulder=(0.26, 0.915), r_shoulder=(0.27, 0.915),
                l_hand=(0.04, 0.955), r_hand=(0.05, 0.955), **_sx_legs),
           None, {'l': (0.17, 0.955), 'r': (0.18, 0.955)}, None, None),
    finish(dict(head=(0.19, 0.75), neck=(0.27, 0.815), mid=(0.42, 0.885), pelvis=(0.56, 0.925), l_shoulder=(0.27, 0.815), r_shoulder=(0.28, 0.815),
                l_hand=(0.12, 0.955), r_hand=(0.13, 0.955), **_sx_legs),
           None, {'l': (0.27, 0.955), 'r': (0.28, 0.955)}, None, None),
], move=1.4, hold=1.0)

# HIPS
# Side-on and a little above, lying on her back, head on the left. The far (right) knee is bent up
# with the foot flat. The near (left) ankle rests on that knee and the near knee falls out towards
# you (lower and nearer in the picture), so the near shin runs up from it to the far knee: a 4. Then both hands reach
# behind the far thigh and draw the legs in, the far foot lifting off the floor.
add_ex('figure-four-lying', [
    lying(knees=((0.76, 0.905), (0.719, 0.775)), feet=((0.70, 0.765), (0.73, 0.955))),
    lying(knees=((0.66, 0.84), (0.506, 0.722)), feet=((0.52, 0.73), (0.71, 0.775)), hands=((0.53, 0.80), (0.54, 0.80))),
], move=1.5, hold=1.0)
add_ex('seated-figure-four', [
    seat_s(knees={'l': (0.40, 0.70)}, feet={'l': (0.38, 0.76)}, hands={'l': (0.46, 0.70), 'r': (0.48, 0.72)}),
    seat_s(trunk=-128, tilt=-10, knees={'l': (0.40, 0.70)}, feet={'l': (0.38, 0.76)}, hands={'l': (0.37, 0.745), 'r': (0.38, 0.755)}),
], move=1.5, hold=1.0, props=chair_side(0.62))
# From the front and a little above, sitting on a mat: the right (front) thigh comes forward and
# the shin lies across in front of her; the left (back) thigh goes out to the side and the shin
# points back. Both knees are at a right angle. She sits tall, then hinges forward over the front
# shin with a flat back, hands down in front. Adult lengths, so drawn as written.
_9legs = dict(r_knee=(0.565, 0.79), r_foot=(0.35, 0.80), l_knee=(0.215, 0.665), l_foot=(0.21, 0.595))
_9a = finish(dict(head=(0.5, 0.315), neck=(0.5, 0.40), mid=(0.5, 0.53), pelvis=(0.5, 0.665),
                  l_shoulder=(0.40, 0.41), r_shoulder=(0.60, 0.41), **_9legs),
             {'l': (0.33, 0.665), 'r': (0.585, 0.775)}, None, None, {'l': (0.175, 0.60), 'r': (0.32, 0.81)})
_9b = finish(dict(head=(0.5, 0.45), neck=(0.5, 0.52), mid=(0.5, 0.59), pelvis=(0.5, 0.665),
                  l_shoulder=(0.40, 0.53), r_shoulder=(0.60, 0.53), **_9legs),
             {'l': (0.43, 0.86), 'r': (0.57, 0.86)}, None, None, {'l': (0.175, 0.60), 'r': (0.32, 0.81)})
add_ex('hip-90-90', [_9a, _9b], move=1.5, hold=1.0, ground=False, props=[(0.04, 0.44, 0.96, 0.95, 'floor')])
add_ex('butterfly', [
    front((0.5, 0.88), hands={'l': (0.47, 0.92), 'r': (0.53, 0.92)}, knees={'l': (0.32, 0.80), 'r': (0.68, 0.80)}, feet={'l': (0.48, 0.94), 'r': (0.52, 0.94)}),
    front((0.5, 0.88), hands={'l': (0.47, 0.92), 'r': (0.53, 0.92)}, knees={'l': (0.24, 0.90), 'r': (0.76, 0.90)}, feet={'l': (0.48, 0.94), 'r': (0.52, 0.94)}),
], move=1.0, hold=0.5)


def hip_circle(t):
    a = 2 * math.pi * t
    pel = (0.5 + 0.06 * math.cos(a), 0.575 + 0.012 * math.sin(a))
    p = front(pel, trunk=-90 - 8 * math.cos(a), feet={'l': (0.42, 0.96), 'r': (0.58, 0.96)})
    p['l_knee'] = add(mid(pel, p['l_foot'], 0.55), (-0.03, 0)); p['r_knee'] = add(mid(pel, p['r_foot'], 0.55), (0.03, 0))
    return finish(p, {'l': add(pel, (-0.08, -0.02)), 'r': add(pel, (0.08, -0.02))},
                  {'l': add(p['l_shoulder'], (-0.10, 0.15)), 'r': add(p['r_shoulder'], (0.10, 0.15))}, None, None)


add_ex('hip-circles', path=hip_circle, seconds=3.0)

# HAMSTRINGS
add_ex('lying-hamstring-stretch', [
    lying(knees=((0.52, 0.72), (0.72, 0.78)), feet=((0.72, 0.66), (0.80, 0.955)), hands=((0.535, 0.80), (0.545, 0.80))),
    lying(knees=((0.535, 0.72), (0.72, 0.78)), feet=((0.52, 0.54), (0.80, 0.955)), hands=((0.545, 0.80), (0.555, 0.80))),
], move=1.5, hold=1.0)
add_ex('seated-hamstring-stretch', [
    seat_s(px=0.66, thighs=(157, 182), shins=(157, 92), hands={'l': (0.57, 0.765), 'r': (0.58, 0.765)},
           toes={'l': (0.20, 0.885)}),
    seat_s(px=0.66, trunk=-140, tilt=-10, thighs=(157, 182), shins=(157, 92), hands={'l': (0.40, 0.84), 'r': (0.41, 0.845)},
           toes={'l': (0.20, 0.885)}, tl=A_TRUNK, nl=A_NECK),
], move=1.5, hold=1.0, props=chair_side(0.76))
# Already at arm's length from the chair with the hands on its back: the feet stay put, the hips push
# back and the body hinges from part way down to a flat back, arms straight throughout.
_hh = {'l': (0.252, 0.574), 'r': (0.262, 0.574)}
_hh_feet = {'l': (0.78, 0.955), 'r': (0.79, 0.955)}
add_ex('standing-hamstring-hinge', [
    side((0.72, 0.567), trunk=-137, tilt=0, hands=_hh, tl=A_TRUNK, nl=A_NECK,
         knees={'l': (0.745, 0.76), 'r': (0.755, 0.76)}, feet=_hh_feet),
    side((0.88, 0.574), trunk=-180, tilt=-4, hands=_hh, tl=A_TRUNK, nl=A_NECK,
         knees={'l': (0.835, 0.765), 'r': (0.845, 0.765)}, feet=_hh_feet),
], move=1.8, hold=1.0, props=[(0.03, 0.80, 0.27, 0.825), (0.25, 0.594, 0.27, 0.80), (0.04, 0.825, 0.055, 0.97), (0.245, 0.825, 0.26, 0.97)])
add_ex('standing-forward-bend', [
    side((0.53, 0.565), arms=(92, 90), hands={'r': (0.48, 0.49)}, tl=A_TRUNK, nl=A_NECK),
    side((0.55, 0.575), trunk=-195, tilt=-30, curve=14, arms=(92, 90), hands={'r': (0.48, 0.49)}, tl=A_TRUNK, nl=A_NECK,
         knees={'l': (0.53, 0.77), 'r': (0.54, 0.77)}, feet={'l': (0.55, 0.955), 'r': (0.56, 0.955)}),
], move=1.6, hold=1.0, props=chair_side(0.39, seat=0.79))

# QUADS AND HIP FLEXORS
add_ex('kneeling-hip-flexor-stretch', [
    side((0.54, 0.76), hands={'l': (0.40, 0.745), 'r': (0.41, 0.75)}, knees={'l': (0.33, 0.78), 'r': (0.60, 0.955)}, feet={'l': (0.33, 0.955), 'r': (0.80, 0.955)}),
    side((0.48, 0.79), hands={'l': (0.35, 0.755), 'r': (0.36, 0.76)}, knees={'l': (0.29, 0.79), 'r': (0.60, 0.955)}, feet={'l': (0.33, 0.955), 'r': (0.80, 0.955)}),
], move=1.5, hold=1.0)
add_ex('standing-quad-stretch', [
    side((0.54, 0.57), arms=(180, 95), alen=(200, 190), hands={'l': (0.24, 0.26)}),
    side((0.54, 0.57), knees={'r': (0.56, 0.76)}, feet={'l': (0.52, 0.955), 'r': (0.62, 0.585)}, thighs=(88, 90),
         hands={'l': (0.24, 0.26), 'r': (0.62, 0.575)}),
], move=1.4, hold=1.0, props=wall(0.22))
_slq = dict(head=(0.12, 0.86), neck=(0.24, 0.89), mid=(0.40, 0.905), pelvis=(0.56, 0.915), l_shoulder=(0.24, 0.89), r_shoulder=(0.25, 0.89),
            l_hand=(0.10, 0.955), r_hand=(0.40, 0.90), l_knee=(0.76, 0.935), r_knee=(0.76, 0.925), l_foot=(0.95, 0.95), r_foot=(0.95, 0.94))
_slq = finish(_slq, None, {'l': (0.20, 0.955)}, None, None)
add_ex('side-lying-quad-stretch', [_slq, finish(with_(_slq, r_knee=(0.75, 0.90), r_foot=(0.62, 0.84), r_hand=(0.61, 0.85)), None, {'l': (0.20, 0.955)}, None, None)],
       move=1.4, hold=1.0)
add_ex('standing-lunge-stretch', [
    side((0.54, 0.58), arms=(100, 102), knees={'l': (0.38, 0.76), 'r': (0.66, 0.78)}, feet={'l': (0.34, 0.955), 'r': (0.80, 0.955)}),
    side((0.50, 0.66), arms=(100, 102), knees={'l': (0.32, 0.76), 'r': (0.66, 0.82)}, feet={'l': (0.34, 0.955), 'r': (0.80, 0.955)}),
], move=1.4, hold=1.0)

# CALVES AND ANKLES
add_ex('wall-calf-stretch', [
    side((0.52, 0.58), trunk=-100, arms=(180, 182), hands={'l': (0.18, 0.24), 'r': (0.18, 0.25)}, knees={'l': (0.40, 0.77), 'r': (0.64, 0.78)},
         feet={'l': (0.38, 0.955), 'r': (0.76, 0.955)}),
    side((0.47, 0.60), trunk=-108, arms=(180, 182), hands={'l': (0.18, 0.24), 'r': (0.18, 0.25)}, knees={'l': (0.33, 0.77), 'r': (0.62, 0.79)},
         feet={'l': (0.38, 0.955), 'r': (0.76, 0.955)}),
], move=1.4, hold=1.0, props=wall(0.16))
add_ex('soleus-stretch', [
    side((0.52, 0.58), trunk=-100, hands={'l': (0.18, 0.26), 'r': (0.18, 0.27)}, knees={'l': (0.40, 0.77), 'r': (0.64, 0.78)},
         feet={'l': (0.38, 0.955), 'r': (0.76, 0.955)}),
    side((0.55, 0.66), trunk=-98, hands={'l': (0.18, 0.30), 'r': (0.18, 0.31)}, knees={'l': (0.38, 0.80), 'r': (0.62, 0.86)},
         feet={'l': (0.38, 0.955), 'r': (0.76, 0.955)}),
], move=1.4, hold=1.0, props=wall(0.16))
_ap = lambda toe: seat_s(thighs=(184, 182), shins=(176, 92), toes={'l': toe})
add_ex('seated-ankle-pumps', [_ap(add((0.205, 0.734), v(200, 46))), _ap(add((0.205, 0.734), v(-100, 46)))], move=0.5, hold=0.3,
       props=chair_side(0.62))


def ankle_circle(t):
    a = 2 * math.pi * t
    return _ap(add((0.205, 0.734), v(-145 + 70 * math.cos(a), 46)))


add_ex('ankle-circles', path=ankle_circle, seconds=2.4, props=chair_side(0.62))

# WRISTS
_wr = lambda tip, other, el=None: STAND_S(arms=(180, 120), alen=(190, 150), tips={'l': tip}, hands={'r': other},
                                         elbows={'r': el} if el else None)
add_ex('wrist-flexor-stretch', [_wr(add((0.203, 0.215), v(180, 50)), (0.34, 0.30), (0.47, 0.34)), _wr(add((0.203, 0.215), v(95, 50)), (0.21, 0.26))],
       move=1.2, hold=1.0)
add_ex('wrist-extensor-stretch', [_wr(add((0.203, 0.215), v(180, 50)), (0.34, 0.30), (0.47, 0.34)), _wr(add((0.203, 0.215), v(80, 50)), (0.20, 0.23))],
       move=1.2, hold=1.0)
# both forearms rest on a table, elbows bent at a right angle; the hands bend down, then up
_wb_h = {'l': (0.355, 0.44), 'r': (0.365, 0.44)}
_wb = lambda ang: STAND_S(hands=_wb_h, elbows={'l': (0.50, 0.44), 'r': (0.51, 0.44)}, tl=A_TRUNK, nl=A_NECK,
                          tips={'l': add(_wb_h['l'], v(ang, 50)), 'r': add(_wb_h['r'], v(ang, 50))})
add_ex('wrist-bends', [_wb(130), _wb(-130)], move=0.8, hold=0.4, props=table(0.02, 0.47, 0.46))


def hand_art(curl):
    """A large open hand, palm facing you, fingers straight (0) or hooked (1). Original drawing."""
    def art(d, pt, lw, jr):
        sw, sh = W * SCALE, H * SCALE
        P = lambda x, y: (x * sw, y * sh)
        base.capsule(d, P(0.50, 0.92), P(0.50, 0.62), int(lw * 2.4), jr * 2.4)           # wrist and forearm
        d.rounded_rectangle([0.34 * sw, 0.40 * sh, 0.66 * sw, 0.66 * sh], radius=0.05 * sw, fill=GOLD)  # palm
        base.capsule(d, P(0.36, 0.56), P(0.24, 0.42), int(lw * 1.5), jr * 1.5)           # thumb
        for i, x in enumerate((0.38, 0.46, 0.54, 0.62)):
            top = 0.40
            length = (0.20, 0.23, 0.22, 0.18)[i]
            j1 = (x, top - length * 0.55)
            if curl:
                j1 = (x, top - length * 0.45)
                j2 = (x, top - length * 0.12)   # tips fold down towards the palm: a hook
                base.capsule(d, P(x, top), P(*j1), int(lw * 1.25), jr * 1.25)
                base.capsule(d, P(*j1), P(*j2), int(lw * 1.25), jr * 1.25)
            else:
                base.capsule(d, P(x, top), P(x, top - length), int(lw * 1.25), jr * 1.25)
    return art


LIB['tendon-glides'] = dict(frames=[(hand_art(0), 900), (hand_art(1), 900)], ground=False)
# arm straight out at shoulder height, palm flat on the wall with the fingers pointing down
add_ex('wall-palm-stretch', [
    STAND_S(arms=(95, 92), tl=A_TRUNK, nl=A_NECK),
    STAND_S(arms=(180, 92), hands={'l': (0.205, 0.325)}, tips={'l': (0.205, 0.40)}, tl=A_TRUNK, nl=A_NECK),
], move=1.2, hold=1.0, props=wall(0.172))

# FULL BODY
_lunge = dict(knees={'l': (0.33, 0.775), 'r': (0.806, 0.879)}, feet={'l': (0.30, 0.955), 'r': (1.0, 0.955)}, tl=A_TRUNK, nl=A_NECK)
_wg_a = side((0.58, 0.79), trunk=-160.6, tilt=-20, hands={'l': (0.29, 0.955), 'r': (0.30, 0.955)}, **_lunge)
_wg_b = side((0.58, 0.80), trunk=-175, tilt=-10, hands={'l': (0.18, 0.92), 'r': (0.27, 0.955)}, elbows={'l': (0.31, 0.89)}, **_lunge)
_wg_c = side((0.58, 0.79), trunk=-160.6, tilt=25, hands={'l': (0.30, 0.455), 'r': (0.30, 0.955)}, **_lunge)
add_ex('worlds-greatest-stretch', [_wg_a, _wg_b, _wg_a, _wg_c], loop=True, move=1.0, hold=0.7)
add_ex('downward-dog', [
    all_fours(),
    finish(dict(head=(0.50, 0.848), neck=(0.576, 0.793), mid=(0.693, 0.71), pelvis=(0.809, 0.626), l_shoulder=(0.576, 0.793), r_shoulder=(0.586, 0.793),
                l_hand=(0.35, 0.955), r_hand=(0.36, 0.955), l_knee=(0.944, 0.804), r_knee=(0.954, 0.804), l_foot=(1.059, 0.955), r_foot=(1.069, 0.955)),
           None, None, None, None),
], move=1.6, hold=1.0)
# forward fold with the hands on the floor ahead, walk out to a plank, hips up, walk the feet in
_iw_a = finish(dict(head=(0.354, 0.859), neck=(0.404, 0.786), mid=(0.50, 0.66), pelvis=(0.58, 0.575), l_shoulder=(0.404, 0.786), r_shoulder=(0.414, 0.786),
                    l_hand=(0.22, 0.955), r_hand=(0.23, 0.955), l_knee=(0.565, 0.765), r_knee=(0.575, 0.765), l_foot=(0.58, 0.955), r_foot=(0.59, 0.955)),
               None, None, None, None)
_iw_b = finish(dict(head=(0.128, 0.673), neck=(0.22, 0.705), mid=(0.36, 0.755), pelvis=(0.503, 0.804), l_shoulder=(0.22, 0.705), r_shoulder=(0.23, 0.705),
                    l_hand=(0.22, 0.955), r_hand=(0.23, 0.955), l_knee=(0.734, 0.885), r_knee=(0.744, 0.885), l_foot=(0.931, 0.955), r_foot=(0.941, 0.955)),
               None, None, None, None)
_iw_c = finish(dict(head=(0.37, 0.848), neck=(0.446, 0.793), mid=(0.563, 0.71), pelvis=(0.679, 0.626), l_shoulder=(0.446, 0.793), r_shoulder=(0.456, 0.793),
                    l_hand=(0.22, 0.955), r_hand=(0.23, 0.955), l_knee=(0.814, 0.804), r_knee=(0.824, 0.804), l_foot=(0.929, 0.955), r_foot=(0.939, 0.955)),
               None, None, None, None)
add_ex('inchworm', [_iw_a, _iw_b, _iw_c], loop=True, move=1.1, hold=0.5)
# fold and hold the ankles, sink into a deep squat with the elbows inside the knees, then stand
_ss_a = finish(dict(head=(0.40, 0.875), neck=(0.43, 0.80), mid=(0.53, 0.68), pelvis=(0.58, 0.58), l_shoulder=(0.43, 0.80), r_shoulder=(0.44, 0.80),
                    l_hand=(0.555, 0.93), r_hand=(0.565, 0.93), l_knee=(0.555, 0.77), r_knee=(0.565, 0.77), l_foot=(0.58, 0.955), r_foot=(0.59, 0.955)),
               None, None, None, None)
_ss_b = side((0.61, 0.84), trunk=-125, tilt=20, hands={'l': (0.30, 0.66), 'r': (0.31, 0.665)}, elbows={'l': (0.40, 0.75), 'r': (0.41, 0.755)},
             knees={'l': (0.37, 0.81), 'r': (0.38, 0.81)}, feet={'l': (0.50, 0.955), 'r': (0.51, 0.955)}, tl=A_TRUNK, nl=A_NECK)
add_ex('squat-to-stand', [
    _ss_a, _ss_b,
    finish(with_(STAND_S(arms=(95, 97), tl=A_TRUNK, nl=A_NECK), l_foot=(0.50, 0.955), r_foot=(0.51, 0.955)), None, None, None, None),
], loop=True, move=1.1, hold=0.6)
_up = {'hands': {'l': (0.40, -0.03), 'r': (0.60, -0.03)}}
add_ex('standing-side-bend', [
    STAND_F(**_up),
    STAND_F(trunk=-72, tilt=-6, hands={'l': (0.66, -0.01), 'r': (0.86, 0.06)}),
    STAND_F(**_up),
    STAND_F(trunk=-108, tilt=6, hands={'l': (0.14, 0.06), 'r': (0.34, -0.01)}),
], loop=True, move=1.1, hold=0.6)
add_ex('overhead-reach', [STAND_F(), STAND_F(hands={'l': (0.38, -0.04), 'r': (0.62, -0.04)})], move=1.0, hold=0.6)


# ---- output ----------------------------------------------------------------------------------

def thumb(img):
    """Square still with the whole canvas fitted in, for lists and area tiles."""
    t = Image.new('RGB', (W, W), base.BG_BOTTOM)
    small = img.resize((round(W * W / H), W), Image.LANCZOS)
    t.paste(small, ((W - small.width) // 2, 0))
    return t.resize((200, 200), Image.LANCZOS)


def write(name, spec, folder='photos/library'):
    spec = dict(spec)
    if 'frames' in spec:
        arts = spec.pop('frames')
        frames = [draw(None, hand_art=a, **spec) for a, _ in arts]
        durations = [ms for _, ms in arts]
    elif spec.get('path'):
        path = spec.pop('path'); spec.pop('keys', None)
        frames, durations = animate(None, path=path, **spec)
    else:
        frames, durations = animate(spec.pop('keys'), **spec)
    os.makedirs(folder + '/thumbs', exist_ok=True)
    out = f'{folder}/{name}.webp'
    frames[0].save(out, save_all=True, append_images=frames[1:], duration=durations, loop=0, quality=80, method=4)
    # the thumbnail shows the pose the move is named for: the second key, not the start
    thumb(frames[min(len(frames) - 1, len(frames) // 4 if 'path' not in spec else 0)]).save(f'{folder}/thumbs/{name}.webp', quality=80)
    print(f'wrote {out} ({len(frames)} frames, {os.path.getsize(out) // 1024} KB)')


if __name__ == '__main__':
    # Version 2 draws the pictures with make-people.py, which reads the poses from this file.
    # Running this file on its own would put the old stick figures back, so it stops here.
    raise SystemExit('Poses only. To draw the pictures, run: python3 make-people.py')
