# Sound

## SFX (assets/sfx, made for this app, free to use)
| File | peak s | len s | default vol | Use |
| --- | --- | --- | --- | --- |
| whoosh | .162 | .575 | .35 | slides, wipes |
| whoosh-low | .198 | .70 | .35 | bigger cards, exits of a section |
| pop / pop-high / pop-low | .12 / .10 / .133 | .72 / .61 / .80 | .55 | key words, badges, numbers |
| click-soft | .073 | .366 | .9 | checks, lines drawn, labels |
| key-press | .076 | .40 | 1.0 | letters dropping, icons in a row |
| ping | .324 | 1.32 | .45 | a number landing on its unit |
| impact-bass-1 | .073 | 2.12 | .28 (.5 on title) | title slam, a big stamp |
| sparkle | .027 | 1.80 | .2 | shine sweeps, "+1" |
| riser | peaks ≈ 2.5–4.3 s in the file | | .3 | build into the title |
| glitch-3, notification, impact-bass-2 | measure with `python3 scripts/sfx_peaks.py` | | | spare |

Vary between projects: don't use the same whoosh and pop every time.

Timing: `start = visual_time + 0.04 − peak`, so the transient lands on the frame. `sfx_tags()` places
cues on free audio lanes automatically. Riser: `data-media-start="0.5"`, 2.0 s long, ending at the
slam (the file is silent after ~4.4 s - don't use its tail).

Density: one sound per visible action; skip sounds closer than ~0.15 s apart unless they are a
rhythmic run (letters, icons).

## Music
Use the music file the user added. None: `python3 S/engine/scripts/music.py <mood> <seconds> <out.wav>` makes a simple bed (vui, nhe, sang, am). Loop on downbeats with `python3 scripts/bgm_loop.py`; get beat times
with `hf beats <file>`. Volume 0.13 under voice; fade out over the last 2.3 s.

## Loudness
Deliver at −14 LUFS integrated, true peak −1 dBTP (`python3 scripts/finish.py`). Report that audio was
measured, not listened to.
