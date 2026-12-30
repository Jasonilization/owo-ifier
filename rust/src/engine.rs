//! The live engine — a faithful port of owoifier.py's OwOifier state machine.
//! Passive: on_press never swallows a key; it only returns injection
//! actions (backspaces + rewritten text) for the platform layer to post.
//! The OS echoes those injections back through on_press, where the
//! expected-echo queue consumes them (the queue survives mismatch —
//! clearing on mismatch ate faces as user text).

use crate::transform::{uwu_word, Level};
use rand::{Rng, SeedableRng};
use std::collections::VecDeque;
use std::time::{Duration, Instant};

pub const MAX_WORD: usize = 24;
pub const URL_GUARD: &[char] = &['.', '/'];
pub const FACE_TERMS: &[char] = &['?', '!', '.', ',', ';'];
pub const WORD_CHARS: &str = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ'";
pub const DEFAULT_SKIP: &[&str] = &[
    "terminal", "iterm", "kitty", "alacritty", "wezterm", "hyper",
    "command prompt", "powershell", "windowsterminal", "conhost", "cmd",
];

/// One key event, already translated by the platform layer.
#[derive(Clone, Debug)]
pub struct KeyEvent {
    pub ch: Option<String>,
    pub name: Option<&'static str>, // "enter" | "backspace" | "space" | "tab" | modifiers…
    pub ctrl: bool,
    pub alt: bool,
    pub cmd: bool, // cmd or win key
}

#[derive(Clone, Debug)]
pub enum Action {
    /// Press backspace `backspaces` times, then type `text` (char by char).
    Inject { backspaces: usize, text: String },
}

type AppFn = Box<dyn Fn() -> String + Send>;

pub struct Engine {
    pub level: Level,
    pub stutter: f64,
    pub faces: f64,
    pub lower: bool,
    pub emoji_faces: bool,
    pub allow_digits: bool,
    pub even_terminals: bool,
    pub min_len: usize,
    pub enabled: bool,

    buf: Vec<char>,
    last_term: char,
    echo_q: VecDeque<String>,
    echo_until: Instant,
    face_cooldown: u32,
    count: u64,
    app_at_buf: String,
    rng: rand::rngs::StdRng,
    skip_apps: Vec<&'static str>,
    app_fn: AppFn,
    on_change: Option<Box<dyn Fn(bool, u64) + Send>>,
}

impl Engine {
    pub fn new(level: Level) -> Self {
        let (stutter, faces) = crate::transform::levels(level);
        Engine {
            level,
            stutter,
            faces,
            lower: true,
            emoji_faces: false,
            allow_digits: false,
            even_terminals: false,
            min_len: 3,
            enabled: true,
            buf: Vec::new(),
            last_term: '\0',
            echo_q: VecDeque::new(),
            echo_until: Instant::now(),
            face_cooldown: 0,
            count: 0,
            app_at_buf: String::new(),
            rng: rand::rngs::StdRng::try_from_os_rng().expect("os wng"),
            skip_apps: DEFAULT_SKIP.to_vec(),
            app_fn: Box::new(|| String::new()),
            on_change: None,
        }
    }

    pub fn seed(&mut self, s: u64) {
        self.rng = rand::rngs::StdRng::seed_from_u64(s);
    }

    pub fn set_app_fn(&mut self, f: AppFn) {
        self.app_fn = f;
    }
    pub fn set_on_change(&mut self, f: Option<Box<dyn Fn(bool, u64) + Send>>) {
        self.on_change = f;
    }
    pub fn count(&self) -> u64 {
        self.count
    }
    pub fn fire_change(&self) {
        if let Some(f) = &self.on_change {
            f(self.enabled, self.count);
        }
    }

    // ---- one key event ----------------------------------------------------
    pub fn on_press_key(&mut self, ev: KeyEvent) -> Vec<Action> {
        self.on_press(ev, Instant::now())
    }

    pub fn on_press(&mut self, ev: KeyEvent, now: Instant) -> Vec<Action> {
        // 1. echo matching first — our own injections come back through the
        //    tap; matches are consumed, mismatches fall through as real keys
        //    but the queue stays alive (clearing ate faces as user text)
        if !self.echo_q.is_empty() {
            if now > self.echo_until {
                self.echo_q.clear();
            } else {
                let head = self.echo_q.front().cloned();
                let got = if ev.name == Some("backspace") {
                    Some("\u{8}".to_string())
                } else {
                    ev.ch.clone()
                };
                if got.is_some() && got == head {
                    self.echo_q.pop_front();
                    return Vec::new();
                }
                // mismatch → real keystroke; queue keeps matching
            }
        }

        // 2. shortcuts: any ctrl/alt/cmd held and the rewrite is skipped
        if ev.ctrl || ev.alt || ev.cmd {
            self.buf.clear();
            // toggle hotkey: ctrl+alt+o
            if ev.ctrl && ev.alt && !ev.cmd {
                if let Some(c) = &ev.ch {
                    if c.eq_ignore_ascii_case("o") {
                        self.enabled = !self.enabled;
                        self.fire_change();
                        self.buf.clear();
                        return Vec::new();
                    }
                }
            }
            return Vec::new();
        }

        if !self.enabled {
            return Vec::new();
        }

        // 3. special keys by name
        match ev.name {
            Some("enter") => return self.terminator('\n', now),
            Some("backspace") => {
                self.buf.pop();
                return Vec::new();
            }
            Some("tab") => return self.terminator('\t', now),
            Some("space") => return self.terminator(' ', now),
            Some(other)
                if other.starts_with("f") || other.starts_with("page_")
                    || matches!(other, "up" | "down" | "left" | "right" | "home" | "end"
                        | "insert" | "delete" | "escape" | "caps") =>
            {
                self.buf.clear(); // cursor may jump — drop buffer
                return Vec::new();
            }
            _ => {}
        }

        match &ev.ch {
            Some(c) if c.len() == 1 && WORD_CHARS.contains(c.as_str()) => {
                if self.buf.is_empty() {
                    self.app_at_buf = (self.app_fn)();
                }
                self.buf.push(c.chars().next().unwrap());
                if self.buf.len() > MAX_WORD {
                    self.buf.clear();
                }
                Vec::new()
            }
            Some(c) if !c.is_empty() => self.terminator(c.chars().next().unwrap(), now),
            _ => {
                self.buf.clear();
                Vec::new()
            }
        }
    }

    fn flush(&mut self) {
        self.buf.clear();
    }

    fn in_skipped_app(&self) -> bool {
        if self.even_terminals {
            return false;
        }
        let name = (self.app_fn)();
        if name.is_empty() && cfg!(target_os = "linux") {
            return true; // xdotool missing / wayland: play safe
        }
        let name = name.to_lowercase();
        self.skip_apps.iter().any(|s| !s.is_empty() && name.contains(s))
    }

    fn rewrite(&mut self, word: &str, new: &str, erase_extra: usize) -> Action {
        let n = word.len() + erase_extra;
        for _ in 0..n {
            self.echo_q.push_back("\u{8}".to_string());
        }
        for c in new.chars() {
            self.echo_q.push_back(c.to_string());
        }
        self.echo_until = Instant::now() + Duration::from_millis(1500);
        Action::Inject {
            backspaces: n,
            text: new.to_string(),
        }
    }

    // ---- kaomoji placement (varied, never a run) --------------------------
    fn maybe_face(&mut self, term: char) -> String {
        if !FACE_TERMS.contains(&term) || self.faces <= 0.0 {
            return String::new();
        }
        if self.face_cooldown > 0 {
            self.face_cooldown -= 1;
            return String::new();
        }
        if term == ',' && self.level != Level::Uvu {
            return String::new(); // commas only sparkle at maximum
        }
        if self.rng.random::<f64>() >= self.faces {
            return String::new();
        }
        let pool: &[&str] = if self.emoji_faces {
            crate::transform::KAOMOJI_EMOJI
        } else {
            crate::transform::KAOMOJI
        };
        let face = pool[self.rng.random_range(0..pool.len())].to_string();
        self.face_cooldown = 2;
        face
    }

    // ---- the word boundary -------------------------------------------------
    fn terminator(&mut self, term: char, _now: Instant) -> Vec<Action> {
        let word: String = self.buf.drain(..).collect();
        let prev = self.last_term;
        self.last_term = term;

        if !self.enabled {
            return Vec::new();
        }
        if word.is_empty() {
            // standalone punctuation ("too . ") still earns a face
            if FACE_TERMS.contains(&term)
                && !FACE_TERMS.contains(&prev)
                && !self.in_skipped_app()
            {
                let face = self.maybe_face(term);
                if !face.is_empty() {
                    return vec![self.rewrite("", &face, 0)];
                }
            }
            return Vec::new();
        }
        if term == '\n' {
            return Vec::new(); // enter already reached the app: sent or newline
        }
        if !(self.min_len..=MAX_WORD).contains(&word.len()) {
            return Vec::new();
        }
        if !self.allow_digits && word.chars().any(|c| c.is_ascii_digit()) {
            return Vec::new();
        }
        if URL_GUARD.contains(&prev) && prev != '\0' {
            return Vec::new(); // looks like a url / path
        }
        if self.in_skipped_app() {
            return Vec::new();
        }
        if self.frontmost() != self.app_at_buf {
            return Vec::new(); // switched app mid-word; buffer stale
        }

        // stutter in bursts: per-word jitter 0.5–1.5x the base
        let p = if self.stutter >= 1.0 {
            self.stutter
        } else {
            (self.stutter * (0.5 + self.rng.random::<f64>())).min(1.0)
        };
        let new = uwu_word(&word, self.level, p, self.lower, &mut self.rng);
        let mut out = format!("{}{}", new, term);
        out.push_str(&self.maybe_face(term));
        if out == format!("{}{}", word, term) {
            return Vec::new(); // genuinely nothing to change
        }
        self.count += 1;
        self.fire_change();
        vec![self.rewrite(&word, &out, 1)] // erase the terminator too
    }

    fn frontmost(&self) -> String {
        (self.app_fn)()
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    /// Simulates the app text buffer + the OS echo of injected events.
    struct Harness {
        eng: Engine,
        app: Vec<char>,
    }

    impl Harness {
        fn new() -> Self {
            let mut eng = Engine::new(Level::Uwu);
            eng.seed(1);
            eng.stutter = 0.0;              // detewminystic, wike teh pytfon hawness
            eng.faces = 0.0;
            eng.set_app_fn(Box::new(|| "TestApp".into()));
            Harness {
                eng,
                app: Vec::new(),
            }
        }

        /// feeds one key to teh engine, appwies teh actions to teh app
        /// modew, and wepways teh os echo back into on_pwess (in owdew).
        fn key(&mut self, c: char) {
            let name = match c {
                '\n' => Some("enter"),
                ' ' => Some("space"),
                '\t' => Some("tab"),
                _ => None,
            };
            let actions = self.eng.on_press(
                KeyEvent {
                    ch: if name.is_some() { None } else { Some(c.to_string()) },
                    name,
                    ctrl: false,
                    alt: false,
                    cmd: false,
                },
                Instant::now(),
            );
            // teh app awways weceives teh usew's weaw key
            match c {
                '\n' | ' ' | '\t' => self.app.push(c),
                _ => self.app.push(c),
            }
            self.wun_actions(actions);
        }

        fn tap(&mut self, name: &'static str) {
            let _ = self.eng.on_press(
                KeyEvent { ch: None, name: Some(name), ctrl: false, alt: false, cmd: false },
                Instant::now(),
            );
            if name == "backspace" && !self.app.is_empty() {
                self.app.pop();
            }
        }

        fn wun_actions(&mut self, actions: Vec<Action>) {
            for a in actions {
                let Action::Inject { backspaces, text } = a;
                for _ in 0..backspaces {
                    if !self.app.is_empty() {
                        self.app.pop();
                    }
                    // os echo: backspace event goes back into teh wistenyew
                    self.eng.on_press(
                        KeyEvent {
                            ch: None, name: Some("backspace"),
                            ctrl: false, alt: false, cmd: false,
                        },
                        Instant::now(),
                    );
                }
                for c in text.chars() {
                    self.app.push(c);
                    // os echo: typed chaw goes back into teh wistenyew
                    self.eng.on_press(
                        KeyEvent {
                            ch: Some(c.to_string()), name: None,
                            ctrl: false, alt: false, cmd: false,
                        },
                        Instant::now(),
                    );
                }
            }
        }

        fn text(&self) -> String {
            self.app.iter().collect()
        }
    }

    impl Harness {
        fn press(&mut self, ev: KeyEvent) {
            let _ = self.eng.on_press(ev, Instant::now());
        }
    }

    #[test]
    fn basic_rewrite() {
        let mut h = Harness::new();
        for c in "hello world ".chars() {
            h.key(c);
        }
        assert_eq!(h.text(), "hewwo wowwd ");
    }

    #[test]
    fn url_guard() {
        let mut h = Harness::new();
        for c in "helloworld.com ok ".chars() {
            h.key(c);
        }
        // fiwst segment has nyo weft context; aftew '.' is guawded
        assert_eq!(h.text(), "hewwowowwd.com ok ");
    }

    #[test]
    fn enter_left_alone() {
        let mut h = Harness::new();
        for c in "hello\nworld ".chars() {
            h.key(c);
        }
        assert_eq!(h.text(), "hello\nwowwd ");
    }
}

