#!/usr/bin/env python3
"""
owo-ifier — owo-ify ALL your typing, system-wide. Mac / Windows / Linux (X11).

The transformation is the canonical owoify-js ruleset (mohan-cao) — three
levels: owo / uwu / uvu — with uwuify's kaomoji table, wired to a passive
global keyboard listener so it rewrites words as you type, in any app.

Safety model:
  * passive listener — it can never swallow or block a keystroke; it only
    ever ADDS events (backspaces + rewritten word)
  * no admin rights, no network, no persistence
  * terminals are skipped by default, words with digits are skipped by
    default, shortcuts (Ctrl/Alt/Cmd held) are never touched
  * pause/resume from the UI or Ctrl+Alt+O, quit with Ctrl+C
"""

import argparse
import os
import queue
import random
import re
import sys
import threading
import time
from collections import deque

OWO_DEBUG = bool(os.environ.get("OWO_DEBUG"))


def _dbg(msg):
    if OWO_DEBUG:
        print("[owo] %s" % msg, file=sys.stderr, flush=True)

# ---------------------------------------------------------------- transform
# The canonical owoify-js ruleset (mohan-cao), the original behind 12 ports,
# as three levels: owo (light) -> uwu (classic) -> uvu (maximum).
# Kaomoji table is uwuify's (bigger, has emoji). Runs word-by-word live.

# applied at EVERY level (owoify-js "specificWordMappingArray")
_SPECIFIC = [
    (r"\bfuck\b", "fwuc"), (r"\bmom\b", "mwom"), (r"\btime\b", "tim"),
    (r"\bme\b", "mwe"), (r"\bover\b", "owor"), (r"ove", "uv"),
    (r"\bhaha\b", "hehe xD"), (r"\bthe\b", "teh"), (r"\byou\b", "u"),
    (r"\bread\b", "wead"), (r"\bworse\b", "wose"), (r"\bgreat\b", "gwate"),
    (r"aviat", "awiat"), (r"dedicat", "deditat"), (r"\bremember\b", "rember"),
    (r"when", "wen"), (r"frighten", "frigten"), (r"\bmeme\b", "mem"),
    (r"\bfeel\b", "fell"), (r"\bdead\b", "ded"),
    (r"\bstupid\b", "baka"), (r"\bwhat\b", "nani"),
]

# owo level: the consonant-pattern maps
_OWO = [
    (r"n([aeiou])", r"ny\1"),                  # n + vowel -> ny (knyown)
    (r"ll", "ww"),
    (r"[aeiur]l$", "wl"),
    (r"([oO])ld", r"\1wld"),
    (r"([oO])l", r"\1wl"),
    (r"[lr]o", "wo"),
    (r"([bcdfghjkmnpqstxyz])o", r"\1wo"),      # do -> dwo
    (r"[vw]le", "wal"),
    (r"([fF])i", r"\1wi"),                     # fish -> fwish
    (r"([vV])er", "wer"),
    (r"([pP])oi", r"\1woi"),
    (r"([dfghjpqrstxyz])le$", r"\1wal"),       # handle -> handwal
    (r"([bcdfgkpqswxz])r", r"\1w"),            # brook -> bwook
    (r"ly", "wy"),                             # only -> onwy
    (r"([pP])le", r"\1we"),                    # apple -> appwe
    (r"([nN])r", r"\1w"),
    (r"mem", "mwem"),
    (r"([nN])ywo", r"\1yo"),                   # unmap double-ny
]

# uwu level adds: faces at punctuation, these, and the r/l -> w staple
_UWU = [
    (r"that", "dat"),
    (r"th(?!e)", "f"),                         # with -> wif
    (r"le$", "wal"),
    (r"ve", "we"),
    (r"ry", "wwy"),                            # angry -> angwwy
    (r"r|l", "w"),
]

# uvu level adds: the unreadable stuff
_UVU = [
    (r"ew", "uwu"),                            # new -> nuwu
    (r"hey", "hay"),
    (r"n[aeiou]*t", "nd"),                     # want -> wnd
]

LEVELS = {
    "owo": {"stutter": 0.0, "faces": 0.0},
    "uwu": {"stutter": 0.25, "faces": 1.0},
    "uvu": {"stutter": 0.5, "faces": 1.0},
}

# kaomoji, from uwuify's lib.rs (leading space is part of it).
# text-safe faces are the default pool; the emoji ones render as tofu in a
# lot of apps, so they're opt-in via --emoji-faces
KAOMOJI = [
    " rawr x3", " OwO", " UwU", " o.O", " -.-", " >w<", " (⑅˘꒳˘)", " (ꈍᴗꈍ)",
    " (˘ω˘)", " (U ᵕ U❁)", " σωσ", " òωó", " (///ˬ///✿)", " (U ﹏ U)",
    " ( ͡o ω ͡o )", " ʘwʘ", " :3", " :3", " XD", " nyaa~~", " mya", " >_<",
    " rawr", " ^^", " ^^;;", " (ˆ ﻌ ˆ)♡", " ^•ﻌ•^", " /(^•ω•^)", " (✿oωo)",
]
KAOMOJI_EMOJI = [" \U0001F633", " \U0001F97A", " \U0001F633\U0001F633\U0001F633"]


def _apply(table, w, rng):
    for pat, rep in table:
        w = re.sub(pat, rep, w, flags=re.IGNORECASE)
    return w


def uwu_word(word, level="uwu", stutter=0.0, lower=True, rng=random):
    """Owoify a single word (no whitespace inside) at the given level."""
    w = word.lower() if lower else word
    w = _apply(_SPECIFIC, w, rng)
    w = _apply(_OWO, w, rng)
    if level in ("uwu", "uvu"):
        w = _apply(_UWU, w, rng)
    if level == "uvu":
        w = _apply(_UVU, w, rng)
        w = re.sub("o", lambda m: "owo" if rng.random() < 0.5 else "o", w)
    # occasional stutter (uwuify tradition)
    if w and stutter and rng.random() < stutter:
        w = w[0] + "-" + w
    return w


def uwu_text(text, level="uwu", stutter=0.0, faces=0.0, lower=True, rng=random):
    """Owoify arbitrary text (for --demo / piped use)."""
    out = []
    for word in text.split(" "):
        out.append(uwu_word(word, level, stutter, lower, rng) if word else word)
    res = " ".join(out)
    if faces:
        res = _faces_pass(res, faces, rng)
    return res


def _faces_pass(text, p, rng):
    """kaomoji after . , ! ? ; followed by whitespace."""
    out = []
    for i, ch in enumerate(text):
        out.append(ch)
        if ch in ".,!?" and p and rng.random() < p:
            nxt = text[i + 1] if i + 1 < len(text) else ""
            prv = text[i - 1] if i > 0 else ""
            if nxt in " \t\n" and prv not in ".,!?":
                out.append(rng.choice(KAOMOJI))
    return "".join(out)


# ---------------------------------------------------------------- live mode

DEFAULT_SKIP = {
    "terminal", "iterm", "kitty", "alacritty", "wezterm", "hyper",
    "command prompt", "powershell", "windowsterminal", "conhost", "cmd",
}


class OwOifier:
    """Listens to global keystrokes and rewrites finished words.

    All knobs are plain attributes so a UI can change them live:
      stutter, faces   float 0..1
      lower, ny        bool
      allow_digits     bool     (words containing digits are skipped)
      even_terminals   bool     (disable built-in terminal skip)
      min_len          int
      enabled          bool     (pause/resume)
    """

    WORD_CHARS = set("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'")
    MAX_WORD = 24          # never touch long blobs (URLs, tokens, ...)
    URL_GUARD = "./"       # a word right after . or / is likely inside a URL/path
    # ('-' is a word joiner, not a URL signal — hyphenated words stay fair game)

    def __init__(self, level="uwu", stutter=None, faces=None, lower=True,
                 allow_digits=False, even_terminals=False, min_len=3,
                 extra_skip="", emoji_faces=False):
        self.level = level if level in LEVELS else "uwu"
        base = LEVELS[self.level]
        self.stutter = base["stutter"] if stutter is None else stutter
        self.faces = base["faces"] if faces is None else faces
        self.lower = lower
        self.emoji_faces = emoji_faces
        self.allow_digits = allow_digits
        self.even_terminals = even_terminals
        self.min_len = min_len
        self.enabled = True
        self.skip_apps = set(DEFAULT_SKIP)
        self.skip_apps |= {s.strip().lower() for s in extra_skip.split(",") if s.strip()}
        self.rng = random.Random()
        self._face_cooldown = 0
        self.buf = []          # chars of the word being typed
        self.last_term = ""    # previous terminator char (URL guard)
        self.mods = set()      # currently held ctrl/alt/cmd/win
        self._echo_q = deque() # exact echo we expect from our own injections
        self._echo_until = 0.0
        self._jobs = queue.Queue()
        self._worker = None
        self.app = ""          # cached frontmost app name
        self.app_ts = 0.0
        self.app_at_buf = ""   # app when buffer was started
        self.count = 0         # words uwu'd
        self.kb = self.mouse = None
        self.on_change = None     # UI hook: called when state visibly changes
        self._app_fn = self._make_app_fn()

    # ---- level ------------------------------------------------------------
    def set_level(self, name):
        if name in LEVELS:
            self.level = name
            self.stutter = LEVELS[name]["stutter"]
            self.faces = LEVELS[name]["faces"]
            self._fire_change()

    def current_level(self):
        for name, p in LEVELS.items():
            if (self.stutter, self.faces) == (p["stutter"], p["faces"]):
                return name
        return None                # custom slider values

    def _fire_change(self):
        if self.on_change:
            try:
                self.on_change()
            except Exception:
                pass

    # ---- kaomoji placement (varied, never a run) --------------------------
    def _maybe_face(self, term):
        """Cooldown: fire, then skip the next two opportunities. Constant
        faces read as noise; ~1 in 3 sentences reads as charm."""
        if term not in "?!.,;" or not self.faces:
            return ""
        if self._face_cooldown > 0:
            self._face_cooldown -= 1
            return ""
        if term == "," and self.level != "uvu":
            return ""                    # commas only sparkle at maximum
        if self.rng.random() >= self.faces:
            return ""
        pool = KAOMOJI + KAOMOJI_EMOJI if self.emoji_faces else KAOMOJI
        face = self.rng.choice(pool)
        self._face_cooldown = 2
        return face

    # ---- frontmost app detection ----------------------------------------
    def _make_app_fn(self):
        if sys.platform == "darwin":
            def mac():
                try:
                    from AppKit import NSWorkspace  # type: ignore
                    a = NSWorkspace.sharedWorkspace().frontmostApplication()
                    return (a.localizedName() or "") if a else ""
                except Exception:
                    import subprocess
                    try:
                        return subprocess.run(
                            ["osascript", "-e",
                             'tell app "System Events" to get name of first '
                             'application process whose frontmost is true'],
                            capture_output=True, text=True, timeout=1).stdout.strip()
                    except Exception:
                        return ""
            return mac
        if sys.platform == "win32":
            def win():
                import ctypes
                u = ctypes.windll.user32
                hwnd = u.GetForegroundWindow()
                n = u.GetWindowTextLengthW(hwnd)
                b = ctypes.create_unicode_buffer(n + 1)
                u.GetWindowTextW(hwnd, b, n + 1)
                return b.value
            return win

        def x11():
            import subprocess
            try:
                return subprocess.run(
                    ["xdotool", "getactivewindow", "getwindowname"],
                    capture_output=True, text=True, timeout=1).stdout.strip()
            except Exception:
                return ""
        return x11

    def frontmost(self):
        now = time.time()
        if now - self.app_ts < 0.5:
            return self.app
        self.app = self._app_fn()
        self.app_ts = now
        return self.app

    def in_skipped_app(self):
        if self.even_terminals:
            return False
        name = self.frontmost()
        if sys.platform.startswith("linux") and not name:
            # xdotool missing (or Wayland): we can't see the app, so we can't
            # know it isn't a terminal — play safe and skip the rewrite
            return True
        name = name.lower()
        return any(s and s in name for s in self.skip_apps)

    # ---- injection --------------------------------------------------------
    def rewrite(self, word, new, erase_extra=0):
        """Queue a rewrite. A worker thread does the injection — posting from
        inside the listener callback is unsupported on macOS (drops events)."""
        # remember the exact echo we're about to cause: N backspaces, then
        # one press per character of the replacement text
        seq = ["\b"] * (len(word) + erase_extra) + list(new)
        self._echo_q.extend(seq)
        self._echo_until = time.time() + 1.5
        self._jobs.put((len(word) + erase_extra, new))

    def _worker_loop(self):
        from pynput.keyboard import Key
        kb = self.kb_ctrl
        while True:
            job = self._jobs.get()
            if job is None:
                return
            n, new = job
            try:
                for _ in range(n):
                    kb.press(Key.backspace)
                    kb.release(Key.backspace)
                for ch in new:
                    try:
                        kb.type(ch)
                    except Exception:
                        pass          # glyph the layout can't send — skip it,
                        # never abandon the rest of the rewrite
            except Exception:
                self._echo_q.clear()

    # ---- core event handling ---------------------------------------------
    def flush(self):
        self.buf.clear()

    def on_press(self, key):
        name = getattr(key, "name", None)
        char = getattr(key, "char", None)
        now = time.time()
        _dbg("key: name=%r char=%r mods=%s echo=%d" % (
            name, char, sorted(self.mods), len(self._echo_q)))

        # our listener hears our own injected events. match them against the
        # exact sequence we sent: a match is consumed as echo, a mismatch is
        # processed as a real keystroke — but the queue STAYS ALIVE so the
        # remaining echo is still recognized. clearing on mismatch fed the
        # face tail back as "user text" that the next word boundary then
        # rewrote away (fast typists interleave with our burst constantly)
        if self._echo_q:
            if now > self._echo_until:
                self._echo_q.clear()
            else:
                head = self._echo_q[0]
                if name == "backspace":
                    if head == "\b":
                        self._echo_q.popleft()
                        return
                elif name == "space" and head == " ":
                    self._echo_q.popleft()
                    return
                elif name == "tab" and head == "\t":
                    self._echo_q.popleft()
                    return
                elif char is not None and char == head:
                    self._echo_q.popleft()
                    return
                elif char is None and name is None and head != "\b":
                    # py3.13 + pyobjc 13: injected unicode chars echo back
                    # as name=None char=None — consume positionally
                    self._echo_q.popleft()
                    return
                # fall through: real keystroke, queue keeps matching

        # modifiers: never rewrite while held (shortcuts, passwords, ...)
        if name in ("ctrl_l", "ctrl_r", "ctrl", "alt_l", "alt_r", "alt",
                    "alt_gr", "cmd", "cmd_l", "cmd_r", "windows_l", "windows_r"):
            self.mods.add(name)
            self.flush()
            return

        # toggle hotkey: Ctrl+Alt+O
        if (char and char.lower() == "o" and self._has("ctrl") and self._has("alt")
                and not self._has("cmd", "windows")):
            self.enabled = not self.enabled
            self._fire_change()
            self.flush()
            return

        if not self.enabled:
            return

        # navigation / escape / function keys -> cursor may jump, drop buffer
        if name and (name.startswith(("f", "page_", "up", "down", "left", "right",
                                      "home", "end", "insert", "delete", "escape",
                                      "media", "print", "scroll", "caps"))):
            self.flush()
            return

        if self.mods:
            self.flush()          # part of a shortcut (incl. ctrl+space etc.)
            return

        if name == "enter":
            self.terminator("\n")
            return
        if name == "backspace":
            if self.buf:
                self.buf.pop()
            return
        if name == "tab":
            self.terminator("\t")
            return
        if name == "space":
            self.terminator(" ")
            return

        if char and char in self.WORD_CHARS:
            if not self.buf:
                self.app_at_buf = self.frontmost()
            self.buf.append(char)
            if len(self.buf) > self.MAX_WORD:
                self.flush()
            return

        if char:                   # punctuation etc.
            self.terminator(char)
            return
        self.flush()               # unknown key: play safe

    def on_release(self, key):
        name = getattr(key, "name", None)
        if name in self.mods:
            self.mods.discard(name)

    def _has(self, *parts):
        return any(any(p in m for p in parts) for m in self.mods)

    def terminator(self, term):
        word = "".join(self.buf)
        self.buf.clear()
        prev, self.last_term = self.last_term, term
        _dbg("terminator %r word=%r prev=%r" % (term, word, prev))
        if not self.enabled:
            return
        if not word:
            # standalone punctuation ("too . ") still earns a face — but
            # never in runs ("..."), never mid-shortcut, never in terminals
            if (term in "?!.,;" and prev not in "?!.,;"
                    and not self.mods and not self.in_skipped_app()):
                face = self._maybe_face(term)
                if face:
                    self.rewrite("", face)
            return
        if term == "\n":
            return                # Enter already reached the app: it sent the
                                  # message (chat) or made a newline; rewriting
                                  # across that boundary is unsafe. Left alone.
        if not (self.min_len <= len(word) <= self.MAX_WORD):
            return
        if not self.allow_digits and any(c.isdigit() for c in word):
            return                       # passwords, codes, versions
        if prev and prev in self.URL_GUARD:
            return                       # looks like a URL / path
        if self.in_skipped_app():
            return
        if self.frontmost() != self.app_at_buf:
            return                       # switched app mid-word; buffer stale
        if self.mods:
            return
        # stutter in bursts: per-word jitter 0.5–1.5x the base probability,
        # so quiet stretches and stuttery runs alternate (reads less robotic)
        p = self.stutter if self.stutter >= 1 else min(
            1.0, self.stutter * (0.5 + self.rng.random()))
        new = uwu_word(word, self.level, p, self.lower, self.rng)
        out = new + term
        # faces fire at sentence punctuation REGARDLESS of whether the word
        # itself changed (uwuify-js applies them unconditionally) — gating on
        # `new != word` was why "headpats?" never got its kaomoji
        out += self._maybe_face(term)
        if out == word + term:
            return                 # genuinely nothing to change
        # the terminator already reached the app (passive listener) and sits
        # BEHIND the cursor, so it must be erased and retyped with the word —
        # otherwise it orphans to the front and the next word merges to ours
        try:
            self.rewrite(word, out, erase_extra=1)
            self.count += 1
            # NOTE: no fire_change here — it fired at typing speed and the
            # per-word menu rebuild crashed the status item (swift segfault)
        except Exception:
            self.flush()

    # ---- lifecycle --------------------------------------------------------
    @staticmethod
    def _harden_pynput():
        """pynput's macOS event decoder raises UnicodeDecodeError on some
        events (observed with injected kaomoji/emoji), and an exception in
        the listener callback silently kills all rewriting. Decode safely."""
        if sys.platform != "darwin":
            return
        from pynput.keyboard import KeyCode
        import pynput.keyboard._darwin as _kd
        orig = _kd.Listener._event_to_key

        def safe_event_to_key(self, event):
            try:
                return orig(self, event)
            except Exception:
                return KeyCode(0, None)   # unknown key; our handler flushes

        _kd.Listener._event_to_key = safe_event_to_key

    def start(self):
        from pynput import keyboard, mouse
        from pynput.keyboard import Controller
        self._harden_pynput()
        if sys.platform == "darwin" and sys.version_info >= (3, 13):
            # pyobjc 13 moved HIServices — pynput's wazy wefewence is a stub
            # and teh wistenyew thwead dies at AXIsProcessTwusted. shim it.
            try:
                from ApplicationServices import AXIsProcessTrusted as _ax
                import pynput.keyboard._darwin as _pdk

                class _HISShim:
                    @staticmethod
                    def AXIsProcessTrusted():
                        return _ax()

                _pdk.HIServices = _HISShim()
            except Exception:
                pass
        self.kb_ctrl = Controller()
        self._worker = threading.Thread(target=self._worker_loop, daemon=True)
        self._worker.start()
        self.mouse = mouse.Listener(on_click=lambda *a, **k: self.flush())
        self.mouse.start()
        self.kb = keyboard.Listener(on_press=self.on_press, on_release=self.on_release)
        self.kb.start()
        return True

    def stop(self):
        self._jobs.put(None)
        for l in (self.kb, self.mouse):
            try:
                if l:
                    l.stop()
            except Exception:
                pass

    def status(self):
        return {"enabled": self.enabled, "count": self.count,
                "level": self.level,
                "stutter": self.stutter, "faces": self.faces,
                "lower": self.lower,
                "allow_digits": self.allow_digits,
                "even_terminals": self.even_terminals,
                "app": self.app or "?"}


# ---------------------------------------------------------------- cli

def main():
    if sys.stdout is None:                   # pyinstaller --windowed: no console
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    if hasattr(sys.stdout, "reconfigure"):  # windows consoles are cp1252
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(
        description="owo-ify your typing, system-wide (Mac/Windows/Linux X11).")
    p.add_argument("--demo", metavar="TEXT", help="uwuify TEXT and exit (no permissions needed)")
    p.add_argument("--level", choices=["owo", "uwu", "uvu"], default=None,
                   help="owo=light, uwu=classic (default), uvu=maximum")
    p.add_argument("--stutter", type=float, default=None, help="stutter probability (uwu level: 0.25)")
    p.add_argument("--faces", type=float, default=None, help="kaomoji-after-?!.,; probability (uwu level: 1.0)")
    p.add_argument("--keep-case", action="store_true", help="don't lowercase (canon owo lowercases)")
    p.add_argument("--min-len", type=int, default=3, help="only rewrite words >= this length (default 3)")
    p.add_argument("--allow-digits", action="store_true", help="also rewrite words containing digits")
    p.add_argument("--emoji-faces", action="store_true",
                   help="include emoji kaomoji (😳) — they render as tofu in some apps")
    p.add_argument("--even-in-terminals", action="store_true", help="disable built-in terminal skip (chaos)")
    p.add_argument("--skip-apps", default="", help="extra app names to skip, comma-separated")
    args = p.parse_args()

    kw = {}
    if args.level is not None:
        kw["level"] = args.level
    if args.stutter is not None:
        kw["stutter"] = args.stutter
    if args.faces is not None:
        kw["faces"] = args.faces

    if args.demo is not None:
        print(uwu_text(args.demo, level=kw.get("level", "uwu"),
                       stutter=kw.get("stutter", 0.0), faces=kw.get("faces", 0.0),
                       lower=not args.keep_case))
        return

    try:
        import pynput  # noqa: F401  (avaiwabiwity pwobe)
    except ImportError:
        print("missing dependency:  pip install pynput")
        sys.exit(1)
    eng = OwOifier(lower=not args.keep_case,
                   allow_digits=args.allow_digits, emoji_faces=args.emoji_faces,
                   even_terminals=args.even_in_terminals, min_len=args.min_len,
                   extra_skip=args.skip_apps, **kw)
    eng.start()
    print("owo-ifier running. Ctrl+Alt+O = pause/resume, Ctrl+C = quit.")
    print("Terminals, words with digits and shortcuts are never touched.")
    try:
        while True:
            time.sleep(3600)
    except KeyboardInterrupt:
        pass
    finally:
        eng.stop()
        print("\nbye bye~ (´• ω •`)  %d words uwu'd total" % eng.count)


if __name__ == "__main__":
    main()
