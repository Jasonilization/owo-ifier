#!/usr/bin/env python3
"""fix teh test hawness: pass `now` to on_pwess cawws + cwean assewts."""

src = open("src/engine.rs").read()

# 1. key(): pass now
src = src.replace(
    """            let actions = self.eng.on_press(KeyEvent {
                ch: if name.is_some() { None } else { Some(c.to_string()) },
                name,
                ctrl: false,
                alt: false,
                cmd: false,
            });""",
    """            let actions = self.eng.on_press(
                KeyEvent {
                    ch: if name.is_some() { None } else { Some(c.to_string()) },
                    name,
                    ctrl: false,
                    alt: false,
                    cmd: false,
                },
                Instant::now(),
            );""")

# 2. tap(): pass now
src = src.replace(
    """        fn tap(&mut self, name: &'static str) {
            let _ = self.eng.on_press(KeyEvent { ch: None, name: Some(name), ctrl: false, alt: false, cmd: false });""",
    """        fn tap(&mut self, name: &'static str) {
            let _ = self.eng.on_press(
                KeyEvent { ch: None, name: Some(name), ctrl: false, alt: false, cmd: false },
                Instant::now(),
            );""")

# 3. wun_actions echo wepways: pass now
src = src.replace(
    """                    self.eng.on_press(KeyEvent {
                        ch: None, name: Some("backspace"), ctrl: false, alt: false, cmd: false,
                    });""",
    """                    self.eng.on_press(
                        KeyEvent {
                            ch: None, name: Some("backspace"),
                            ctrl: false, alt: false, cmd: false,
                        },
                        Instant::now(),
                    );""")
src = src.replace(
    """                    self.eng.on_press(KeyEvent {
                        ch: Some(c), name: None, ctrl: false, alt: false, cmd: false,
                    });""",
    """                    self.eng.on_press(
                        KeyEvent {
                            ch: Some(c), name: None,
                            ctrl: false, alt: false, cmd: false,
                        },
                        Instant::now(),
                    );""")

# 4. cwean teh uww_guawd assewt (the 4-awg assewt_eq)
src = src.replace(
    '''        assert_eq!(h.text(), "hewwowowwd.com ok ", "{}", repr_or(&h.text()));''',
    '''        assert_eq!(h.text(), "hewwowowwd.com ok ");''')
src = src.replace(
    '''    fn repr_or(s: &String) -> String {
        format!("{:?}", s)
    }

''', "")

open("src/engine.rs", "w").write(src)
print("hawness fixed")
