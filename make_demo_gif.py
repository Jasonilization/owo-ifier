#!/usr/bin/env python3
"""Render demo.gif — the engine typing and uwu-ing a sentence, play-once.

Every transformed string in the frames comes from the real OwOifier event
pipeline (the same code that rewrites your typing), never from strings.
"""

import time

from PIL import Image, ImageDraw, ImageFont

from owoifier import OwOifier
from owo_tray import icon_image

BG, PANEL, FG, FADE = (23, 24, 28), (35, 37, 43), (231, 229, 228), (120, 113, 108)
PINK = (244, 168, 199)
W, H = 720, 210

SENTENCE = "do you want headpats? this is the best"


class Driver:
    """The same event algebra as test_owo.Harness, capturing screen states."""

    def __init__(self):
        self.eng = OwOifier(level="uwu", stutter=0.25, faces=1.0)
        self.eng.rng.seed(7)                 # deterministic demo
        self.app = []
        self._patches = []
        self.eng.rewrite = self._rewrite

    def _rewrite(self, word, new, erase_extra=0):
        n = len(word) + erase_extra
        self.eng._echo_q.extend(["\b"] * n + list(new))
        self.eng._echo_until = time.time() + 1.5
        self._patches.append((n, list(new)))

    def _apply(self):
        for n, chars in self._patches:
            for _ in range(n):
                if self.app:
                    self.app.pop()
            self.app.extend(chars)
            for c in ["\b"] * n + chars:
                if c == "\b":
                    self.eng.on_press(type("K", (), {"char": None, "name": "backspace"})())
                else:
                    self.eng.on_press(type("K", (), {"char": c, "name": None})())
        self._patches = []

    def key(self, c):
        name = {"\n": "enter"}.get(c)
        before = self.text()
        self.eng.on_press(type("K", (), {"char": None if name else c, "name": name})())
        self.app.append(c)
        raw = self.text()
        self._apply()
        return before, raw, self.text()

    def text(self):
        return "".join(self.app)


def frames():
    d = Driver()
    yield d.text(), False
    for c in SENTENCE:
        before, raw, after = d.key(c)
        yield before, False                  # the plain word, pre-rewrite
        if raw != after:                     # the rewrite moment: flash + fix
            yield raw, False
            yield after, True
        else:
            yield after, False
    yield d.text(), True                     # hold the final line
    yield d.text(), True


def render():
    try:
        font = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 22)
        small = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 14)
    except OSError:
        font = small = ImageFont.load_default()
    icon = icon_image(True).resize((36, 36))
    out = []
    for text, hold in frames():
        img = Image.new("RGB", (W, H), BG)
        d = ImageDraw.Draw(img)
        d.rounded_rectangle([8, 8, W - 8, H - 8], radius=12, fill=PANEL)
        img.paste(icon, (20, 18), icon)
        d.text((66, 26), "owo-ifier", font=font, fill=FG)
        d.text((190, 30), "uwu wevew", font=small, fill=FADE)
        d.line([(20, 64), (W - 20, 64)], fill=(60, 62, 70), width=1)
        # draw the sentence; kaomoji faces in pink
        x, y = 24, 92
        for ch in text:
            face = ch in "(UwO3~^ω" or ch == "ﻌ"
            d.text((x, y), ch, font=font, fill=PINK if face else FG)
            x += d.textlength(ch, font=font)
        if hold:
            d.text((x + 2, y), "_", font=font, fill=FADE)
        d.text((24, H - 40), "fig. 1 — wive input twansfowmation, uwu wevew",
               font=small, fill=FADE)
        d.text((24, H - 20), "obsewved behaviouw: each wowd is wewwitten upon "
                             "compwetion; kaomoji pwace for c-cwawity", font=small, fill=FADE)
        out.append(img)
    return out


def main():
    imgs = render()
    frames = [im.quantize(colors=64) for im in imgs]
    durations = [70] * len(frames)
    durations[-1] = 2600                     # hold the ending
    frames[0].save("demo.gif", save_all=True, append_images=frames[1:],
                   duration=durations, optimize=True)   # no loop field: plays once
    print("demo.gif: %d frames, %.0f KB" % (
        len(frames), __import__("os").path.getsize("demo.gif") / 1024))


if __name__ == "__main__":
    main()
