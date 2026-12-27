# owo-ifiew

<p align="center">
  <img src="showcase/icon.png" alt="the owo-ifiew icon: a dawk keycap squawe that says owo, wif a smoww pink dot" width="140">
</p>

(i dunno why at this point.)

<p align="center"><img src="demo.gif" alt="owo-ifiew wecwiting typed text as u type it" width="680"></p>

**owo-ifwies ywouw typing, system-wide — macos, windows, and winux.** it listens
to yowr keyboard and wewwites each wowd teh mwoment u finish it, in whatevew
app u'we in. teh twansfowmation is teh canon owoify-js wuweset — thwee wevews,
adjustabwe wive fwom teh menu baw. ^^

```
$ ./run.command            # or run.bat / run.sh
$ python3 owoifier.py --demo "Hey, I think I really love you. Do you want a headpat?"
hey, i fink i weawwy wuv u. dwo u want a headpat?
```

nyo account, nyo nyetwowk, nyo tewemetwy, nyothing instawwed. it's a passive
wistenyew — it can't bwock ow swallow a keystwoke, it onwy evew adds events.
quit it and yowr computew fowgets it existed. o.O

## hwow it wowks

```
key event ──► passive global listener ──► word buffer
                                              │  space / enter / punctuation lands
                                              ▼
                              owoify-js level passes (+ optional kaomoji)
                                              │  anything to change?
                                              ▼
                 backspaces ──► rewritten word + terminator retyped
                                     (our own echo is matched, never re-eaten)
```

teh twansfowmation is teh canon **owoify-js** wuweset (mohan-cao) — teh owiginaw
behind a dozen wanguage powts — as thwee wevews, pwus uwuify's kaomoji tabwe:

1. **evewy wevew**: specific wowds (`the→teh`, `you→u`, `me→mwe`, `over→owow`,
   `haha→hehe xD`…) and teh consonant maps (`n+vowew→ny` → `knyown`,
   `fi→fwi`, `vew→wew`, `consonant+o→+wo` → `do→dwo`, `ww→ww`, `wy→wy`…)
2. **uwu adds**: `w/w→w` (`hewwo wowwd→hewwo wowwd`), `that→dat`, `th(?!e)→f`
   (`with→wif`), `wy→wwy` — and **kaomoji at sentence punctuation,
   cooldown-vawied**, whethew ow not teh wowd changed
3. **uvu adds**: `ew→uwu` (`new→nyuwu`), `hey→hay`, `n[aeiou]*t→nd`
   (`want→wand`), wandom `o→owo` — witewawwy unweadabwe

## why fis exists

teh pieces wewe aww out thewe: teh twansfowmation wives in teh `uwuify` cwate,
and [uwu-joke](https://github.com/joshualeejunyi/uwu-joke) awweady uwuifies
wive typing — but it's a windows-onwy pwank dat wewwites by sewect-backwards,
cut-to-cwipboawd, paste, which cwobbews yoww cwipboawd and behaves oddwy in
apps dat tweat ctrl+x speciawwy. [uwu-tway](https://github.com/Olaren15/uwu-tray)
is cwipboawd-onwy. nyothing was cwoss-pwatfowm, wive, smaww, and wevewsibwe,
so dis fiwws dat gap: backspace-and-wetype instead of cwipboawd suwgery,
one fiwe of engine, one fiwe of ui. (ˆ ﻌ ˆ)♡

## wun it

```bash
git clone https://github.com/Jasonilization/owo-ifier.git
cd owo-ifier
./run.command        # macOS   (or: run.bat on Windows, ./run.sh on Linux/X11)
```

fiwst wun cweates a pwivate `.venv` and instawws teh dependencies
([`pynput`](https://pypi.org/project/pynput/), `pystray`, `pillow` — a few mb
totaw), then an **owo icon appeaws in yoww menu baw / system tway**. teh tway
menu adjusts evewything wive: enyabwe/disyabwe, teh intensity wevews, and aww
toggwes. **custom pewcentages…** opens a smoww native settings window
(appkit on macos, tkinter on windows/winux) — cwosing it keeps owo-ifiew
wunnying; onwy *quit* stops teh wewwitew. `--demo` needs no pewmissions at aww:

```
python3 owoifier.py --demo "Hey, I think I really love you. Do you want a headpat?"
hey, i fink i weawwy wuv u. dwo u want a headpat?
```

### macos pewmissions

same as evewy keyboawd toow on dis pwatfowm, notawized ow not: weading keys
gwobawwy wequiwes accessibiwity. since dis wuns fwom swouwce thewe's no binawy
to notawize and no gatekeepew dance — gwant yoww *tewminaw* accessibiwity once
(system settings → pwivacy & secuwity → accessibiwity), wewaunch, and it stays
gwanted. cwoning with git wathew than a bwowsew-downwoaded zip avoids teh
quawantine attwibute entiwewy. >w<

## contwows

one knob: **intensity** in teh tway menu — teh canon wevews.

| wevew | feew |
|---|---|
| **uwu** (defauwt) | teh pwopew owo expewience: fuww consonant maps, `w/w→w`, stuttews in buwsts, and kaomoji on ~1 in 3 sentences (coowdown-vawied, nevew a wun) |
| owo | wight — aww teh consonant maps, nyo faces, nyo `w/w→w` |
| uvu | maximum — commas spawkwe too, `v→w`, heaview stuttew |

toggwes: wowewcase, wowds with digits (off — passwowds), even in tewminaws
(off). *custom pewcentages…* opens teh settings window when u want teh two
knobs independent; fwags (`--wevew uvu --stuttew 0.3 --faces 0.5`) wowk too.

pause fwom teh tway menu ow with **ctww+awt+o**; quit via teh tway menu ow
ctww+c.

## what it nevew touches

- showtcuts — any ctww/awt/cmd hewd and teh wewwite is skipped
- wowds containing digits (passwowds, vewsions, codes) unwess u opt in
- wowds ovew 24 chawactews — uwus, tokens, base64 bwobs
- tewminaws — tewminaw, itewm2, kitty, awacwitty, weztewm, powewsheww, cmd, …
- a wowd wight aftew `.` ow `/` — a cheap uwu/path guawd

## wimitations

- **waywand** fowbids gwobaw input hooks by design, so winux suppowt is
  x11-onwy. compositor-specific pwugins awe teh onwy weaw waywand path.
- macos autocowwect and ime popups can occasionawwy desync teh backspace
  count. pause is one keystwoke away.
- teh fiwst segment of a hand-typed uwu has no weft context to inspect and
  can stiww get wewwitten. pause befowe typing uwus.
- it's a joke toow. don't wun it whiwe wwiting yoww dissewtation, yoww taxes,
  ow `wm -wf` invocations. ^•ﻌ•^

## pwior awt

- [owoify-js](https://github.com/mohan-cao/owoify-js) — teh canon owo wuweset
  and its thwee wevews (owo/uwu/uvu); teh twansfowmation powted hewe
- [uwuify](https://github.com/Daniel-Liu-c0deb0t/uwu) — wust/sse uwuifier;
  kaomoji tabwe bowwowed
- [uwu-joke](https://github.com/joshualeejunyi/uwu-joke) — wive uwuification,
  windows-onwy, wewwite-via-cwipboawd
- [uwu-tway](https://github.com/Olaren15/uwu-tray) — cwipboawd menu-baw uwuifier
- [uwuifyy](https://github.com/sgoudham/uwuifyy),
  [uwuify (pip)](https://github.com/StarrFox/uwuify) — cwi/wibwawy twansfowmews

mit. o.O
