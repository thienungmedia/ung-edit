# B-roll from the internet: find, clear, download, de-mark, reframe

The user's rule: destination footage comes from the internet (YouTube, TikTok, or stock), and it
must have **no logo and no watermark** - and no burned-in subtitles, no channel name, no
presenter's face talking to camera, no on-screen text of someone else.

## 1. Make the shot list (from the transcript)
For every mention (place, activity, hotel, food, show, season/weather, transport, shopping) write a
row in `broll_plan.json`:
```json
{"id":"ski1","said":"trượt tuyết","t0":41.2,"t1":44.0,"need":"skier carving fresh snow, ski lift, wide",
 "queries":["Korea ski resort 4K drone","Yongpyong ski 4K","스키장 4K"], "orient":"any", "mood":"day, bright"}
```
- `t0`/`t1` on the film clock: from the word that names it to the end of the phrase (1.5–4 s).
- Hook needs 5–7 extra shots (the most beautiful ones of that country/season).
- Queries in English + the local language + the place's exact name; add "4K", "drone", "walking
  tour", "cinematic", "no talking". Match the SEASON said in the clip (winter tour → snow, not
  cherry blossoms; "mùa thu" → foliage).

## 2. Search (order of preference)
1. **Royalty-free stock** - Pexels / Pixabay video (free licence, no watermark, no credit needed).
   Search them first in the browser (`pexels.com/search/videos/<q>`, `pixabay.com/videos/search/<q>`);
   their download links are clean MP4s.
Only the user's footage and free-licence stock. Log link and licence of every clip.

## 3. Ask before downloading
Show the user the shortlist (one line per shot: what, source, link, section) and download after they
say ok (downloads are the user's call). Pick 1–2 alternates per shot.

## 4. Download only the section
TikTok "download" (watermarked) format, logs the source.
Install once if missing: `brew install yt-dlp` (ask the user first).

## 5. Check for marks - automatic + by eye (both, every clip)
`python3 scripts/wm_check.py assets/broll/src/<id>.mp4 --sheet work/wm_<id>.jpg`
- `clean` → reframe centred (or wherever the subject is).
- `crop` → a 9:16 window at `crop_x` avoids the static marks; reframe with that x.
- `reject` → static mark in every window, a vertical clip with a mark, or a locked-off shot the test
  can't judge → look at the sheet; if any mark/text is there, drop the clip.
Then READ the sheet image yourself: moving usernames (TikTok), animated logos, end cards, subtitles
that change every second, QR codes, faces of vloggers - the static test misses these. Also scrub the
first and last second (intros/outros carry logos).

## 6. Reframe to the house format
`python3 scripts/reframe.py src.mp4 assets/broll/<id>.mp4 <in> <dur> <crop_x|center> [zoom]` → 1080×1920,
25 fps, no audio, light contrast/sat so it sits with the A-roll. Zoom 1.08–1.15 to push a corner bug of
a vertical clip off the frame ONLY if it is fully gone at that zoom (check the frame); otherwise drop
the clip. Pick the in-point on clean motion (no cut inside a 1.5–4 s piece unless the source cut is
on a beat).

## 7. Quality bar
≥1080 px on the short side after the 9:16 crop (a 1080p landscape source cropped to 9:16 is only
608 px wide - upscaled it looks soft: use it for ≤2 s or prefer 4K / vertical sources). No heavy
compression blocks, no shaky phone footage unless it's the "real trip" feel the line wants.
