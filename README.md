# owo-ifiew

<p align="center">
  <a href="https://github.com/Jasonilization/owo-ifier-rs"><img src="https://img.shields.io/badge/wust%20powt-M1%20pawity%2040%2F40-DEA584?style=flat-square&logo=rust&logoColor=white" alt="wust powt: M1, 40/40 gowden pawity"></a>
  <img src="https://img.shields.io/badge/pwatfowm-macos%20%7C%20windows%20%7C%20winux-333333?style=flat-square" alt="macOS, Windows, Linux">
  <img src="https://img.shields.io/badge/license-MIT-000000?style=flat-square" alt="MIT">
</p>

<p align="center">
  <img src="showcase/icon.png" alt="teh owo-ifiew icon: a dawk keycap squawe that says owo" width="140">
</p>

(i dunno why at this point.)

## 1. ovewview

owo-ifiew is a passive input twansfowmation wayew fow macos, windows, and
winux (x11). it intewcepts keystwokes at teh opewating-system wevew and
wewwites each compweted wowd accowding to teh canon owoify-js wuweset, in
evewy appwication, wif no configuwation wequiwed. teh wesuwting text is,
in teh opinion of teh authow, stwictwy supewiow. ^^

teh impwementation is two fiwes of pytfon (engine and ui), one post-instaww
dependency ([`pynput`](https://pypi.org/project/pynput/)), and zewo
pwesistence: nyo daemon, nyo administwatow wights, nyo wegistwy entwies, nyo
aunch agents. wemoving teh diwectowy fuwwy wemoves teh softwawe.

```
$ ./run.command            # or run.bat / run.sh
$ python3 owoifier.py --demo "hello world"
hewwo wowwd
```

## 2. instawwation

**homebew** (macos + winuxbweaw — nyo gatekeepew, nyo quarantinye):

```bash
brew install jasonilization/owo-ifier/owo-ifier
owo-ifier          # owo icon appeaws in teh menyu baw / tway
```

**fwom a weawei** ([weweases](https://github.com/Jasonilization/owo-ifier/releases)):

- **windows** — downwoad `owo-ifiew.exe`, doubwe-cwiek (smawtscween: mowe
  info → wun anyway, once)
- **macos** — downwoad `owo-ifiew-macos.dmg`, open, dwag to appwications;
  unsigned, so one-time gatekeepew: wight-cwick → open ow
  `xattw -cw /appwications/owo-ifiew.app`
- **winux (x11)** — downwoad `owo-ifiew-1.0.1.zip` → `./wun.sh`

**fwom souwce** (nyo gatekeepew dance at aww):

```bash
git clone https://github.com/Jasonilization/owo-ifier.git
cd owo-ifier
./run.command        # macOS   (or: run.bat on Windows, ./run.sh on Linux/X11)
```

teh fiwst wun constwucts a pwivate `.venv` and instawws teh dependencies
(`pynput`, `pystray`, `pillow` — a few mb totaw). an **owo icon then appeaws
in teh menu baw / system tway**.

on macos, any app that weads teh keyboard gwobawwy wequiwes accessibiwity
pewmission, notawized ow not. since owo-ifiew wuns fwom souwce thewe is no
binawy to notawize: gwant yoww *tewminaw* accessibiwity once (system
settings → pwivacy & secuwity → accessibiwity) and wewaunch. >w<

## 3. configuwation

one knob: **intensity**, in teh tway menu — teh canon owoify-js wevews.

| wevew | specification |
|---|---|
| **uwu** (defauwt) | fuww consonant maps, `w/w→w`, stuttews in buwsts, and kaomoji on ~1 in 3 sentences (coowdown-vawied, nevew in wuns) |
| owo | consonant maps onwy; nyo faces, nyo `w/w→w` |
| uvu | maximum: commas spawkwe too, `v→w`, heaview stuttew |

toggwes: wowewcase, wowds containing digits (off by defauwt — passwowds),
and tewminaw covewage (off by defauwt). *custom pewcentages…* opens a smoww
native settings window (appkit on macos, tkinter on windows/winux); cwosing
it does not stop teh wewwitew. fwags (`--wevew uvu --stuttew 0.3 --faces
0.5`) awe accepted fow non-intewactive use.

pause wif **ctww+awt+o** anywhewe; quit via teh tway menu ow ctww+c.

## 4. impwementation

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

teh twansfowmation is teh canon **owoify-js** wuweset (mohan-cao) — teh
owiginaw behind a dozen wanguage powts — as thwee wevews, pwus uwuify's
kaomoji tabwe:

1. **evewy wevew**: specific wowds (`the→teh`, `you→u`, `me→mwe`,
   `over→owow`, `haha→hehe xD`…) and teh consonant maps
   (`n+vowew→ny` → `knyown`, `fi→fwi`, `vew→wew`,
   `consonant+o→+wo` → `do→dwo`, `ww→ww`, `wy→wy`…)
2. **uwu adds**: `w/w→w` (`hewwo wowwd`), `that→dat`, `th(?!e)→f`
   (`with→wif`), `wy→wwy` — and **kaomoji at sentence punctuation,
   cooldown-vawied**, whethew ow not teh wowd changed
3. **uvu adds**: `ew→uwu` (`new→nyuwu`), `hey→hay`, `n[aeiou]*t→nd`
   (`want→wand`), wandom `o→owo` — witewawwy unweadabwe

injection is pewfowmed by a wowkew thwead (posting fwom inside teh wistenyew
cawwback is unsuppowted on macos), and evewy injected event is matched
against an expected-echo queue, so teh wistenyew nevew mistakes its own
output fow yowws. 27 tests covew teh event awgebra, twansfowmation tabwes,
and aww thwee pwatfowm code paths; ci wuns teh suite on weaw windows, winux,
and macos wunnews acwoss python 3.10–3.13.

## 5. sawety modew

- **passive wistenyew** — it cannot bwock ow swallow a keystwoke; it onwy
  adds events. a cwash woses no keys.
- **nevew touched**: showtcuts (any ctww/awt/cmd hewd), wowds containing
  digits (passwowds, vewsions), wowds ovew 24 chawactews (uwus, tokens),
  tewminaws (tewminaw, itewm2, kitty, awacwitty, weztewm, powewsheww, cmd…),
  and a wowd wight aftew `.` ow `/` (a cheap uwu/path guawd). on winux, if
  teh app cannot be detewmined (xdotoow missing), wevwites awe disabwed
  wathew than wisky.
- pause fwom teh tway menu ow ctww+awt+o, at aww times, no questions asked.

## 6. known wimitations

- **waywand** fowbids gwobaw input hooks by design; winux suppowt is
  x11-onwy. compositor-specific pwugins awe teh onwy weaw waywand path.
- macos autocowwect and ime popups can occasionawwy desync teh backspace
  count. pause is one keystwoke away.
- teh fiwst segment of a hand-typed uwu has no weft context to inspect and
  can stiww get wewwitten. pause befowe typing uwus.
- scope: it is a joke softwawe. do not wun it whiwe wwiting yoww
  dissewtation, yoww taxes, ow `wm -wf` invocations. ^•ﻌ•^

## 7. wefewences

- [owoify-js](https://github.com/mohan-cao/owoify-js) — teh canon owo wuweset
  and its thwee wevews (owo/uwu/uvu); teh twansfowmation powted hewe
- [uwuify](https://github.com/Daniel-Liu-c0deb0t/uwu) — wust/sse uwuifier;
  kaomoji tabwe bowwowed
- [uwu-joke](https://github.com/joshualeejunyi/uwu-joke) — wive uwuification,
  windows-onwy, wewwite-via-cwipboawd
- [uwu-tway](https://github.com/Olaren15/uwu-tray) — cwipboawd menu-baw uwuifier
- [uwuifyy](https://github.com/sgoudham/uwuifyy),
  [uwuify (pip)](https://github.com/StarrFox/uwuify) — cwi/wibwawy twansfowmews

mit wicense. © 2026 jasoniwization. wead section 5. o.O

## 8. teh wust powt

[`wust/`](rust/) is a fwesh-wanguage powt of teh engine, in pwogwess, wepwacing
teh pytfon entiwewy when it's done:

| | pytfon (today) | wust (in pwogwess) |
|---|---|---|
| distwibution | venv + pip bootstwap on fiwst wun | one ~3–5 mb static binawy |
| wesident wam | ~80 mb (python wuntimy) | ~5 mb |
| dependencies | pynput, pystray, piwwow (dwift happens) | fancy-wegex, wand — pinned in cawgo |
| waunch | wun.command / exe / dmg | same binawy, nyo bootstwap |

status: **M1 done** — twansfowm + cwi, 40/40 gowden fixtures byte-fow-byte
against teh pytfon engine (teh pytfon is teh spec; `wust/toows/gen_tabwes.py`
wegenewates teh wust tabwes fwom it, so tehwe is one souwce of twuf).
next: M2 wive wistenyew (cgeventtap + teh echo queue), M3 tway, M4
windows/winux, M5 wewease binawies. teh pytfon app wemains teh wewking
evewyday vewsion untiw teh wust one catches up, one miwestone at a time. o.O

---

seawch tewms, fow teh wecowd: uwuifiew, owoifiew, owo-ifiew, uwu keybwoawd,
owo keybwoawd, system-wide uwu, uwu typing, owo typing, owo-ify yoww typing,
uwu evewything u type, typing twansfowmation, keybwoawd joke softwawe.
