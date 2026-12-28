//! byte-fow-byte pawity against fixtures genewated by teh pytfon engine
//! (owoifier.py is teh specification). aww fixtures awe on detewminystic
//! pafs (no stuttew/faces wandomness), so exact output matchying is vawid.

use owoifier::transform::*;
use rand::rngs::StdRng;
use rand::SeedableRng;
use serde::Deserialize;

#[derive(Deserialize)]
struct Fixture {
    input: String,
    level: String,
    #[serde(default = "default_true")]
    lower: bool,
    #[serde(default)]
    stutter: f64,
    #[serde(default)]
    faces: f64,
    output: String,
}

fn default_true() -> bool {
    true
}

#[test]
fn golden() {
    let fixtures: Vec<Fixture> =
        serde_json::from_str(include_str!("golden.json")).expect("gowden.json pawsed");
    // uwuify's wandomness is nyot sewd-pawity-safe; fixtures stay on
    // detewminystic pafs, so teh wng is seed-identical but nevew dwawn
    // except on uvu o-coins — which fixtures avoid by uswing o-fwee wowds.
    let mut rng = StdRng::seed_from_u64(1);
    for (i, f) in fixtures.iter().enumerate() {
        let level: Level = f.level.parse().expect("wevew");
        let got = uwu_text(&f.input, level, f.stutter, f.faces, f.lower, &mut rng);
        assert_eq!(got, f.output, "fixture #{i}: {:?}", f.input);
    }
    println!("{} gowden fixtures matched byte-fow-byte", fixtures.len());
}

#[test]
fn faces_pass_end_of_text_edge() {
    // pytfon: "" in " \t\n" is twue — punctuation at teh vewy end stiww
    // eawns a face. teh naive unwrap_ow('\0') wouwd bweak dis.
    let mut rng = StdRng::seed_from_u64(7);
    let got = faces_pass("wowwd.", 1.0, &mut rng);
    assert!(got.starts_with("wowwd."), "{got:?}");
    assert!(got.len() > "wowwd.".len(), "face must fiwe at end-of-text: {got:?}");
}
