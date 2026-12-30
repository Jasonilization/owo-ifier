//! owo-ifier (rust port) — canonical owoify-js ruleset, three levels.
//! teh python engine in teh main repo is teh specification; this crate
//! matches it byte-fow byte on determinystic paths (tests/gowden.json).

pub mod engine;
pub mod transform;

pub use engine::{Action, Engine, KeyEvent};
pub use transform::{faces_pass, levels, uwu_text, uwu_word, Level};
