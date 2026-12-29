# Depth look (default)

The presenter is cut out; big words, photos, ribbons and light arcs live behind and around them, and one virtual camera moves through it all.

## Steps
1. `python3 engine/scripts/prep.py` as usual, read the word times, look at a contact sheet.
2. `python3 engine/depth/matte.py <project> [--seg a-b ...]` - free local cut-out (HyperFrames `remove-background`, about 4 s per second of film).
   Writes `matte_<n>.webm`, `matte.json`, `head.json`. For long clips cut out only the stretches that have words behind the person.
   HeyGen matting costs credits: ask first.
3. Copy `engine/templates/build_depth_example.py`, change times and words, run it on the project, then check + snapshot + look.
4. `python3 engine/scripts/finish.py`. Hand editing: the timeline (`timeline/GUIDE.md`) (every block is separate there).

## Blocks (`engine/depth/film.py`, class `Film`)
`title` small line + big italic serif word behind the head · `ring_word` words on a 3D ring · `arc` light arc · `ribbon` glass ribbon round the body ·
`orbit` photos circling the person · `search` / `toggle` UI · `rise` line going up · `html` anything else · `camera` keys `(t, z, x, y, ease)` · `sfx`.
Back to front: video, fx, photo, text, text3d, matte (person), ui, photo-front, fx-front, text-front.

## Rules
- One main highlight per sentence. The camera eases in and out; never shakes. All house rules stay: nothing before its word is spoken, every number gets a graphic, no Montserrat.
- Nothing in front of the face: the ribbon's front half stays below the chest (y > 1235), UI starts around y 1270 and stays above TikTok's bottom zone.
- Tuck the big word a little behind the top of the head, keep it readable; move or shrink it when it lands on a busy sign or car glass.
- Close-ups (head fills the frame): smaller camera moves, no orbit; words beside or above the head.
- Colour: grade the picture and the cut-out together or the person stops matching. The timeline does this through the `take` group.
- The cut-out may keep an object touching the person (a mirror, a wheel): look at the frames.
- Snapshots do not show motion: also tile consecutive frames of the render around a fast move.

## Before / after clip for posting (`engine/depth/timeline_video.py`)
Same layout as the user's demo: comment card, TRƯỚC (b/w raw) and SAU (finished) together, one row per kind of layer, one row for the sound, free space at the bottom for the app's buttons.
User asked for it on to post on Facebook; about 10 s works. Ask for the comment text or use the default.
