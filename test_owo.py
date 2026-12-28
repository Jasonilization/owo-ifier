#!/usr/bin/env python3
"""Self-test for owoifier's event algebra, no pynput or permissions needed.

Simulates the two things a live rewrite depends on:
  * an app text buffer that receives every key (ours AND the user's, since the
    listener is passive), where injected backspaces actually delete
  * the OS echoing our injected events back into our own listener

Feeds keystrokes through OwOifier.on_press and asserts what ends up on screen.
"""

import sys
import time

from owoifier import KAOMOJI, OwOifier

if hasattr(sys.stdout, "reconfigure"):     # windows consoles are cp1252
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


class FakeKey:
    def __init__(self, char=None, name=None):
        self.char = char
        self.name = name


class Harness:
    """User keys go to the app model and the engine; engine injections are
    applied to the app model and echoed back into the engine, in order."""

    def __init__(self, **kw):
        kw.setdefault("stutter", 0.0)   # deterministic transforms for assertions
        kw.setdefault("faces", 0.0)
        self.eng = OwOifier(**kw)
        self.eng._app_fn = lambda: "TestApp"   # no xdotool/osascript in tests
        self.eng.kb_ctrl = object()      # never touched: rewrite is patched
        self.app = []
        self._patches = []
        self.eng.rewrite = self._rewrite

    def _rewrite(self, word, new, erase_extra=0):
        n = len(word) + erase_extra
        self.eng._echo_q.extend(["\b"] * n + list(new))
        self.eng._echo_until = time.time() + 1.5
        self._patches.append((n, list(new)))

    def _apply_patches(self):
        for n, chars in self._patches:
            for _ in range(n):
                if self.app:
                    self.app.pop()
            self.app.extend(chars)
            for c in ["\b"] * n + chars:     # OS echo -> our listener
                if c == "\b":
                    self.eng.on_press(FakeKey(name="backspace"))
                else:
                    self.eng.on_press(FakeKey(char=c))
        self._patches = []

    def type_text(self, s):
        for c in s:
            if c == "\n":
                self.eng.on_press(FakeKey(name="enter"))
            else:
                self.eng.on_press(FakeKey(char=c))
            self.app.append(c)               # app always gets the user's key
            self._apply_patches()

    def tap(self, name, char=None, hold=False):
        self.eng.on_press(FakeKey(name=name, char=char))
        if name == "backspace" and self.app:
            self.app.pop()               # the app processes the user's key too
        elif char:
            self.app.append(char)
        self._apply_patches()
        if not hold:
            self.eng.on_release(FakeKey(name=name))

    def release(self, name):
        self.eng.on_release(FakeKey(name=name))

    def text(self):
        return "".join(self.app)


def test_basic():
    h = Harness()
    h.type_text("hello world ")
    assert h.text() == "hewwo wowwd ", repr(h.text())


def test_min_len_and_digits():
    h = Harness()
    h.type_text("hi abc123 def ")
    assert h.text() == "hi abc123 def ", repr(h.text())


def test_url_guard():
    h = Harness()
    h.type_text("helloworld.com ok ")
    # first segment has no left context to inspect; everything after '.' is guarded
    assert h.text() == "hewwowowwd.com ok ", repr(h.text())


def test_enter_left_alone():
    h = Harness()
    h.type_text("hello\nworld ")
    assert h.text() == "hello\nwowwd ", repr(h.text())


def test_backspace_midword():
    h = Harness()
    h.type_text("hel")
    h.tap("backspace")
    h.type_text("lo ")
    assert h.text() == "hewo ", repr(h.text())


def test_shortcuts_untouched():
    h = Harness()
    h.tap("ctrl_l", hold=True)
    h.type_text("hello ")
    h.release("ctrl_l")
    assert h.text() == "hello ", repr(h.text())


def test_ctrl_space_no_rewrite():
    h = Harness()
    h.type_text("hey")
    h.tap("ctrl_l", hold=True)
    h.tap("space", char=" ")
    h.release("ctrl_l")
    h.type_text("ya ")
    assert h.text() == "hey ya ", repr(h.text())


def test_stutter_echo_integrity():
    h = Harness(stutter=1.0)
    h.type_text("code ok ")
    assert h.text() == "c-cwode ok ", repr(h.text())


def test_owo_maps():
    h = Harness()
    h.type_text("small now ")
    assert h.text() == "smaww nyow ", repr(h.text())


def test_keep_case():
    h = Harness(lower=False)
    h.type_text("Hello ")
    assert h.text() == "Hewwo ", repr(h.text())


def test_faces():
    h = Harness(faces=1.0)
    h.type_text("love! ")
    t = h.text()
    assert t.startswith("wuv!") and t.endswith(" "), repr(t)
    assert t[4:-1] in KAOMOJI, repr(t)


def test_word_map_applied_before_l_to_w():
    h = Harness()
    h.type_text("i love it ")
    assert h.text() == "i wuv it ", repr(h.text())


def test_echo_never_pollutes_long_run():
    from owoifier import uwu_text
    h = Harness()
    s = "the quick brown fox jumps over the lazy dog "
    h.type_text(s)
    # streaming (listener + echo) must land exactly where the independent
    # batch pipeline lands — any echo pollution shows up as a mismatch
    assert h.text() == uwu_text(s.rstrip()) + " ", repr(h.text())


def test_levels():
    from owoifier import OwOifier, LEVELS
    eng = OwOifier()                      # default uwu — faces ON, the fix
    assert eng.level == "uwu"
    assert (eng.stutter, eng.faces) == (LEVELS["uwu"]["stutter"],
                                        LEVELS["uwu"]["faces"])
    assert eng.current_level() == "uwu"
    eng.set_level("owo")
    assert (eng.stutter, eng.faces) == (0.0, 0.0)
    eng.set_level("uvu")
    assert (eng.stutter, eng.faces) == (0.5, 1.0)
    assert eng.current_level() == "uvu"
    eng.stutter = 0.3
    assert eng.current_level() is None


def test_face_on_unchanged_word():
    # THE regression: "headpats" has no l/r, so the word never changed and the
    # old gate skipped the rewrite — kaomoji must fire regardless of that
    h = Harness(faces=1.0)
    h.type_text("headpats? ")
    t = h.text()
    assert t.startswith("headpats?"), repr(t)
    assert t[len("headpats?"):-1] in KAOMOJI, repr(t)


def test_canonical_examples():
    # straight from the owoify-js lineage
    h = Harness(stutter=0.0, faces=0.0)
    h.type_text("with you ")
    assert h.text() == "wif u ", repr(h.text())     # th(?!e)->f, you->u
    h2 = Harness(level="uvu", stutter=0.0, faces=0.0)
    h2.type_text("want new ")
    # n[aeiou]*t matches nt with zero vowels (want->wand); owo-level nya fires
    # before the uvu ew->uwu map (new -> nyew -> nyuwu)
    assert h2.text() == "wand nyuwu ", repr(h2.text())


def test_hyphens():
    h = Harness()
    h.type_text("long-term well-known ")
    # both halves rewrite; the hyphen is erased+retyped with the first half
    assert h.text() == "wong-tewm weww-knyown ", repr(h.text())
    # '.' and '/' guard, '-' doesn't: hyphenated words stay fair game
    h2 = Harness()
    h2.type_text("long-term. ok ")
    assert h2.text() == "wong-tewm. ok ", repr(h2.text())


def test_question_faces():
    h = Harness(faces=1.0)
    h.type_text("love? ")
    t = h.text()
    assert t.startswith("wuv?") and t.endswith(" "), repr(t)
    assert t[4:-1] in KAOMOJI, repr(t)


def test_canonical_levels():
    import random as _r
    from owoifier import uwu_text
    out = uwu_text("Hey, I think I really love you. Do you want a headpat?",
                   level="uwu", stutter=0.5, faces=1.0, rng=_r.Random(1))
    assert "weawwy" in out and "wuv" in out, repr(out)
    assert any(f.strip() in out for f in KAOMOJI), repr(out)


class FakeRng:
    """Deterministic: every face is ' XD', every probability roll succeeds."""
    def random(self):
        return 0.0

    def choice(self, seq):
        return " XD"

    def seed(self, s):
        pass


def test_echo_interleaved_with_fast_typing():
    # fast typing: a real key arrives in the middle of our injection burst.
    # clearing the queue on mismatch used to feed the face tail back as
    # "user text" that the next word boundary rewrote away — faces vanished
    h = Harness(faces=1.0)
    h.eng.rng = FakeRng()                    # face is always " XD"
    h.type_text("love")                      # buffer: love
    h.eng.on_press(FakeKey(char="!"))        # terminator -> rewrite queued
    n, chars = h._patches.pop()              # (5, "wuv! XD")
    assert "".join(chars) == "wuv! XD", chars
    for _ in range(n):                       # app gets erased; echo: backspaces
        h.eng.on_press(FakeKey(name="backspace"))
        if h.app:
            h.app.pop()
    h.app.extend(chars)                      # the app receives the injection
    for c in chars[:4]:                      # echo: "wuv!"
        h.eng.on_press(FakeKey(char=c))
    h.eng.on_press(FakeKey(char="t"))        # user types 't' MID-BURST
    h.app.append("t")
    for c in chars[4:]:                      # echo tail: " XD" must still match
        h.eng.on_press(FakeKey(char=c))
    h.type_text("he ")                       # word "the" forms, gets rewritten
    # the face SURVIVED the mid-burst keystroke, and the user's 't' is part
    # of "the" -> "teh" (old code ate the whole face here)
    assert h.text() == "wuv! XDteh ", repr(h.text())


def test_face_variety_cooldown():
    # constant faces read as noise; the cooldown makes placement varied:
    # fire, skip, skip, fire — exactly two faces in four sentences
    h = Harness(level="uwu", faces=1.0)
    h.eng.rng = FakeRng()
    h.type_text("and. was. his. and. ")
    assert h.text().count(" XD") == 2, repr(h.text())


def test_stutter_bursts_stay_deterministic_at_max():
    h = Harness(stutter=1.0)
    h.eng.rng = FakeRng()
    h.type_text("code ok ")
    assert h.text() == "c-cwode ok ", repr(h.text())


def test_echo_none_chars_py313():
    # py3.13 + pyobjc 13: injected unicode chars AND spaces echo back as
    # name=None char=None / name="space" — teh matcher must consume them
    # positionawwy, ow teh queue sticks and evewy watew wewwite desyncs
    h = Harness()
    h.type_text("love")                       # nyewer appwied yet: no patches
    h.eng.on_press(FakeKey(char="!"))         # tewminyatow → wewwite queued
    n, chars = h._patches.pop()
    for _ in range(n):
        h.eng.on_press(FakeKey(name="backspace"))
        if h.app:
            h.app.pop()
    h.app.extend(chars)
    for c in chars:
        if c == " ":
            h.eng.on_press(FakeKey(name="space"))   # injected space echo
        else:
            h.eng.on_press(FakeKey(name=None, char=None))  # unicode echo
    assert len(h.eng._echo_q) == 0, "echo queue must dwain: %r" % h.eng._echo_q
    h.type_text("fish ")                     # no space befowe 'fish' — as typed
    assert h.text() == "wuv!fwish ", repr(h.text())
    assert len(h.eng._echo_q) == 0


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS %s" % t.__name__)
    print("\nall %d tests passed (´• ω •`)" % len(tests))


if __name__ == "__main__":
    main()
