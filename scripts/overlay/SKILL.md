---
name: dung-phim
description: Ưng Edit's video-editing skill (Vietnamese shorts, HyperFrames). Use for every request that makes or changes the video in this folder.
---
# Dựng phim (Ưng Edit)
Talk to the user in Vietnamese. `S` = this skill's folder (given in the session instructions). Paths below are relative to it.

| Direction | Read |
| --- | --- |
| Người nói (talking head) | `styles/talkinghead/GUIDE.md` |
| Du lịch (travel, check tour) | `styles/travel/GUIDE.md` |
| Bất động sản (map, lot, tower, apartment) | `styles/bds/GUIDE.md` |
| Sự kiện | `styles/event/GUIDE.md` |
| Cưới | `styles/event/GUIDE.md` + `styles/event/cuoi.md` |
| Motion logo 2D / 3D | `styles/logo/GUIDE.md` |
| Thể loại tự ghi | the closest one above, bent to what the user wrote |

1. Read `engine/references/rules.md` first, then the direction. The user's own learned rules (session instructions) outrank both.
2. Load the bundled `hyperframes` skill for the render contract. The CLI is `hf <command>`.
3. A template chosen by the user is a style contract: read its `index.html` in the templates folder and keep its type, colours, moves and rhythm; replace the words.
4. Work on the `work/` project. Finish with `hf check --json`, `hf snapshot` at every entry, look at the pictures, fix. The app renders; do not render the final film.
5. Hand edits come from the timeline (`timeline/GUIDE.md`): `data-tn-fx`, moved clips. Edit the current `index.html`; never rebuild over them.

Shared engine: `engine/references/` (style, motion, titles, text-styles, sound, depth, raw), `engine/scripts/` (prep, transcribe, words, bgm_loop, loudness), `engine/depth/`, `engine/text/`, `engine/map/`, `engine/raw/`, `engine/templates/`.
