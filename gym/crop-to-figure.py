"""Crop animated figure WebPs to the area the figure moves in, so a move done on the floor fills
the picture instead of sitting in a strip at the bottom. Run from gym/ after making pictures:
    python3 crop-to-figure.py photos/library/*.webp
It keeps the floor line, pads the box a little, never makes a picture wider than 1.7:1, and
rewrites the 200x200 thumbnail next to it (thumbs/<name>.webp) from the cropped first quarter frame.
Running it twice does nothing more: an already cropped picture has no empty margin left to cut."""
import os
import sys

from PIL import Image, ImageSequence


def frames_of(path):
    im = Image.open(path)
    out, durs = [], []
    for f in ImageSequence.Iterator(im):
        out.append(f.convert('RGB'))
        durs.append(f.info.get('duration', 66))
    return out, durs


def figure_box(frames):
    x1 = y1 = 10 ** 9
    x2 = y2 = 0
    for f in frames:
        mask = f.convert('L').point(lambda v: 255 if v > 95 else 0)
        b = mask.getbbox()
        if b:
            x1, y1, x2, y2 = min(x1, b[0]), min(y1, b[1]), max(x2, b[2]), max(y2, b[3])
    return x1, y1, x2, y2


def crop(path):
    frames, durs = frames_of(path)
    W, H = frames[0].size
    x1, y1, x2, y2 = figure_box(frames)
    pad = int(0.07 * max(x2 - x1, y2 - y1))
    x1, y1, x2 = max(0, x1 - pad), max(0, y1 - pad), min(W, x2 + pad)
    y2 = min(H, max(y2 + pad, int(H * 0.985)))           # keep the floor line
    w, h = x2 - x1, y2 - y1
    if w / h > 1.7:                                       # too letterboxed: grow upwards
        y1 = max(0, y2 - int(w / 1.7))
    box = (x1, y1, x2, y2)
    if box == (0, 0, W, H) or (x2 - x1) * (y2 - y1) > 0.9 * W * H:
        out = frames
    else:
        out = [f.crop(box) for f in frames]
        out[0].save(path, save_all=True, append_images=out[1:], duration=durs, loop=0, quality=80, method=4)
    t = out[min(len(out) - 1, len(out) // 4)]
    s = max(t.size)
    sq = Image.new('RGB', (s, s), t.getpixel((0, t.size[1] - 1)))
    sq.paste(t, ((s - t.size[0]) // 2, (s - t.size[1]) // 2))
    os.makedirs(os.path.join(os.path.dirname(path), 'thumbs'), exist_ok=True)
    sq.resize((200, 200), Image.LANCZOS).save(os.path.join(os.path.dirname(path), 'thumbs', os.path.basename(path)), quality=80)
    print(path, frames[0].size, '->', out[0].size)


if __name__ == '__main__':
    for p in sys.argv[1:]:
        crop(p)
