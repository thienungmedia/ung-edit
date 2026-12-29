# Text styles (the user picks per video)

Set `TEXT_STYLE` at the top of the build script. If the user hasn't said which, ask once at the
brief ("chữ kiểu bóng tối, xanh đậm, hay blend difference?"); default `deep`.

| TEXT_STYLE | Look | Best on | Watch out |
| --- | --- | --- | --- |
| `deep` | deeper blue key (#2F7BFF → #1450E0 → #0A36A8) + navy shadow: a sharp 3 px drop and a soft 26 px spread | white/grey showrooms, bright walls - strongest pop | none known |
| `shadow` | original brighter blue (#4F97FF → #1A5CF2 → #0B3FC4) + the same navy shadow | when the user wants a lighter, airier blue | slightly less contrast on white |
| `difference` | white type in `mix-blend-mode: difference`: black on white walls, white on dark interiors, inverted colour over colour (blue LED → orange) | editorial / fashion feel, mixed bright-dark footage | over busy or half-bright areas the letters go patchy (two-tone); blue elements turn orange; graphics inside the wrapper invert too |

How it works
- Tokens `__SH_L1__`, `__SH_KEY__`, `__KEY_GRAD__`, `__TEXT_EXTRA__` in the template are replaced
  from `TEXT_PRESETS` when each scene file is written. Write new inline text styles with these tokens
  instead of literal shadows, so the preset reaches them.
- `difference` applies only to wrappers with class `kt` (kinetic text on the footage). Never put
  `kt` on glass cards, pills or CTA cards - they would invert.
- For blending to see the video, nothing between the text and the footage may form an isolated
  stacking context: scene hosts carry no `z-index`, `#cam` is `z-index:0`. A wrapper's own opacity
  tween is fine (the wrapper blends as a group).
- Dark-shot overrides (`.dark .l1`, `.dark .key`) keep their black shadow in `deep`/`shadow`.

Never go back to the old white glow on bright backgrounds: white on white gives no separation
.

## Auto tone per text block ()
The build measures the footage behind every kinetic-text wrapper (`kt`) at the moment it appears
(mean luma of the 880 px wide band at its `top`, sampled 0.25 s and 0.6 s after entry):
- luma ≥ `TONE_THRESHOLD` (0.42) → `tone-light`: the preset's dark navy shadow.
- luma < 0.42 → `tone-dark`: navy text with a WHITE shadow (sharp 2-3 px + soft 16-22 px).
The build prints `tones: {id: (time, luma, tone)}` - read it, and snapshot every `tone-dark` block.
Limits: the tone is chosen at entry; if a cut under the text changes the background a lot, split
the text or move its exit to the cut. Wrappers whose tweens use a literal time (not `L()`/helper)
may be measured late or skipped - they keep the preset. `!important` in the tone-dark rules overrides
GSAP filter tweens (e.g. a blur-in), so avoid blur entries on dark backgrounds.
Manual override: put `tone-dark` / `tone-light` in the wrapper's class and set `AUTO_TONE = False`
for that video.
