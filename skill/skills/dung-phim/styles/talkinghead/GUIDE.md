# Talking head

A person talks to camera (product, review, sales). The user usually rough-cuts in Premiere and hands over an exported 9:16 clip; the job is the
finishing layer: words that land as they are spoken, a graphic for every number, sound design, music, CTA. The output is a new MP4.
A folder of raw camera clips instead: `engine/references/raw.md` first, then the pipeline below.
Paths are relative to the skill folder.

**Default look: `depth`** (presenter cut out, words / photos / ribbons behind and around them, a virtual camera). Read
`engine/references/depth.md`; it replaces steps 3-4 below. Use the flat look (`engine/references/text-styles.md`: deep / shadow / difference) when the
user says "kiểu cũ" or the cut-out is not usable.

## Pipeline

1. **Brief.** Ask only what you can't get from the clip: the script (the user often pastes it - its
   spelling beats whisper's), product/brand name, and CTA details (dealer name, address, hotline).
   Never invent specs, prices or contact info; a number only goes on screen if it is spoken or given.
2. **Prep.** `python3 engine/scripts/prep.py "<source.mp4>" <project_dir>` - scaffolds the project, makes a 1080×1920
   proxy (`assets/video/main.mp4`, no audio), extracts `assets/audio/voice.wav`, copies the fonts and
   SFX, prints the shot cuts, whether frame 0 is black, and the transcript as `word@time` lines.
   Look at a contact sheet of the source (ffmpeg `tile`) to learn where the face, the car/product and
   the empty space are in each shot.
3. **Beat sheet.** (Hybrid: first mark the map segments - stretches where the voice talks about the
   location or amenities - and their cues, write `map.json`, run `engine/map/mapscene.mjs` and start
   `engine/map/bake.mjs` in the background; see `styles/bds/map.md`.) Split the voice into scenes at the shot cuts / ideas. For each beat pick: the key
   word(s), the graphic (kinetic word, chip, card, gauge, bar chart, checklist, icon row), its anchor
   word time, its placement (empty area of that shot), its entry move and exit move, and its sound.
   See `engine/references/style.md` for the look and `engine/references/motion.md` for the moves.
   Pick the text style (`deep` / `shadow` / `difference`) - `engine/references/text-styles.md`. The shadow
   colour is chosen per text block from the background (auto tone): bright → dark shadow, dark → white.
4. **Build.** Copy `engine/templates/build_flat_example.py` into the scratchpad, set `TEXT_STYLE`, keep its FONTS / BASE_CSS /
   `helpers()` / `sfx_tags()` / writer, and rewrite `DUR`, `MEDIA_START`, `scenes`, `PUNCH`, `CUES`.
   Times in scene JS are ABSOLUTE film seconds (`L(t)` converts). Run `python3 build.py <project>`.
5. **Check and look.** `hf check --json`, fix errors; weigh `line_unread` (hold longer) and safe-zone
   warnings. Then `hf snapshot --at <every entry moment + a bit> --no-end -o <dir>` and read the
   contact sheets: nothing covers a face or the hero object, nothing is cut off, every word is on
   screen only after it is spoken.
6. **Music.** `hf media-use resolve --type bgm --intent "<mood>" --project . --provider heygen`
   (signed in → free catalog). Loop it on bars with `python3 engine/scripts/bgm_loop.py`, volume ≈ 0.13 under voice.
7. **Render and deliver.** `python3 engine/scripts/finish.py <project> <name> "<Movies/Ung Edit/... - EDIT.mp4>"`
   renders at 25 fps, normalises to −14 LUFS / −1.5 dBTP and prints the measured loudness. Keep
   earlier deliveries; give new versions a new name (`EDIT v2.mp4`).
   Optional, only when the user asks for a clip that shows the timeline ("clip timeline", "clip trước sau"):
8. **Report** in Vietnamese: what was added per section, the file path, and what you only measured
   (audio) versus actually looked at (frames). Ask for feedback by timestamp.

## Non-negotiables (from the user)

- **Nothing appears before its word is spoken.** Anchor every element to the `start` of its word
  (tolerance +0 to +0.1 s). A card's label can come first only if that label is spoken first.
- **No bottom subtitles.** Kinetic key words and cards only.
- **Vietnamese-capable fonts only.** Bundled: Be Vietnam Pro (body/keys), Playfair Display Italic
  (serif accents), Anton (numbers). Inter is liked. Montserrat is banned (overused).
- **Every number or spec gets a data graphic** (count-up, gauge, bar compare, battery fill, badge).
- **Variety, no blinking.** After the opening, don't reuse blur-fade pops; rotate slides
  left/right/up/down, wipes, rises, drops, stamps, grows. Exits slide away too.
- **Don't cover the action.** Cards sit in empty space and away from faces and moving subjects;
  hold each card until its sentence ends, then leave before the next idea's graphic arrives.
- **The product title moment is the peak:** riser into an impact on the name slam, a shine sweep,
  a camera punch-in.

## More
Look `engine/references/style.md` · moves `engine/references/motion.md` · sound `engine/references/sound.md` · full flat example
`engine/templates/build_flat_example.py` · depth example `engine/templates/build_depth_example.py`.
