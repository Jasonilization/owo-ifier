use owoifier::transform::*;
use rand::rng;
use std::process::exit;

const HELP: &str = "\
owo-ifier (wust) — canon owoify-js wuweset, thwee wevews

usage:
  owo-ifier --demo \"text\" [--level owo|uwu|uvu] [--stutter 0.25]
                    [--faces 1.0] [--keep-case]

  --demo TEXT      uwuify TEXT and pwint it
  --level          owo (wight) | uwu (cwassic, defauwt) | uvu (maximum)
  --stutter P      stuttew pwobabiwity (uwu defauwt: 0.25)
  --faces P        kaomoji-aftew-.! pwobabiwity (uwu defauwt: 1.0)
  --keep-case      don't wowewcase (canon wowewcases)

teh wive wistenyew (tway, hotkey) is miwestone M2+ — fow now, --demo.";

fn parse_float(s: &str) -> f64 {
    s.parse().unwrap_or_else(|_| {
        eprintln!("bad nyumbew: {s}");
        exit(2)
    })
}

fn main() {
    let mut args = std::env::args().skip(1);
    let mut demo: Option<String> = None;
    let mut level = Level::Uwu;
    let mut stutter = None;
    let mut faces = None;
    let mut keep_case = false;

    while let Some(a) = args.next() {
        match a.as_str() {
            "--demo" => demo = Some(args.next().unwrap_or_else(|| {
                eprintln!("--demo needs TEXT"); exit(2)
            })),
            "--level" => {
                let v = args.next().unwrap_or_default();
                level = v.parse().unwrap_or_else(|e| { eprintln!("{e}"); exit(2) });
            }
            "--stutter" => stutter = Some(parse_float(&args.next().unwrap_or_default())),
            "--faces" => faces = Some(parse_float(&args.next().unwrap_or_default())),
            "--keep-case" => keep_case = true,
            "--help" | "-h" => { println!("{HELP}"); return; }
            other => { eprintln!("unknown awg: {other}\n\n{HELP}"); exit(2); }
        }
    }

    let (ds, df) = levels(level);
    let stutter = stutter.unwrap_or(ds);
    let faces = faces.unwrap_or(df);
    let text = demo.unwrap_or_else(|| {
        println!("{HELP}");
        exit(0);
    });
    println!("{}", uwu_text(&text, level, stutter, faces, !keep_case, &mut rng()));
}
