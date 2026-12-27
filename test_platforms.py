#!/usr/bin/env python3
"""Cross-platform tests: exercise the win32 / linux code paths with mocked
OS APIs, since CI (and this laptop) can't run those systems for real."""

import sys
import types

from owoifier import OwOifier

if hasattr(sys.stdout, "reconfigure"):     # windows consoles are cp1252
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def with_platform(name):
    """Patch sys.platform for the duration of the test."""
    class P:
        def __enter__(self):
            self.old = sys.platform
            sys.platform = name
            return self

        def __exit__(self, *a):
            sys.platform = self.old
    return P()


def test_win32_app_detection():
    if sys.platform == "win32":
        _win32_real()                   # CI windows runners: exercise the REAL API
        return
    _win32_mocked()


def _win32_real():
    eng = OwOifier()
    title = eng.frontmost()
    assert isinstance(title, str) and title, "GetForegroundWindow returned nothing"
    print("    real win32 foreground window: %r" % title)


def _win32_mocked():
    holder = {"title": "Document1 - Notepad"}
    user32 = types.SimpleNamespace(
        GetForegroundWindow=lambda: 12345,
        GetWindowTextLengthW=lambda h: len(holder["title"]),
    )
    # GetWindowTextW writes into the buffer; emulate that + the buffer factory
    class FakeBuf:
        value = ""
    def get_text(h, buf, n):
        buf.value = holder["title"]
        return n
    user32.GetWindowTextW = get_text
    fake_ctypes = types.SimpleNamespace(
        windll=types.SimpleNamespace(user32=user32),
        create_unicode_buffer=lambda n: FakeBuf(),
    )
    saved = dict(sys.modules)
    sys.modules["ctypes"] = fake_ctypes
    try:
        with with_platform("win32"):
            eng = OwOifier()
            eng.app_ts = 0.0
            assert eng.frontmost() == holder["title"], repr(eng.frontmost())
            assert eng.in_skipped_app() is False       # notepad is fair game
            holder["title"] = "Windows PowerShell"     # user switches to a terminal
            eng.app_ts = 0.0
            assert eng.in_skipped_app() is True        # terminals still skipped
    finally:
        sys.modules.clear()
        sys.modules.update(saved)


def test_linux_app_detection_and_safe_skip():
    import subprocess

    class R:
        def __init__(self, out):
            self.stdout = out

    calls = []
    def fake_run(cmd, **kw):
        calls.append(cmd)
        return R("kitty" if len(calls) == 1 else "")

    real_run = subprocess.run
    subprocess.run = fake_run
    try:
        with with_platform("linux"):
            eng = OwOifier()
            eng.app_ts = 0.0
            assert eng.frontmost() == "kitty"
            assert eng.in_skipped_app() is True        # kitty is a terminal
            # xdotool gone / wayland: empty title -> must skip for safety
            eng.app, eng.app_ts = "", 0.0
            assert eng.in_skipped_app() is True, "unknown app must be skipped"
    finally:
        subprocess.run = real_run


def test_harden_pynput_is_noop_off_macos():
    with with_platform("linux"):
        eng = OwOifier()
        assert eng._harden_pynput() is None            # must not import darwin


def test_default_skip_list_covers_terminals_everywhere():
    from owoifier import DEFAULT_SKIP
    needed = {"terminal", "iterm", "kitty", "alacritty", "wezterm",
              "powershell", "cmd", "command prompt", "windowsterminal"}
    assert needed <= DEFAULT_SKIP


def test_launcher_files_reference_the_right_entrypoint():
    for fname, entry in (("run.command", "owo_tray.py"), ("run.bat", "owo_tray.py"),
                         ("run.sh", "owo_tray.py")):
        body = open(fname).read()
        assert entry in body, fname
        assert "requirements.txt" in body, fname
        assert "pynput" not in body.replace("requirements.txt", ""), (
            fname + " should install from requirements.txt")


def main():
    tests = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    for t in tests:
        t()
        print("PASS %s" % t.__name__)
    print("\nall %d platform tests passed" % len(tests))


if __name__ == "__main__":
    main()
