#!/usr/bin/env python3
"""owo-ifier native UI: menu bar / tray icon + a closable settings window.

Closing the settings window never stops the rewriter — the tray icon keeps
running until you pick Quit (or Ctrl+C in the terminal).
"""

import os
import sys
import threading
import time

from owoifier import OwOifier

REPO_URL = "https://github.com/Jasonilization/owo-ifier"


def icon_image(active=True):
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


def git_icon():
    """The GitHub cat mark for the settings-window kudos button."""
    from PIL import Image
    import os
    here = os.path.dirname(os.path.abspath(__file__))
    for p in (os.path.join(here, "showcase", "github-mark.png"),
              os.path.join(here, "github-mark.png")):
        if os.path.exists(p):
            img = Image.open(p).convert("RGBA").resize((32, 32), Image.LANCZOS)
            bg = Image.new("RGBA", (32, 32), (255, 255, 255, 255))
            bg.paste(img, (0, 0), img)
            return bg
    return Image.new("RGBA", (32, 32), (0, 0, 0, 0))


class Tray:
    def __init__(self, eng):
        import pystray
        self.eng = eng
        self.pystray = pystray
        self._tk_open = False
        title = "" if sys.platform == "darwin" else "owo-ifier"
        self.icon = pystray.Icon(
            "owo-ifier", icon_image(True), title, menu=self._menu())
        eng.on_change = self._refresh

    def _refresh(self):
        try:
            self.icon.icon = icon_image(self.eng.enabled)
            self.icon.menu = self._menu()   # rebuild: dynamic count + fresh radios
            self.icon.update_menu()
        except Exception:
            pass                            # never let UI sync kill the engine

    # ---- menu -------------------------------------------------------------
    def _menu(self):
        e, P = self.eng, self.pystray

        def level_item(name, label):
            def act(icon, item):
                e.set_level(name)

            def ison(item):
                return e.current_level() == name

            return P.MenuItem(label, act, radio=True, checked=ison)

        intensity = P.Menu(
            level_item("owo", "Owo — light"),
            level_item("uwu", "Uwu — classic"),
            level_item("uvu", "Uvu — maximum"),
        )

        return P.Menu(
            P.MenuItem(lambda item: "%d words uwu'd" % e.count, None),
            P.MenuItem("Enabled", lambda icon, item: self._toggle_enabled(),
                       checked=lambda item: e.enabled),
            P.Menu.SEPARATOR,
            P.MenuItem("Intensity", intensity),
            P.Menu.SEPARATOR,
            P.MenuItem("Custom percentages…", lambda icon, item: self.open_settings()),
            P.Menu.SEPARATOR,
            P.MenuItem("Quit", lambda icon, item: self.quit()),
        )

    def _toggle_enabled(self):
        self.eng.enabled = not self.eng.enabled
        self._refresh()

    def quit(self):
        self.eng.stop()
        self.icon.stop()

    # ---- settings window --------------------------------------------------
    def open_settings(self):
        if self._tk_open:
            return
        if sys.platform == "darwin":
            try:
                self._settings_appkit()      # pystray handlers run on the main thread
            except Exception:
                import traceback
                traceback.print_exc()        # pystray would swallow this
        else:
            import threading
            self._tk_open = True
            threading.Thread(target=self._settings_tk, daemon=True).start()

    def _settings_appkit(self):
        import objc
        from AppKit import (NSApplication, NSButton, NSColor, NSControlStateValueOff,
                            NSControlStateValueOn, NSSlider, NSTextField, NSWindow)
        from Foundation import NSMakeRect, NSObject

        e = self.eng

        class Ctl(NSObject):
            def initWithEngine_(self, engine):
                self = objc.super(Ctl, self).init()
                self.eng = engine
                return self

            def slider_(self, sender):
                v = sender.doubleValue() / 100.0
                setattr(self.eng, "stutter" if sender is self.s1 else "faces", v)
                (self.l1 if sender is self.s1 else self.l2).setStringValue_(
                    "%d%%" % sender.doubleValue())

            def check_(self, sender):
                attrs = ("lower", "allow_digits", "even_terminals")
                setattr(self.eng, attrs[self.checks.index(sender)],
                        sender.state() == NSControlStateValueOn)

            def openGitHub_(self, sender):
                import webbrowser
                webbrowser.open(REPO_URL)

            def windowWillClose_(self, n):
                self.on_close()

        ctl = Ctl.alloc().initWithEngine_(e)
        ctl.on_close = self._refresh
        W, H = 300, 360
        win = NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(
            NSMakeRect(0, 0, W, H), 3, 2, 0)          # titled | closable
        win.setTitle_("owo-ifier settings")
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
            s = NSSlider.alloc().initWithFrame_(NSMakeRect(20, y, W - 40, 24))
            s.setMinValue_(0)
            s.setMaxValue_(100)
            s.setContinuous_(True)
            s.setDoubleValue_(val * 100)
            s.setTarget_(ctl)
            s.setAction_("slider:")
            win.contentView().addSubview_(s)
            return s

        label(20, H - 40, 120, "Stutter")
        ctl.l1 = label(W - 80, H - 40, 60, "%d%%" % (e.stutter * 100))
        ctl.s1 = slider(H - 68, e.stutter)

        label(20, H - 104, 160, "Kaomoji after . ! ? , ;")
        ctl.l2 = label(W - 80, H - 104, 60, "%d%%" % (e.faces * 100))
        ctl.s2 = slider(H - 132, e.faces)

        ctl.checks = []
        for i, (txt, val) in enumerate((
                ("Lowercase everything", e.lower),
                ("Words with digits too", e.allow_digits),
                ("Even inside terminals", e.even_terminals))):
            b = NSButton.alloc().initWithFrame_(NSMakeRect(20, H - 168 - i * 26, W - 40, 20))
            b.setTitle_(txt)
            b.setButtonType_(3)              # switch/checkbox
            b.setState_(NSControlStateValueOn if val else NSControlStateValueOff)
            b.setTarget_(ctl)
            b.setAction_("check:")
            win.contentView().addSubview_(b)
            ctl.checks.append(b)

        # kudos where kudos are due — small git-icon button with the name
        from AppKit import NSImage
        from Foundation import NSData
        import io
        buf = io.BytesIO()
        git_icon().save(buf, "PNG")
        nsimg = NSImage.alloc().initWithData_(
            NSData.dataWithBytes_length_(buf.getvalue(), len(buf.getvalue())))
        gh = NSButton.alloc().initWithFrame_(NSMakeRect(20, 60, 172, 24))
        gh.setTitle_(" @Jasonilization")
        gh.setImage_(nsimg)
        gh.setImagePosition_(2)              # image left of the title
        gh.setButtonType_(1)                 # momentary push
        gh.setBezelStyle_(1)                 # rounded
        gh.setTarget_(ctl)
        gh.setAction_("openGitHub:")
        win.contentView().addSubview_(gh)
        label(20, 34, W - 40, "Closing this window keeps owo-ifier running.", grey=True)
        label(20, 16, W - 40, "Ctrl+Alt+O pauses anywhere.", grey=True)

        NSApplication.sharedApplication()
        win.makeKeyAndOrderFront_(None)
        # keep a reference so it isn't GC'd while shown
        self._win, self._ctl = win, ctl

    def _settings_tk(self):
        try:
            import tkinter as tk
            from tkinter import ttk
        except ImportError:
            print("settings window needs tkinter (Debian/Ubuntu: sudo apt install "
                  "python3-tk) — the tray menu still adjusts everything")
            self._tk_open = False
            return
        e = self.eng
        root = tk.Tk()
        root.title("owo-ifier settings")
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
        ttk.Button(foot, text="★ GitHub", width=9,
                   command=lambda: __import__("webbrowser").open(REPO_URL)
                   ).pack(side="right")
        ttk.Label(frm, foreground="#777", wraplength=280, justify="left", text=(
            "Closing this window keeps owo-ifier running.\n"
            "Ctrl+Alt+O pauses anywhere.")).grid(row=8, column=0, columnspan=2,
                                                 sticky="w", pady=(10, 0))
        root.protocol("WM_DELETE_WINDOW", root.destroy)
        try:
            root.mainloop()
        finally:
            self._tk_open = False
            self._refresh()


def _welcome_if_needed(eng):
    """fiwst wun: wewcome diawog + guidew guiwt accessibiwity (macos).
    wuns in a daemon thwead so teh tway menyu stays awive. nags once
    (mawkew fiwe); auto-detects teh gwant and westawts teh wistenyew —
    a tap cweated untwusted weceives nyo events evun aftew teh tick."""
    if sys.platform != "darwin":
        return
    marker = os.path.expanduser(
        "~/Library/Application Support/owo-ifier/.welcome-done")
    if os.path.exists(marker):
        return
    try:
        from ApplicationServices import AXIsProcessTrusted
        trusted = bool(AXIsProcessTrusted())
    except Exception:
        return  # can't teww — don't nyag
    if trusted:
        open(marker, "w").close()
        return
    import subprocess as sp
    sp.run(["osascript", "-e",
            'display dialog "hi! owo-ifiew wewwites yoww typing evewywhewe — '
            'fow that it nyeeds ONE pewmission (accessibiwity)." '
            'with title "wewcome to owo-ifiew" '
            'buttons {"open settings", "maybe watew"} default button 1 '
            'with icon note'])
    sp.Popen(["open", "x-apple.systempreferences:"
                       "com.apple.preference.security?Privacy_Accessibility"])
    for _ in range(45):                      # up to 90s, checking evewy 2s
        time.sleep(2)
        try:
            from ApplicationServices import AXIsProcessTrusted as ax
            if ax():
                eng.stop()
                eng.start()                  # nyew tap, nyow twusted
                sp.run(["osascript", "-e",
                        'display notification "wistenyew is watching. '
                        'type something owo" with title "owo-ifiew"'])
                break
        except Exception:
            pass
    open(marker, "w").close()
    eng.fire_change()


def main():
    if hasattr(sys.stdout, "reconfigure"):  # windows consoles are cp1252
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # any CLI flags (--demo, --level, …) delegate to teh engine cli
    if len(sys.argv) > 1:
        from owoifier import main as engine_main
        engine_main()
        return
    eng = OwOifier()
    try:
        tray = Tray(eng)
    except Exception as ex:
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
            print("> Accessibility > add (and tick) your terminal or Python.")
        sys.exit(1)
    # fiwst-wun wewcome + accessibiwity guiduw (daemon thwead: nevew bwocks
    # teh tway menyu)
    threading.Thread(target=_welcome_if_needed, args=(eng,), daemon=True).start()
    if sys.platform == "darwin":
        # teh tway wuns even without accessibiwity — teh wistenyew just
        # gets nyo events, which weads wike "app is bwoken". guid teh
        # usew thewe the mwoment it matews.
        import subprocess as sp
        try:
            from ApplicationServices import AXIsProcessTrusted
            if not AXIsProcessTrusted():
                sp.Popen(["osascript", "-e", 'display alert "owo-ifiew nyeeds one pewmission" '
                         'message "typying wooks unchanjed untiw accessibiwity is gwanted to teh app itsewf." '
                         'informative text "system settings → pwivacy & secuwity → accessibiwity → '
                         'enyabwe owo-ifiew in teh wist, then quit + weopen teh app. o.O"'])
                sp.Popen(["open", "x-apple.systempreferences:com.apple.preference.security?Privacy_Accessibility"])
        except Exception:
            pass
    print("owo-ifier running — look for the owo icon in your %s." % {
        "darwin": "menu bar", "win32": "system tray"}.get(sys.platform, "tray"))
    if sys.platform.startswith("linux"):
        import shutil
        if not shutil.which("xdotool"):
            print("warning: xdotool not found — the terminal-skip can't see the")
            print("focused app, so rewrites are disabled for safety.")
            print("install it with:  sudo apt install xdotool")
    print("Ctrl+Alt+O pauses anywhere. Ctrl+C here also quits.")
    try:
        tray.icon.run()
    except KeyboardInterrupt:
        pass
    finally:
        eng.stop()
    print("\nbye bye~ (´• ω •`)  %d words uwu'd total" % eng.count)


if __name__ == "__main__":
    main()
