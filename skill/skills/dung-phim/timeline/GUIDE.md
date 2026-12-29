# Timeline ("Ưng Edit"): hand-editing in a Premiere-like timeline

Talk to the user in Vietnamese. This is the user's own manual-edit surface. It replaces HyperFrames Studio
for them. Open it only when they ask to edit by hand. Read what they changed afterwards, then render.

## Open it
1. **Find the project.** Use the HyperFrames project of the current video (folder with `index.html`).
   If there are several, ask which one.
2. **Make it editable, if needed.** (Depth projects made with `engine/depth/film.py` already are.) If the project is the one-block render layout (one `<video>`
   for the whole film, one `gfx` composition with every text), the user can only drag that whole
   block. Rebuild it first as an editable timeline:
   - Split the video per shot, make each text its own sub-composition with its own sound.
   - Put every root clip as a direct child of `#root`, with no `#cam` wrapper, so z-index works.
   - Put camera punch-ins on `.shot`.
   - Work on a copy (`projN+1`), never on the delivered project.
3. **Start the editor in the background** (`run_in_background`):
   `python3 S/timeline/scripts/timeline_server.py <project> [--port 4100]`
   - It starts `hyperframes play` for the Program monitor on the next free port.
   - It prints `{"url": …, "pid": …}` and opens the URL in the user's default browser.
     Pass `--no-open` to skip that.
   - The in-app browser pane also works, for checking it yourself.
4. **Give the user the URL and the main shortcuts** (list below). Say that the file saves itself.

## What the user can do (all saved straight into `<project>/index.html`)
- **Tracks.**
  - V1 is the bottom layer. Each higher V track is drawn on top: the editor writes `z-index` = track number.
  - A1 is the sound inside the video clips. It is linked and moves with its video.
  - A2 and up are music and SFX.
  - A new empty track is always offered above the top V track and below the last A track.
- **Moving and trimming.**
  - Drag a clip to move it, across tracks of the same kind.
  - Dropping a clip on top of another overwrites it, as in Premiere.
  - Drag an edge to trim. Selection-tool trims stop at the neighbouring clip.
  - Snap (S) catches clip edges and the playhead. Hold Alt while dragging to ignore snap.
- **Tools.**
  - V = Selection.
  - B = Ripple Edit: a trim pulls or pushes everything after it.
  - C = Razor: cuts video and audio. Shift-click cuts every track.
  - ⌘K cuts at the playhead.
  - Q / W ripple-trim the head or tail of a clip to the playhead.
- **Deleting.**
  - Delete lifts the clip.
  - Shift+Delete is a ripple delete.
  - Click an empty gap, then press Delete: the gap closes and everything after it moves back.
- **Effect Controls.** For the selected clip: name, start, duration, source in-point (timecode or
  seconds), and Level in dB for audio and for video with sound.
  - **Motion / Opacity keyframes** (every visual clip, text blocks too): Position (px of the
    1080×1920 frame, centre = 540, 960), Scale %, Rotation °, Opacity %. ⏱ turns keyframes on; with
    it on, changing a value where the playhead is adds or updates a keyframe. ◆ adds/removes, ◀ ▶
    jump, drag a diamond to move it, Alt-click deletes, "mượt" = ease in/out. The blue labels scrub
    (Shift ×10). A white dot on the monitor drags Position. Changes show live in the monitor (pushed
    into the running player, no reload).
    Stored as `data-tn-fx` JSON on the element (times relative to the clip start); the server inlines
    `<script id="tn-fx-runtime">` that adds the GSAP tweens to `__timelines.main` at load.
    They override the build's own `.shot` punch-in on the same property.
  - **Colour** (video clips): LUT (from `<project>/luts` + the skill's `luts/`, upload `.cube`),
    LUT intensity, Temperature, Tint, Exposure, Contrast, Highlights, Shadows, Whites, Blacks,
    Saturation, Vibrance. While dragging, the monitor shows the exact graded frame (ffmpeg still).
    On save the server bakes the clip with ffmpeg (±2 s handles) into `assets/graded/<id>-<hash>.mp4`
    and points `src` there; the original is kept in `data-tn-src` / `data-tn-ms`. Resetting the
    colour puts the original back. ⌘C / ⌥⌘V (or right-click) copy a clip's effects and paste them,
    or only the colour, onto many clips.
- **Unlink** (button in Effect Controls, right-click, ⌘L): the video's sound becomes its own
  `<audio>` clip on a free A track and the video is muted, so picture and sound move separately.
  "Liên kết lại" joins them back while they still line up. Undo restores it.
- **Text / effect blocks** (sub-compositions):
  - Trim the end and the exit animation still plays at the clip's new end.
  - Trim the head and the text comes in later.
  - A block cannot be razor-cut.
- **Other keys.**
  - ⌘Z / ⇧⌘Z undo and redo. Undoing a delete restores the element from the backups.
  - Space / K / L play and stop.
  - ← / → step one frame; Shift steps 5 frames.
  - ↑ / ↓ jump to the previous or next edit point.
  - = / − / \ zoom in, zoom out, fit.
- **Saving and preview.**
  - Saving is silent, 1.2 s after the last change and never while the mouse is down; ⌘S saves at once.
  - Every save keeps a backup in `<project>/.ung-timeline/backups/`.
  - The monitor does not flash or reload in front of the user: a new player loads hidden and is
    swapped in when ready (only after timing / colour / unlink changes; Motion goes live). The badge
    says if the preview lags. Nothing reloads during playback.
  - Every save carries the file's revision; if the file changed elsewhere (Claude edited it) the save
    is refused and a red bar asks to reload, so an old tab never overwrites newer work.
- **Preview proxies (no black flash at cuts).** The HyperFrames player defers any media file over
  32 MB until the frame its clip starts, so every cut on a big source flashed black on first playback.
  The server makes light proxies (540p, GOP 12, < 30 MB; audio → AAC) of every source over 30 MB in
  `<project>/.ung-timeline/cache/preview/` (≈10 s for 3 min, cached) and serves them for
  `/composition/<src>` with Range + browser caching. Only the monitor uses them; thumbnails,
  colour stills, bakes and exports read the originals. Measured: 0 stalled frames over 39 cuts.
- **Export.** "Xuất video": saves, runs `hyperframes render --fps 25 --quality delivery`, then
  loudnorm −14 LUFS / −1 dBTP into `~/Movies/Ung Edit/<name>.mp4` (never overwrites: adds " (2)").
  Progress on the button, "Mở thư mục" reveals the file. Env `TN_EXPORT_DIR` changes the folder
  (use it for test exports).

## Screen
- Left: "Các lớp" (what is on screen and when, click to jump) and "Hiệu ứng" (opens by itself when a clip is selected). Middle: "Clip gốc", the untouched
  clip in b/w at the same moment. Right: "Thành phẩm". Below: one colour per kind of layer.
- Layer kind = `data-tn-layer` on the root clip (text3d, text, ui, photo, fx, matte, video, voice, music, sfx, *-front); guessed when missing.
- **CAMERA row** (only if the page has `<script id="tn-cam">`): drag ◆, ＋ or double-click adds, click edits in / out, aim, easing; Alt-click deletes. Live, undoable, saved.
- **Groups** (`data-tn-group`): picture + cut-out + voice, or the front and back half of a ribbon, move / trim / cut / delete / grade together. Right-click → "Tách nhóm" splits them.
- Colour on a cut-out keeps its transparency (VP9 alpha `.webm` bake).
- If npm cannot deliver HyperFrames (offline, or a release that is not up yet), preview and export use the copy already installed.

## After the user says they're done
1. Stop the server: `kill <pid>`. It also stops its player.
2. Diff the clips against the last version you built. Use the backups folder; the oldest backup of
   the session is your build. Tell the user in Vietnamese what moved, what was cut and how long it
   is now.
3. Run `hf check --json`, take `hf snapshot` at the changed spots, then render. Use the normal
   finish of the parent skill: music is already inside the timeline, and the final loudness is
   −14 LUFS / −1 dBTP.
4. If you rebuild the project from a `build.py` later, the user's hand edits are overwritten. Either
   carry them into the beat sheet, or keep editing the hand-edited `index.html`. Say which you did.

## Files
| Need | Where |
| --- | --- |
| Server: reads/writes root clips, proxies the HyperFrames player, thumbnails, waveforms | `python3 scripts/timeline_server.py` |
| UI (studio look, tools, shortcuts) | `ui/index.html`, `ui/app.js`, `ui/app.css` |
| LUT library shared by all projects (uploads land here too) | `luts/` |

## Limits (tell the user when they matter)
- The editor touches only root clips of `index.html`. What is inside a text block (wording, colour,
  position) is changed by asking Claude, not in the editor.
- No transitions. No keyframes on colour (one grade per clip; cut the clip to grade parts apart).
- Colour applies to video clips only (text blocks / images: no).
- The colour bake re-encodes (CRF 14): a few seconds per clip on save, shown in the save badge.
- Camera punch-ins on `.shot` run at fixed times. They don't follow a shot that is moved; set
  Scale keyframes in the editor instead.
- After the editor: if Claude rebuilds from `build.py`, `data-tn-fx` (keyframes + colour) is lost
  unless carried over. Prefer editing the hand-edited `index.html`.

## Snap guides on the monitor
Dragging the Position handle snaps the clip's visible content centre (text, pills, cards measured in the player) to the frame centre lines, its left/right edges to 60 px side margins, and the anchor to the centre. Magenta guides show while snapped; hold ⌘ to drag freely, Shift locks the axis. The box is measured from what is visible at the playhead when the drag starts.
