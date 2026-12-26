"""Side-by-side pictures: Spring (reference/) on the left, Ritual (comparisons/ours/) on the right.
Run after tests/e2e.py. Writes comparisons/side-by-side/NN-<moment>.png."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'comparisons', 'side-by-side')
PAIRS = [
    ('01-home', ['reference/video-frames/0001-home-today-card-week-dots.jpg'], ['comparisons/ours/01-home.png']),
    ('02-browse-by-area', ['reference/video-frames/0003-home-browse-by-area.jpg'], ['comparisons/ours/01b-home-browse-by-area.png']),
    ('03-area-page', ['reference/video-frames/0004-area-lower-back-5-10-15-min.jpg'], ['comparisons/ours/03-area-lower-back.png']),
    ('04-exercise-library', ['reference/appstore/03-exercises-library-filters.png'], ['comparisons/ours/04-exercises-tab.png', 'comparisons/ours/04b-exercises-search.png']),
    ('05-exercise-detail', ['reference/website/05-exercise-detail-90-90.png'], ['comparisons/ours/05-exercise-detail.png']),
    ('06-player-hold', ['reference/website/04-player-1of11-upnext-skip.png'], ['comparisons/ours/07-player-hold.png']),
    ('07-player-get-ready', ['reference/video-frames/0010-player-get-ready-next-in-3-start-now.jpg'], ['comparisons/ours/08-player-get-ready.png']),
    ('08-player-sides', ['reference/appstore/02-player-4of10-nextup-timer.png'], ['comparisons/ours/10-player-switch-sides.png', 'comparisons/ours/09-player-remaining-list.png']),
    ('09-finish', ['reference/video-frames/0019-finish-streak-1-day-week-dots-done.jpg'], ['comparisons/ours/11-finish.png']),
    ('10-history-stats', ['reference/appstore/07-stats-streak-freezes.png'], ['comparisons/ours/13-history-after.png', 'comparisons/ours/15-history-restored.png']),
    ('12-pictures', ['reference/video-frames/0014-player-2of6-childs-pose.jpg'], ['comparisons/ours/07-player-hold.png', 'comparisons/ours/16-all-pictures.png']),
    ('11-breathing', ['reference/video-frames/box-breathing-loop-0000-1083-sheet.png'], ['comparisons/ours/12-breathing.png']),
]
H = 900
font = ImageFont.load_default(size=26) if hasattr(ImageFont, 'load_default') else None


def fit(path):
    im = Image.open(os.path.join(ROOT, path)).convert('RGB')
    return im.resize((round(im.width * H / im.height), H), Image.LANCZOS)


os.makedirs(OUT, exist_ok=True)
for name, left, right in PAIRS:
    ls, rs = [fit(p) for p in left], [fit(p) for p in right]
    w = sum(i.width for i in ls + rs) + 20 * (len(ls) + len(rs)) + 40
    canvas = Image.new('RGB', (w, H + 60), (255, 255, 255))
    d = ImageDraw.Draw(canvas)
    x = 10
    d.text((x, 14), 'SPRING 1.0 (reference)', fill=(0, 0, 0), font=font)
    for im in ls:
        canvas.paste(im, (x, 50)); x += im.width + 20
    x += 20
    d.line([(x - 20, 0), (x - 20, H + 60)], fill=(0, 0, 0), width=3)
    d.text((x, 14), 'RITUAL 2 (this build)', fill=(0, 0, 0), font=font)
    for im in rs:
        canvas.paste(im, (x, 50)); x += im.width + 20
    canvas.save(os.path.join(OUT, name + '.png'))
    print('wrote', name)
