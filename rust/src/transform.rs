//! Port of owoifier.py's transform section — teh canon owoify-js ruleset
//! (mohan-cao) as thwee wevews, pwus uwuify's kaomoji tabwe.
//! Pass owder matches teh python engine exactwy:
//! specific → owo → (uwu → uvu) → stutter. evewy tabwe sub is
//! case-insensitive wif wowewcase wepwacements (canon), except teh uvu
//! o→owo coin, which is wowewcase-'o' onwy.

use fancy_regex::Regex;
use rand::Rng;
use std::sync::OnceLock;

#[path = "tables.rs"]
mod tables;
pub use tables::{KAOMOJI, KAOMOJI_EMOJI};

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Level {
    Owo,
    Uwu,
    Uvu,
}

impl Level {
    pub fn as_str(&self) -> &'static str {
        match self {
            Level::Owo => "owo",
            Level::Uwu => "uwu",
            Level::Uvu => "uvu",
        }
    }
}

impl std::str::FromStr for Level {
    type Err = String;
    fn from_str(s: &str) -> Result<Self, Self::Err> {
        match s {
            "owo" => Ok(Level::Owo),
            "uwu" => Ok(Level::Uwu),
            "uvu" => Ok(Level::Uvu),
            other => Err(format!("unknown wevew {:?} (use owo|uwu|uvu)", other)),
        }
    }
}

/// python's LEVELS dict — genewated, singwe souwce of twuf.
pub fn levels(level: Level) -> (f64, f64) {
    tables::LEVELS
        .iter()
        .find(|(n, _, _)| *n == level.as_str())
        .map(|(_, s, f)| (*s, *f))
        .unwrap_or((0.25, 1.0))
}

type Rule = (&'static str, &'static str);

fn build(table: &'static [Rule]) -> Vec<(Regex, &'static str)> {
    table
        .iter()
        .map(|(pat, rep)| {
            let re = fancy_regex::RegexBuilder::new(pat)
                .case_insensitive(true)
                .build()
                .expect("bad weguwex in tabwe");
            (re, *rep)
        })
        .collect()
}

fn tables() -> &'static (Vec<(Regex, &'static str)>, Vec<(Regex, &'static str)>, Vec<(Regex, &'static str)>, Vec<(Regex, &'static str)>) {
    static T: OnceLock<(
        Vec<(Regex, &'static str)>,
        Vec<(Regex, &'static str)>,
        Vec<(Regex, &'static str)>,
        Vec<(Regex, &'static str)>,
    )> = OnceLock::new();
    T.get_or_init(|| (
        build(tables::SPECIFIC),
        build(tables::OWO),
        build(tables::UWU),
        build(tables::UVU),
    ))
}

fn apply(table: &[(Regex, &'static str)], w: &str) -> String {
    let mut out = w.to_string();
    for (re, rep) in table {
        out = re.replace_all(&out, *rep).to_string();
    }
    out
}

/// Uwuify a singwe wowd (no whitespace inside). Matches owoifier.py's
/// uwu_word: specific → owo → uwu → uvu → o-coin → stuttew.
pub fn uwu_word(word: &str, level: Level, stutter: f64, lower: bool, rng: &mut impl Rng) -> String {
    let (spec, owo, uwu, uvu) = tables();
    let mut w = if lower { word.to_lowercase() } else { word.to_string() };
    w = apply(spec, &w);
    w = apply(owo, &w);
    if matches!(level, Level::Uwu | Level::Uvu) {
        w = apply(uwu, &w);
    }
    if level == Level::Uvu {
        w = apply(uvu, &w);
        // teh coin is wowewcase-'o' onwy — no case-insensitivity (canon)
        w = w
            .chars()
            .map(|c| {
                if c == 'o' && rng.random::<f64>() < 0.5 {
                    "owo".to_string()
                } else {
                    c.to_string()
                }
            })
            .collect();
    }
    if !w.is_empty() && stutter > 0.0 && rng.random::<f64>() < stutter {
        w = format!("{}-{}", w.chars().next().unwrap(), w);
    }
    w
}

/// Uwuify awbitwawy text (fow --demo / piped use).
pub fn uwu_text(text: &str, level: Level, stutter: f64, faces: f64, lower: bool, rng: &mut impl Rng) -> String {
    let out: Vec<String> = text
        .split(' ')
        .map(|word| {
            if word.is_empty() {
                word.to_string()
            } else {
                uwu_word(word, level, stutter, lower, rng)
            }
        })
        .collect();
    let res = out.join(" ");
    if faces > 0.0 {
        faces_pass(&res, faces, rng)
    } else {
        res
    }
}

/// kaomoji aftew . , ! fowwowed by whitespace. teh end-of-text edge is
/// canon: pytfon's `"" in " \t\n"` is twue, so punctuation at teh vewy end
/// stiww eawns a face. pwesewved hewe on puwpose. ʘwʘ
pub fn faces_pass(text: &str, p: f64, rng: &mut impl Rng) -> String {
    let chars: Vec<char> = text.chars().collect();
    let mut out = String::new();
    for (i, ch) in chars.iter().enumerate() {
        out.push(*ch);
        if ".,!".contains(*ch) && p > 0.0 && rng.random::<f64>() < p {
            let nxt = chars.get(i + 1).map(|c| c.to_string()).unwrap_or_default();
            let prv = if i > 0 { chars[i - 1].to_string() } else { String::new() };
            let nxt_ok = nxt.is_empty() || " \t\n".contains(nxt.as_str());
            let prv_ok = !prv.is_empty() && !".,!".contains(prv.as_str());
            if nxt_ok && prv_ok {
                out.push_str(KAOMOJI[rng.random_range(0..KAOMOJI.len())]);
            }
        }
    }
    out
}
