# Motion

All helpers live in `helpers(start)` in the template; times passed to them are absolute film seconds.

| Helper | Move | Use for |
| --- | --- | --- |
| `POP(s,t,{y,s,d,e})` | fade + rise + scale, back ease | opening hook only (first ~7 s) |
| `IN(s,t,{x,y,s,r,d,e})` | slide from an offset, power4.out | cards, chips, list items - alternate sides |
| `OUT(s,t,{x,y,d})` | slide away, power3.in | every exit; vary direction |
| `WIPE(s,t,d)` | clip-path reveal left→right | key words after the hook |
| `RISE(s,t,d)` | rise out of its own baseline | small lines, labels, names |
| `STAMP(s,t,r)` | scale 2.2→1 with a tilt | badges, buttons, checks |
| `DROP(s,t,stagger)` | letters fall with bounce | acronyms, a country/brand word |
| `GROW(s,t,d)` | scaleX 0→1 | bars, underlines, strikes |
| `COUNT(sel,to,t,d)` | number count-up | every spoken number |
| `DRAW(sel,t,d)` | SVG stroke draw | gauges, checks, lines, waves |

Rules
- Use `fromTo` with `immediateRender:false` for later tweens on the same element.
- Never animate `filter` with blur on an element that carries a drop-shadow (it replaces it).
- A text element hidden at start gets `class="h"` (opacity 0, visibility hidden); helpers reveal it.
- Hold: at least 0.5 s + 0.3 s per word before an exit (the `check` line_unread warning).
- Consecutive beats should not share the same entry move or side.

## Camera punch-ins
The root wraps the video in `#cam` (transform-origin 50% 45%). `PUNCH = [(t, scale, reset_t)]`:
scale 1.06–1.07 over 0.35 s on a big beat (title, a key number, a stamp), reset with `tl.set` at
the next cut (cut time − MEDIA_START). About one punch every 5–8 s; never two in one shot.

## Emphasis zooms
Zoom the footage (`#cam`) on emphasised lines so the clip feels alive. Pick by the line's energy:
| Move | How | Use for |
| --- | --- | --- |
| Snap in | scale 1 → 1.12–1.18 in 0.18 s, `expo.out`, hold, reset on the next cut | a punchline word, a big number, "VÔ LÝ?" |
| Slow push | scale 1 → 1.06 over the whole sentence, `none`/`sine.inOut` | a calm claim, building tension |
| Snap out | start at 1.15, drop to 1 in 0.3 s, `power3.out` | a reveal ("nhưng…", "thực ra…"), turning point |
| Double hit | 1 → 1.08 → 1.14 on two stressed words | lists of two strong words |
| Zoom-out wobble | 1.1 → 1 with 1–2° rotation settling | comedic or surprising beat |
Rules: anchor to the stressed word's start like text; no zoom in the middle of b-roll motion that
already moves fast; at most one zoom move per sentence, and alternate kinds; set the origin
(`transformOrigin`) to the face or the product so the zoom pushes toward what matters; reset with
`tl.set` on a cut so no jump shows. On talking-head shots shot in 4K the crop stays sharp up to ~1.2.
