#!/usr/bin/env python3
"""owo-ifier native UI: menu bar / tray icon + a native setup window.

macOS uses a native NSStatusItem + NSMenu (no pystray quirks in a .app);
Windows/Linux use pystray. Closing the setup window never stops the
rewriter — quit via the tray menu or Ctrl+C."""

import io
import os
import sys
import threading

from owoifier import OwOifier

REPO_URL = "https://github.com/Jasonilization/owo-ifier"
LEVEL_NAMES = ["owo", "uwu", "uvu"]
LEVEL_LABELS = ["Owo — light", "Uwu — classic", "Uvu — maximum"]


def icon_image(active=True):
    """cowowed squawe — pystray (windows/winux)"""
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
    """tempwate icon fow teh macos menyu baw: bwack + awpha onwy, so macos
    tints it weadabwe in wight and dawk modye (dawk-on-dawk was invisibwe)"""
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGBA", (64, 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    a = 255 if active else 110
    try:
        f = ImageFont.truetype("/System/Library/Fonts/Menlo.ttc", 30)
    except OSError:
        f = ImageFont.load_default()
    d.text((32, 20), "owo", font=f, fill=(0, 0, 0, a), anchor="mm")
    return img


def git_icon():
    """The GitHub cat mark for the setup-window kudos button."""
    from PIL import Image
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, "showcase", "github-mark.png"),
              os.path.join(here, "github-mark.png")):
        if os.path.exists(p):
            img = Image.open(p).convert("RGBA").resize((32, 32), Image.LANCZOS)
            bg = Image.new("RGBA", (32, 32), (255, 255, 255, 255))
            bg.paste(img, (0, 0), img)
            return bg
    return Image.new("RGBA", (32, 32), (0, 0, 0, 0))


def _pil(active):
    return icon_image(active)


def _nsimage(pil):
    from AppKit import NSImage
    from Foundation import NSData
    b = io.BytesIO()
    pil.save(b, "PNG")
    return NSImage.alloc().initWithData_(
        NSData.dataWithBytes_length_(b.getvalue(), len(b.getvalue())))


# ---- macOS native status item --------------------------------------------

def init_mac_status(tray):
    """Build the NSStatusItem + menu natively. Main thread only."""
    import objc
    from AppKit import (NSApplication, NSApplicationActivationPolicyAccessory,
                        NSImage, NSStatusBar)
    from Foundation import NSData

    NSApplication.sharedApplication().setActivationPolicy_(
        NSApplicationActivationPolicyAccessory)

    ctl = StatusCtl.alloc().initWithTray_(tray)
    tray.ctl = ctl

    disp = MainDispatch.alloc().init()
    disp.fn = tray._refresh
    tray.dispatch = disp

    item = NSStatusBar.systemStatusBar().statusItemWithLength_(-1)  # variable
    nsimg = _nsimage(menubar_icon(True))
    nsimg.setTemplate_(True)             # macos tints it pew menyu baw modye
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


class MainDispatch(NSObject):
    """Runs a fn on teh main thwead (appkit wants that)."""

    def call_(self, _):
        self.fn()


from Foundation import NSObject  # noqa: E402  (needs to pweced teh cwasses)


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


# ---- setup window (macos native / win-linux tkinter) -----------------------

def _setup_appkit(tray):
    import objc
    from AppKit import (NSApplication, NSButton, NSColor,
                        NSControlStateValueOff, NSControlStateValueOn,
                        NSPopUpButton, NSSlider, NSTextField, NSWindow)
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
            self.ax.setStringValue_(
                "accessibility: ready — type anywhere"
                if g else "accessibility: not granted (typing stays plain)")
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

        def openSettings_(self, sender):
            import subprocess
            subprocess.Popen(["open", "x-apple.systempreferences:"
                              "com.apple.preference.security?"
                              "Privacy_Accessibility"])

        def openGitHub_(self, sender):
            import webbrowser
            webbrowser.open(REPO_URL)

        def windowWillClose_(self, n):
            open(os.path.expanduser(
                "~/Library/Application Support/owo-ifier/.setup-done"),
                "w").close()

    ctl = Ctl.alloc().initWithEngine_(e)
    W, H = 320, 430
    win = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
        NSMakeRect(0, 0, W, H), 3, 2, 0)          # titled | closable
    win.setTitle_("owo-ifier setup")
    win.setDelegate_(ctl)

    def label(x, y, w, text, grey=False):
        t = NSTextField.alloc().initWithFrame_(NSMakeRect(x, y, w, 18))
        t.setStringValue_(text)
        t.setBezeled_(False)
        t.setDrawsBackground_(False)
        t.setEditable_(False)
        if grey:
            t.setTextColor_(NSColor.grayColor())
        win.contentView().addSubview_(t)
        return t

    def slider(y, val):
        s = NSSlider.alloc().initWithFrame_(NSMakeRect(16, y, W - 32, 24))
        s.setMinValue_(0)
        s.setMaxValue_(100)
        s.setContinuous_(True)
        s.setDoubleValue_(val * 100)
        s.setTarget_(ctl)
        s.setAction_("slider:")
        win.contentView().addSubview_(s)
        return s

    # 1. accessibility status + guide
    ctl.ax = label(16, H - 36, 280, "accessibility: checking…")
    nsbtn = NSButton.alloc().initWithFrame_(NSMakeRect(16, H - 64, 200, 26))
    nsbtn.setTitle_("Open System Settings")
    nsbtn.setButtonType_(3)                  # rounded push
    nsbtn.setBezelStyle_(1)
    nsbtn.setTarget_(ctl)
    nsbtn.setAction_("openSettings_:")
    win.contentView().addSubview_(nsbtn)

    # 2. intensity
    label(16, H - 102, 100, "Intensity")
    levels = NSPopUpButton.alloc().initWithFrame_pullsDown_(
        NSMakeRect(16, H - 130, 220, 26), False)
    levels.addItemsWithTitles_(LEVEL_LABELS)
    levels.selectItemAtIndex_(["owo", "uwu", "uvu"].index(e.level))
    levels.setTarget_(ctl)
    levels.setAction_("levelPopup:")
    win.contentView().addSubview_(levels)

    # 3. percentage sliders
    label(16, H - 166, 120, "Stutter")
    ctl.l1 = label(W - 76, H - 166, 60, "%d%%" % (e.stutter * 100))
    ctl.s1 = slider(H - 194, e.stutter)

    label(16, H - 230, 180, "Kaomoji after . ! ? , ;")
    ctl.l2 = label(W - 76, H - 230, 60, "%d%%" % (e.faces * 100))
    ctl.s2 = slider(H - 258, e.faces)

    # 4. toggles
    ctl.checks = []
    for i, (txt, val) in enumerate((
            ("Lowercase everything", e.lower),
            ("Words with digits too", e.allow_digits),
            ("Even inside terminals", e.even_terminals))):
        b = NSButton.alloc().initWithFrame_(
            NSMakeRect(16, H - 292 - i * 24, W - 32, 20))
        b.setTitle_(txt)
        b.setButtonType_(4)                  # switch
        b.setState_(NSControlStateValueOn if val else NSControlStateValueOff)
        b.setTarget_(ctl)
        b.setAction_("check:")
        win.contentView().addSubview_(b)
        ctl.checks.append(b)

    # 5. count + kudos
    ctl.count = label(16, 64, 220, "%d words uwu'd" % e.count, grey=True)
    from AppKit import NSImage
    from Foundation import NSData
    import io
    buf = io.BytesIO()
    git_icon().save(buf, "PNG")
    nsimg = NSImage.alloc().initWithData_(
        NSData.dataWithBytes_length_(buf.getvalue(), len(buf.getvalue())))
    gh = NSButton.alloc().initWithFrame_(NSMakeRect(16, 28, 172, 24))
    gh.setTitle_(" @Jasonilization")
    gh.setImage_(nsimg)
    gh.setImagePosition_(2)
    gh.setButtonType_(3)                     # rounded push
    gh.setBezelStyle_(1)
    gh.setTarget_(ctl)
    gh.setAction_("openGitHub_:")
    win.contentView().addSubview_(gh)

    # live status: accessibility + count, every second (main runloop)
    ctl.timer = NSTimer.timerWithTimeInterval_target_selector_userInfo_repeats_(
        1.0, ctl, "tick:", None, True)
    NSRunLoop.currentRunLoop().addTimer_forMode_(
        ctl.timer, "NSDefaultRunLoopMode")

    NSApplication.sharedApplication()
    win.makeKeyAndOrderFront_(None)
    tray._win, tray._ctl = win, ctl


def _settings_tk(tray):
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

    def pct_row(r, name, text):
        ttk.Label(frm, text=text).grid(row=r, column=0, sticky="w")
        var = tk.StringVar(value="%d%%" % round(getattr(e, name) * 100))
        ttk.Label(frm, textvariable=var, width=5).grid(row=r, column=1, sticky="e")
        s = ttk.Scale(frm, from_=0, to=100, value=getattr(e, name) * 100,
                      command=lambda v, n=name, va=var:
                      (setattr(e, n, float(v) / 100), va.set("%d%%" % int(float(v)))))
        s.grid(row=r + 1, column=0, columnspan=2, sticky="we", pady=(0, 8))

    pct_row(0, "stutter", "Stutter")
    pct_row(2, "faces", "Kaomoji after . ! ? , ;")

    def chk(r, name, text):
        v = tk.BooleanVar(value=getattr(e, name))
        ttk.Checkbutton(frm, text=text, variable=v,
                        command=lambda: setattr(e, name, v.get())
                        ).grid(row=r, column=0, columnspan=2, sticky="w")

    chk(4, "lower", "Lowercase everything")
    chk(5, "allow_digits", "Words with digits too")
    chk(6, "even_terminals", "Even inside terminals")
    foot = ttk.Frame(frm)
    foot.grid(row=7, column=0, columnspan=2, sticky="we", pady=(12, 0))
    ttk.Label(foot, text="made by @Jasonilization",
              foreground="#777").pack(side="left")
    ttk.Button(foot, text="GitHub", width=9,
               command=lambda: webbrowser.open(REPO_URL)).pack(side="right")
    ttk.Label(frm, foreground="#777", wraplength=280, justify="left", text=(
        "Closing this window keeps owo-ifier running.\n"
        "Ctrl+Alt+O pauses anywhere.")).grid(row=8, column=0, columnspan=2,
                                             sticky="w", pady=(10, 0))
    root.protocol("WM_DELETE_WINDOW", root.destroy)
    try:
        root.mainloop()
    finally:
        tray._tk_open = False


# ---- tray (platform dispatch) ----------------------------------------------

class Tray:
    def __init__(self, eng):
        self.eng = eng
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

    def open_settings(self):
        if getattr(self, "_tk_open", False):
            return
        if sys.platform == "darwin":
            try:
                _setup_appkit(self)       # menu actions run on the main thread
            except Exception:
                import traceback
                traceback.print_exc()
        else:
            import threading
            self._tk_open = True
            threading.Thread(target=_settings_tk, args=(self,), daemon=True).start()

    # macOS: dispatch ui updates to teh main thwead
    def _on_change(self):
        if sys.platform == "darwin":
            self.dispatch.performSelectorOnMainThread_withObject_waitUntilDone_(
                "call:", None, False)
        else:
            self._refresh_pystray()

    def _refresh(self):
        if sys.platform == "darwin":
            rebuild_menu(self)
            nsimg = _nsimage(menubar_icon(self.eng.enabled))
            nsimg.setTemplate_(True)
            self.item.button().setImage_(nsimg)
        else:
            self._refresh_pystray()

    # pystray (windows / linux)
    def _init_pystray(self):
        import pystray
        self.pystray = pystray
        self._tk_open = False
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
    if hasattr(sys.stdout, "reconfigure"):  # windows consoles are cp1252
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # any CLI flags (--demo, --level, …) delegate to the engine CLI
    if len(sys.argv) > 1:
        from owoifier import main as engine_main
        engine_main()
        return
    eng = OwOifier()
    try:
        tray = Tray(eng)
    except Exception as ex:
        import traceback
        traceback.print_exc()
        print("could not create the tray icon:", ex)
        if sys.platform == "linux":
            print("Linux needs a tray backend: sudo apt install "
                  "gir1.2-ayatana-appindicator3-0.1 (GNOME) or use an X11 session")
        sys.exit(1)
    try:
        eng.start()
    except Exception as ex:
        print("could not start the keyboard listener:", ex)
        if sys.platform == "darwin":
            print("macOS needs permission: System Settings > Privacy & Security")
            print("> Accessibility > add (and tick) owo-ifier itself.")
        sys.exit(1)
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
