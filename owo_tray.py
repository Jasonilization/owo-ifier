#!/usr/bin/env python3
"""owo-ifier native UI: menu bar / tray icon + a native setup window.

macOS uses a native NSStatusItem + NSMenu + an auto-layout setup window
(NSStackView — no hand-placed frames, no overlaps). Windows/Linux use
pystray + tkinter. Closing the setup window never stops the rewriter."""

import io
import os
import sys
import threading

from owoifier import OwOifier

REPO_URL = "https://github.com/Jasonilization/owo-ifier"
ISSUES_URL = REPO_URL + "/issues/new"
LEVEL_NAMES = ["owo", "uwu", "uvu"]
LEVEL_LABELS = ["Owo — light", "Uwu — classic", "Uvu — maximum"]

if sys.platform == "darwin":
    from Foundation import NSObject  # base for teh native appkit classes


def issue_url(title, body):
    from urllib.parse import quote
    return ISSUES_URL + "?title=" + quote(title) + "&body=" + quote(body)


def icon_image(active=True):
    """colowed squawe — pystray (windows/winux)"""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([2, 2, 62, 62], radius=16,
                        fill=(28, 25, 23, 255) if active else (120, 113, 108, 255))
    try:
        f = ImageFont.load_default(size=26)
    except TypeError:
        f = ImageFont.load_default()
    d.text((32, 30), "owo", font=f, fill=(255, 255, 255, 255), anchor="mm")
    return img


def menubar_icon(active=True):
    """tempwate icon fow teh macos menyu baw: dwawn at 2x (60×30 px) fow
    a compact 30×15 pt status item — bwack + awpha, macos tints it pew modye"""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGBA", (60, 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    a = 255 if active else 110
    try:
        f = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 20)
    except OSError:
        f = ImageFont.load_default()
    d.text((30, 15), "owo", font=f, fill=(0, 0, 0, a), anchor="mm")
    return img


def git_icon():
    """teh github cat siwhouette fwom teh mawk png: wuminance → awpha
    (bwack cat → opaque, white bg → twanspawent), wgb → bwack.
    tempwate-weady: macos tints it pew wight/dawk modye."""
    from PIL import Image
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, "showcase", "github-mark.png"),
              os.path.join(here, "github-mark.png")):
        if os.path.exists(p):
            img = Image.open(p).convert("L").resize((32, 32), Image.LANCZOS)
            out = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
            op = out.load()
            sp = img.load()
            for y in range(32):
                for x in range(32):
                    lum = sp[x, y]
                    op[x, y] = (0, 0, 0, 255 - lum)
            return out
    return Image.new("RGBA", (32, 32), (0, 0, 0, 0))


def _pil(active):
    return icon_image(active)


def _nsimage(pil, template=False):
    from AppKit import NSImage
    from Foundation import NSData
    b = io.BytesIO()
    pil.save(b, "PNG")
    img = NSImage.alloc().initWithData_(
        NSData.dataWithBytes_length_(b.getvalue(), len(b.getvalue())))
    if template:
        img.setTemplate_(True)
    return img


# ---- macos native status item --------------------------------------------

if sys.platform == "darwin":

    class MainDispatch(NSObject):
        """runs a fn on the main thread (appkit wants that)."""

        def call_(self, _):
            self.fn()

    class StatusCtl(NSObject):
        def initWithTray_(self, tray):
            import objc
            self = objc.super(StatusCtl, self).init()
            self.tray = tray
            return self

        def toggleEnabled_(self, sender):
            self.tray._toggle_enabled()

        def setLevel_(self, sender):
            self.tray.eng.set_level(LEVEL_NAMES[sender.tag()])

        def openSetup_(self, sender):
            self.tray.open_settings()

        def quitApp_(self, sender):
            from AppKit import NSApplication
            self.tray.eng.stop()
            NSApplication.sharedApplication().terminate_(None)


def init_mac_status(tray):
    """build the nsstatusitem + menu natively. main thread only."""
    from AppKit import (NSApplication, NSApplicationActivationPolicyAccessory,
                        NSStatusBar)

    NSApplication.sharedApplication().setActivationPolicy_(
        NSApplicationActivationPolicyAccessory)

    ctl = StatusCtl.alloc().initWithTray_(tray)
    tray.ctl = ctl

    disp = MainDispatch.alloc().init()
    disp.fn = tray._refresh
    tray.dispatch = disp

    item = NSStatusBar.systemStatusBar().statusItemWithLength_(-1)  # variable
    nsimg = _nsimage(menubar_icon(True), template=True)
    nsimg.setSize_((30, 15))             # compact menu-bar size (2x bitmap)
    item.button().setImage_(nsimg)
    tray.item = item
    rebuild_menu(tray)


def rebuild_menu(tray):
    from AppKit import NSMenu, NSMenuItem
    e, ctl = tray.eng, tray.ctl
    menu = NSMenu.alloc().init()

    count = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
        "%d words uwu'd" % e.count, None, "")
    count.setEnabled_(False)
    menu.addItem_(count)

    en = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
        "Enabled" if e.enabled else "Paused — click to enable",
        "toggleEnabled:", "")
    en.setState_(1 if e.enabled else 0)
    menu.addItem_(en)
    menu.addItem_(NSMenuItem.separatorItem())

    for name, label in (("owo", "Owo — light"), ("uwu", "Uwu — classic"),
                        ("uvu", "Uvu — maximum")):
        it = NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
            label, "setLevel:", "")
        it.setTag_(LEVEL_NAMES.index(name))
        it.setState_(1 if e.current_level() == name else 0)
        menu.addItem_(it)
    menu.addItem_(NSMenuItem.separatorItem())

    menu.addItem_(NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
        "Setup & permissions…", "openSetup:", ""))
    menu.addItem_(NSMenuItem.alloc().initWithTitle_action_keyEquivalent_(
        "Quit", "quitApp:", ""))

    for it in menu.itemArray():
        it.setTarget_(ctl)
    tray.item.setMenu_(menu)


# ---- setup window (macos native, NSStackView) ------------------------------

def _setup_appkit(tray):
    import objc
    from AppKit import (NSApplication, NSButton, NSColor,
                        NSControlStateValueOff, NSControlStateValueOn,
                        NSFont, NSPopUpButton, NSSlider, NSTextField,
                        NSWindow)
    from Foundation import NSMakeRect, NSObject, NSTimer, NSRunLoop

    e = tray.eng

    class Ctl(NSObject):
        def initWithEngine_(self, engine):
            self = objc.super(Ctl, self).init()
            self.eng = engine
            self.restarted = False
            return self

        def tick_(self, timer):
            g = self.ax_ok()
            self.ax.setTitle_(
                "accessibility: ready — type anywhere"
                if g else "accessibility: not granted — click to fix")
            self.ax.setEnabled_(not g)
            if g and not self.restarted:
                self.restarted = True
                self.eng.stop()
                self.eng.start()          # new tap, now trusted
            self.count.setStringValue_("%d words uwu'd" % e.count)

        def ax_ok(self):
            try:
                from ApplicationServices import AXIsProcessTrusted
                return bool(AXIsProcessTrusted())
            except Exception:
                return True

        def axRow_(self, sender):
            import subprocess
            subprocess.Popen(["open", "x-apple.systempreferences:"
                              "com.apple.preference.security?"
                              "Privacy_Accessibility"])

        def slider_(self, sender):
            v = sender.doubleValue() / 100.0
            setattr(e, "stutter" if sender is self.s1 else "faces", v)
            (self.l1 if sender is self.s1 else self.l2).setStringValue_(
                "%d%%" % sender.doubleValue())

        def check_(self, sender):
            attrs = ("lower", "allow_digits", "even_terminals")
            setattr(e, attrs[self.checks.index(sender)],
                    sender.state() == NSControlStateValueOn)

        def levelPopup_(self, sender):
            e.set_level(LEVEL_NAMES[sender.indexOfSelectedItem()])

        def openGitHub_(self, sender):
            import webbrowser
            webbrowser.open(REPO_URL)

        def windowWillClose_(self, n):
            open(os.path.expanduser(
                "~/Library/Application Support/owo-ifier/.setup-done"),
                "w").close()

    ctl = Ctl.alloc().initWithEngine_(e)

    W, M = 320, 16
    H = 304          # top inset 24 + teh wayout bewow + bottom 16

    win = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        NSMakeRect(0, 0, W, H), 3, 2, 0)          # titled | closable
    win.setTitle_("owo-ifier setup")
    win.setDelegate_(ctl)

    y = H - 24          # top of teh nyext ewement (cuwsow wuns downwawd)

    def add_label(text, size=13, grey=False, bold=False, h=18, x=M, w=W - 2 * M):
        nonlocal y
        from AppKit import NSFont
        t = NSTextField.alloc().initWithFrame_(NSMakeRect(x, y - h, w, h))
        t.setStringValue_(text)
        t.setBezeled_(False)
        t.setDrawsBackground_(False)
        t.setEditable_(False)
        t.setFont_(NSFont.boldSystemFontOfSize_(size) if bold
                   else NSFont.systemFontOfSize_(size))
        if grey:
            t.setTextColor_(NSColor.grayColor())
        win.contentView().addSubview_(t)
        y -= h

    def add_button(title, action, w, h=20, x=M, bordered=True, grey=False):
        nonlocal y
        from AppKit import NSButton
        b = NSButton.alloc().initWithFrame_(NSMakeRect(x, y - h, w, h))
        b.setTitle_(title)
        b.setButtonType_(3)
        if bordered:
            b.setBezelStyle_(1)
        else:
            b.setBordered_(False)
            from AppKit import NSColor, NSFont
            b.setFont_(NSFont.systemFontOfSize_(12))
            if grey:
                b.setContentTintColor_(NSColor.grayColor())
        b.setTarget_(ctl)
        b.setAction_(action + ":")
        win.contentView().addSubview_(b)
        y -= h

    def add_slider(val, action, h=24):
        nonlocal y
        from AppKit import NSSlider
        s = NSSlider.alloc().initWithFrame_(NSMakeRect(M, y - h, W - 2 * M, h))
        s.setMinValue_(0)
        s.setMaxValue_(100)
        s.setContinuous_(True)
        s.setDoubleValue_(val * 100)
        s.setTarget_(ctl)
        s.setAction_(action + ":")
        win.contentView().addSubview_(s)
        y -= h

    def add_popup():
        nonlocal y
        from AppKit import NSPopUpButton
        p = NSPopUpButton.alloc().initWithFrame_pullsDown_(
            NSMakeRect(M, y - 26, W - 2 * M, 26), False)
        p.addItemsWithTitles_(LEVEL_LABELS)
        p.selectItemAtIndex_(["owo", "uwu", "uvu"].index(e.level))
        p.setTarget_(ctl)
        p.setAction_("levelPopup:")
        win.contentView().addSubview_(p)
        y -= 26

    def add_switch(title, val, action):
        nonlocal y
        from AppKit import NSButton, NSControlStateValueOn, \
            NSControlStateValueOff
        b = NSButton.alloc().initWithFrame_(NSMakeRect(M, y - 20, W - 2 * M, 20))
        b.setTitle_(title)
        b.setButtonType_(3)                  # switch
        b.setState_(NSControlStateValueOn if val else NSControlStateValueOff)
        b.setTarget_(ctl)
        b.setAction_(action + ":")
        win.contentView().addSubview_(b)
        y -= 20

    def add_github_cat():
        nonlocal y
        from AppKit import NSButton, NSImage
        from Foundation import NSData
        import io
        buf = io.BytesIO()
        git_icon().save(buf, "PNG")
        nsimg = NSImage.alloc().initWithData_(
            NSData.dataWithBytes_length_(buf.getvalue(), len(buf.getvalue())))
        nsimg.setSize_((20, 20))
        nsimg.setTemplate_(True)
        b = NSButton.alloc().initWithFrame_(NSMakeRect(W - 40, y - 22, 22, 22))
        b.setTitle_("")
        b.setImage_(nsimg)
        b.setImagePosition_(2)
        b.setButtonType_(3)
        b.setBordered_(False)
        b.setToolTip_("GitHub — by @Jasonilization")
        b.setTarget_(ctl)
        b.setAction_("openGitHub_:")
        win.contentView().addSubview_(b)

    # ---- headew (cat sits top-wight, awignyd wif teh titwe) ----
    add_label("owo-ifier", size=15, bold=True, h=20)
    add_github_cat()
    add_label("by @Jasonilization", size=11, grey=True, h=14)

    y -= 10

    # ---- accessibiwity: teh status wow itsewf opens teh pane ----
    ctl.ax = NSButton.alloc().initWithFrame_(NSMakeRect(M, y - 20, W - 2 * M, 20))
    ctl.ax.setTitle_("accessibility: not granted — click to fix")
    ctl.ax.setButtonType_(3)
    ctl.ax.setBordered_(False)
    ctl.ax.setTarget_(ctl)
    ctl.ax.setAction_("axRow_:")
    win.contentView().addSubview_(ctl.ax)
    y -= 24

    # ---- intensity ----
    add_label("Intensity", size=11, grey=True, h=14)
    add_popup()

    # ---- swidews ----
    add_label("Stutter", size=11, grey=True, h=14)
    add_slider(e.stutter, "slider")
    add_label("Kaomoji after . ! ? , ;", size=11, grey=True, h=14)
    add_slider(e.faces, "slider")

    # ---- toggwes ----
    add_switch("Lowercase everything", e.lower, "check")
    add_switch("Words with digits too", e.allow_digits, "check")
    add_switch("Even inside terminals", e.even_terminals, "check")

    # ---- count + mady-by ----
    add_label("%d words uwu'd" % e.count, size=11, grey=True, h=14)
    add_label("made by @Jasonilization", size=11, grey=True, h=14, x=M + 130,
              w=W - M - 130 - 16)

    NSApplication.sharedApplication()
    win.makeKeyAndOrderFront_(None)
    tray._win, tray._ctl = win, ctl


def _error_window_appkit(tray, err):
    """shown when startup faiws: teh ewwow + a wepowt button."""
    from AppKit import (NSApplication, NSButton, NSColor, NSTextField,
                        NSWindow)
    from Foundation import NSMakeRect, NSObject

    short = err.strip().split("\n")[-1][:160]
    body = "owo-ifier %s\n\n```\n%s\n```\n" % (
        getattr(sys, "version", ""), err[-1500:])

    class ErrCtl(NSObject):
        def report_(self, sender):
            import webbrowser
            webbrowser.open(issue_url("owo-ifier startup error", body))

    ctl = ErrCtl.alloc().init()
    W, H = 380, 220
    win = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        NSMakeRect(0, 0, W, H), 3, 2, 0)
    win.setTitle_("owo-ifier — could not start")

    def label(x, y, w, h, text, size=13, grey=False):
        from AppKit import NSFont
        t = NSTextField.alloc().initWithFrame_(NSMakeRect(x, y, w, h))
        t.setStringValue_(text)
        t.setBezeled_(False)
        t.setDrawsBackground_(False)
        t.setEditable_(False)
        t.setWraps_(True)
        t.setFont_(NSFont.systemFontOfSize_(size))
        if grey:
            t.setTextColor_(NSColor.grayColor())
        win.contentView().addSubview_(t)
        return t

    label(16, H - 40, W - 32, "owo-ifier could not start.", size=15)
    label(16, H - 78, W - 32, 46, short, grey=True)
    label(16, H - 128, W - 32,
          "Usually this is the Accessibility permission:\n"
          "System Settings → Privacy & Security → Accessibility →\n"
          "add and enable owo-ifier, then reopen the app.", grey=True)

    rep = NSButton.alloc().initWithFrame_(NSMakeRect(16, 40, 170, 28))
    rep.setTitle_("Report on GitHub")
    rep.setButtonType_(3)
    rep.setBezelStyle_(1)
    rep.setTarget_(ctl)
    rep.setAction_("report_:")
    win.contentView().addSubview_(rep)

    label(16, 12, W - 32,
          "The full error will be pre-filled in the report.", grey=True)

    NSApplication.sharedApplication()
    win.makeKeyAndOrderFront_(None)
    if tray is not None:
        tray._win = win


def _settings_tk(tray, error=None):
    try:
        import tkinter as tk
        from tkinter import ttk
    except ImportError:
        print("settings window needs tkinter (Debian/Ubuntu: sudo apt install "
              "python3-tk) — the tray menu still adjusts everything")
        tray._tk_open = False
        return
    e = tray.eng
    import webbrowser

    root = tk.Tk()
    root.title("owo-ifier setup")
    root.resizable(False, False)
    frm = ttk.Frame(root, padding=16)
    frm.grid()

    if error:
        ttk.Label(frm, foreground="#b91c1c", wraplength=300,
                  justify="left", text=error).grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        row = 1
    else:
        row = 0

    def pct_row(r, name, text):
        ttk.Label(frm, text=text).grid(row=r, column=0, sticky="w")
        var = tk.StringVar(value="%d%%" % round(getattr(e, name) * 100))
        ttk.Label(frm, textvariable=var, width=5).grid(row=r, column=1, sticky="e")
        s = ttk.Scale(frm, from_=0, to=100, value=getattr(e, name) * 100,
                      command=lambda v, n=name, va=var:
                      (setattr(e, n, float(v) / 100), va.set("%d%%" % int(float(v)))))
        s.grid(row=r + 1, column=0, columnspan=2, sticky="we", pady=(0, 8))

    pct_row(row, "stutter", "Stutter")
    pct_row(row + 2, "faces", "Kaomoji after . ! ? , ;")

    def chk(r, name, text):
        v = tk.BooleanVar(value=getattr(e, name))
        ttk.Checkbutton(frm, text=text, variable=v,
                        command=lambda: setattr(e, name, v.get())
                        ).grid(row=r, column=0, columnspan=2, sticky="w")

    base = row + 4
    chk(base, "lower", "Lowercase everything")
    chk(base + 1, "allow_digits", "Words with digits too")
    chk(base + 2, "even_terminals", "Even inside terminals")
    foot = ttk.Frame(frm)
    foot.grid(row=base + 3, column=0, columnspan=2, sticky="we", pady=(12, 0))
    ttk.Label(foot, text="made by @Jasonilization",
              foreground="#777").pack(side="left")
    ttk.Button(foot, text="GitHub", width=9,
               command=lambda: webbrowser.open(REPO_URL)).pack(side="right")
    ttk.Label(frm, foreground="#777", wraplength=280, justify="left", text=(
        "Closing this window keeps owo-ifier running.\n"
        "Ctrl+Alt+O pauses anywhere.")).grid(row=base + 4, column=0,
                                             columnspan=2, sticky="w",
                                             pady=(10, 0))
    root.protocol("WM_DELETE_WINDOW", root.destroy)
    try:
        root.mainloop()
    finally:
        tray._tk_open = False


# ---- tray (platform dispatch) ----------------------------------------------

class Tray:
    def __init__(self, eng):
        self.eng = eng
        self._tk_open = False
        eng.on_change = self._on_change
        if sys.platform == "darwin":
            init_mac_status(self)
        else:
            self._init_pystray()

    # shared
    def _toggle_enabled(self):
        self.eng.enabled = not self.eng.enabled
        self.on_change()

    def quit(self):
        self.eng.stop()
        if sys.platform != "darwin" and hasattr(self, "icon"):
            self.icon.stop()

    def open_settings(self, error=None):
        if getattr(self, "_tk_open", False):
            return
        if sys.platform == "darwin":
            try:
                if getattr(self, "_win", None):
                    from AppKit import NSApplication
                    NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
                    self._win.makeKeyAndOrderFront_(None)
                    return
                _setup_appkit(self)       # menu actions run on the main thread
            except Exception:
                import traceback
                err = traceback.format_exc()
                traceback.print_exc()
                try:
                    _error_window_appkit(self, err)
                except Exception:
                    pass
        else:
            import threading
            self._tk_open = True
            threading.Thread(target=_settings_tk, args=(self, error),
                             daemon=True).start()

    # macOS: dispatch ui updates to the main thread
    def _on_change(self):
        if sys.platform == "darwin":
            self.dispatch.performSelectorOnMainThread_withObject_waitUntilDone_(
                "call:", None, False)
        else:
            self._refresh_pystray()

    def _refresh(self):
        if sys.platform == "darwin":
            rebuild_menu(self)
            self.item.button().setImage_(_nsimage(menubar_icon(self.eng.enabled),
                                                  template=True))
        else:
            self._refresh_pystray()

    # pystray (windows / linux)
    def _init_pystray(self):
        import pystray
        self.pystray = pystray
        self.icon = pystray.Icon(
            "owo-ifier", _pil(True), "owo-ifier", menu=self._pystray_menu())
        self.icon.visible = True

    def _pystray_menu(self):
        e, P = self.eng, self.pystray

        def level_item(name, label):
            def act(icon, item):
                e.set_level(name)

            def ison(item):
                return e.current_level() == name

            return P.MenuItem(label, act, radio=True, checked=ison)

        return P.Menu(
            P.MenuItem(lambda item: "%d words uwu'd" % e.count, None),
            P.MenuItem("Enabled", lambda icon, item: self._toggle_enabled(),
                       checked=lambda item: e.enabled),
            P.Menu.SEPARATOR,
            P.MenuItem("Intensity", P.Menu(
                level_item("owo", "Owo — light"),
                level_item("uwu", "Uwu — classic"),
                level_item("uvu", "Uvu — maximum"),
            )),
            P.Menu.SEPARATOR,
            P.MenuItem("Setup & permissions…",
                       lambda icon, item: self.open_settings()),
            P.Menu.SEPARATOR,
            P.MenuItem("Quit", lambda icon, item: self.quit()),
        )

    def _refresh_pystray(self):
        try:
            self.icon.icon = _pil(self.eng.enabled)
            self.icon.menu = self._pystray_menu()
            self.icon.update_menu()
        except Exception:
            pass


def main():
    if sys.stdout is None:                   # pyinstaller --windowed: no console
        sys.stdout = open(os.devnull, "w")
    if sys.stderr is None:
        sys.stderr = open(os.devnull, "w")
    if hasattr(sys.stdout, "reconfigure"):  # windows consoles are cp1252
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # any CLI flags (--demo, --level, …) delegate to the engine CLI
    if len(sys.argv) > 1:
        from owoifier import main as engine_main
        engine_main()
        return
    eng = OwOifier()
    tray = None
    startup_error = None
    try:
        tray = Tray(eng)
    except Exception:
        import traceback
        startup_error = traceback.format_exc()
    try:
        eng.start()
    except Exception as ex:
        startup_error = ("%s\n\nengine.start():\n%s" % (startup_error or "", ex))
    if startup_error:
        if sys.platform == "darwin":
            try:
                _error_window_appkit(tray, startup_error)
                from AppKit import NSApplication
                NSApplication.sharedApplication().run()
            except Exception:
                print(startup_error)
            return
        print(startup_error)
        try:
            _settings_tk(tray, error=startup_error)
        except Exception:
            pass
        return
    # first run: open the setup window (permission guide lives there)
    marker = os.path.expanduser(
        "~/Library/Application Support/owo-ifier/.setup-done")
    if not os.path.exists(marker):
        tray.open_settings()
    print("owo-ifier running — look for the owo icon in your %s." % {
        "darwin": "menu bar", "win32": "system tray"}.get(sys.platform, "tray"))
    print("Ctrl+Alt+O pauses anywhere. Ctrl+C here also quits.")
    try:
        if sys.platform == "darwin":
            from AppKit import NSApplication
            NSApplication.sharedApplication().run()
        else:
            tray.icon.run()
    except KeyboardInterrupt:
        pass
    finally:
        eng.stop()
    print("\nbye bye~ (´• ω •`)  %d words uwu'd total" % eng.count)


if __name__ == "__main__":
    main()
