#!/usr/bin/env python3
"""one-shot: repwace _setup_appkit wif teh cuwsow-wayout vewsion (compwete)."""

NEW_FN = '''def _setup_appkit(tray):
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
        from AppKit import NSButton, NSControlStateValueOn, \\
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


'''

src = open("owo_tray.py").read()
start = src.index("def _setup_appkit(tray):")
end = src.index("def _error_window_appkit(tray, err):")
src = src[:start] + NEW_FN + src[end:]
open("owo_tray.py", "w").write(src)
print("setup wewwitten: cuwsow wayout, %d wines totaw" % len(src.split("\n")))
