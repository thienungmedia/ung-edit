# Travel consultation short ("check tour")

Talk to the user in Vietnamese. This direction = the shared engine and house rules +
a travel format + internet b-roll sourcing. Read
`$TH/references/rules.md` (its rules apply here: nothing before its word, no bottom subtitles, VN fonts,
data graphic for every number, varied motion, don't cover faces, SFX on every action). Then read

Engine: HyperFrames - load `/hyperframes` (and `/media-use` for music). CLI:
`hf`.
`TH=S/engine`, `TD=S/styles/travel`.

## Inputs (ask only for what's missing)
- **Consultation footage**: raw camera clips (1–2 angles) or a Premiere rough cut. The asker is off
  camera; their voice is on the consultant's mic and/or a **separate recording** (phone/lav) - ask.
- Destination + season, tour name, days/nights, price, airline, hotel class, gifts - only what's
  said or given; never invent a number, a hotel class or an inclusion.
- Agency name, logo file (if they want it shown), hotline / address for the CTA.
- Optional: the script / talking points (its spelling beats whisper's).
- Text style preset as in talkinghead (`deep` / `shadow` / `difference`, ask once; default `deep`).
  ALL text uses the talkinghead design; the reference reels only teach WHEN/WHAT text appears.

Paths such as `references/…`, `scripts/…`, `templates/…` below are inside `$TD` unless they start with `$TH`.

## Two stages (the user's workflow)
Raw footage: stop after the picture edit and hand over a Premiere-importable timeline (FCP7 XML / .prproj) that points at the original files, with no
grade, text, SFX or music. The user grades and sends the export back; then do steps 9-13 on it. They may also grade in our own timeline (`timeline/GUIDE.md`).

## Pipeline
1. **Brief** - say the plan in 3–4 lines (destination, length target 1:30–3:00, sources). Learn the
   format from `references/format.md` (structure, captions, rhythm).
2. **Survey + sync.** Probe clips (`$TH/references/raw.md` step 1; delog S-Log3 with its LUT).
   Separate asker recording → `python3 scripts/sync_asker.py <cam clip> <asker file> work/` per camera clip
   (prints offset + match score; < 0.15 → check by ear).
3. **Transcribe + who speaks.** Transcribe the camera audio (whisper medium, vi - `python3 $TH/scripts/prep.py` does it for a single file). `python3 scripts/speakers.py transcript.json cam.wav [asker_aligned.wav]`
   → `turns.json` with Q (asker) / A (consultant) turns. Without an asker track the split is a guess:
   read it and fix by hand.
4. **Edit the conversation.** Keep: greeting, each question and its answer, cut ums, repeats,
   long pauses, off-topic chat, takes where the consultant reads notes/looks away (voice-off rule).
   Order Q&A by the format's topic flow when the content allows. Write `plan.json` (`aroll` list) and
   run `python3 scripts/assemble.py plan.json work/rough.mp4` (pass 1, no b-roll) → re-transcribe it with
   `python3 $TH/scripts/prep.py work/rough.mp4 <project>` - that transcript is the film clock from now on.
   If the user sent a finished rough cut, skip to step 5 with it.
5. **B-roll plan.** From the transcript list every mention (place, activity, hotel, food, show,
   shopping, transport, weather/season) + 5–7 hook shots → `broll_plan.json` (`references/broll.md` §1).
6. **Source b-roll**: the user's own footage first. Something missing: list the shots needed and ask the user to add them, or use free-licence stock (Pexels, Pixabay, Wikimedia) and log link + licence in `broll_sources.csv`. Never take clips from YouTube, TikTok or another creator.
7. **Clear marks.** Every clip: `python3 scripts/wm_check.py <clip> --sheet …` AND look at the sheet. Logo,
   watermark, channel bug, username, subtitles, QR, a vlogger's face → crop it out by reframing or
   drop the clip. Never blur/delogo someone's mark. `python3 scripts/reframe.py` → 1080×1920 25 fps proxies.
8. **Picture edit pass 2.** Add the `broll` list to `plan.json` (film-clock ranges from the
   transcript: from the word that names the place to the end of the phrase, 1.5–4 s each; hook
   montage over the first 5–7 s) and re-run `assemble.py` → `rough.mp4`, then `python3 $TH/scripts/prep.py`
   again on it (same clock: transcript unchanged, new proxy).
9. **Beat sheet + build.** Copy `$TH/templates/build_flat_example.py`, paste
   `templates/travel_components.py` (TRAVEL_CSS + `caption`, `place`, `title_stack`, `check_tour`,
   `price_card`, `stars`, `tick_list`, `flight`, `money_rain`) and lay out:
   hook title → agency + CHECK TOUR stamp → per Q&A: `question` pill on the asker's words, `answer`
   (l1 + key) on key phrases - text on every 2nd–3rd sentence, not every one (format.md rhythm), place captions on b-roll, data graphic for every number → CTA card
   (talkinghead CTA). Punch-ins / emphasis zooms on the consultant (talkinghead motion.md), none on
   b-roll that already moves. SFX per action (talkinghead sound.md): whoosh on b-roll cuts in the hook,
   pop on question pills, key-press per star, ping on prices, impact + riser on the title.
10. **Check + look.** `hf check --json`; `hf snapshot` at every caption entry and every b-roll cut;
    read the sheets: text readable on snow/night/purple (auto tone picks the shadow), nothing on faces, **no foreign logo or
    text anywhere in any frame** (scan the b-roll frames once more at full size).
11. **Music** (upbeat travel / k-pop-ish light bed, ~0.12 under voice) → `python3 $TH/scripts/bgm_loop.py`.
12. **Render** `python3 $TH/scripts/finish.py <project> <name> "<Movies/Ung Edit/… - CHECK TOUR.mp4>"`.
13. **Report** in Vietnamese: structure + timestamps, which b-roll came from where (stock / YouTube /
    TikTok, with links from `broll_sources.csv` - the user decides on rights/credits), what you
    measured vs looked at. Ask for feedback by timestamp.

## Non-negotiables
- **No logo / watermark / burned-in text from anyone else** in the final video - checked by script
  and by eye on every b-roll clip.
- B-roll shows exactly what is said, in the right season; it never covers a question being asked
  on camera if the reaction matters, and never runs longer than the phrase (+0.3 s).
- Design = talkinghead (fonts, blue keys, glass/pill cards, presets, auto tone) unless the client gives a text spec (fonts/colours) - then the client spec wins for that video. Never the reference
  reels' white/yellow condensed captions.
- Text on its spoken words; question pills only on the asker's own words.
- Numbers (price, days, hotel stars, flight times, "4–5 triệu") only if spoken/given, each with a graphic.
- The asker stays off camera (hands, brochure only), unless the user says otherwise.


## Files
| Need | Where |
| --- | --- |
| Corrections so far (read first) | `references/rules.md` (+ talkinghead's) |
| Format + caption rhythm learned from the reference reels | `references/format.md` |
| Finding / clearing / reframing internet b-roll | `references/broll.md` |
| Travel graphics in talkinghead design (answer, question, place, title, price, stars, lists, flight, CHECK TOUR, money rain) | `templates/travel_components.py` |
| Sync asker recording / Q-A speaker turns | `python3 scripts/sync_asker.py`, `python3 scripts/speakers.py` |
| Rough cut with b-roll (two passes) | `python3 scripts/assemble.py` |
| Watermark check / 9:16 reframe | `python3 scripts/wm_check.py`, `reframe.py` |
| Prep, build template, SFX, music, finish | `S/engine/` |
