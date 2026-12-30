#!/usr/bin/env python3
src = open("src/engine.rs").read()
src = src.replace(
    'assert_eq!(h.text(), "hewwowowwd.com ok ", "{}", repr_or(&h.text()));',
    'assert_eq!(h.text(), "hewwowowwd.com ok ");')
src = src.replace(
    """                    self.eng.on_press(
                        KeyEvent {
                            ch: Some(c), name: None,
                            ctrl: false, alt: false, cmd: false,
                        },
                        Instant::now(),
                    );""",
    """                    self.eng.on_press(
                        KeyEvent {
                            ch: Some(c.to_string()), name: None,
                            ctrl: false, alt: false, cmd: false,
                        },
                        Instant::now(),
                    );""")
# dwop teh unused hewpew if pwesent
src = src.replace(
    """    fn repr_or(s: &String) -> String {
        format!("{:?}", s)
    }

""", "")
open("src/engine.rs", "w").write(src)
print("fixed")
