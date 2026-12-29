# Mode: from raw footage (user sends a folder of camera clips + the script)


1. **Survey.** Probe every clip (codec, size, fps, rotation tag, colour tags). Sony clips: HEVC 4:2:2
   10-bit, 59.94 fps, vertical via rotation=90, no colour tag = S-Log3/S-Gamut3.Cine. DJI: Rec.709 tag,
   already normal. Landscape clips get a centre 9:16 crop. Make a labelled contact sheet (two frames
   per clip) with an ffmpeg hstack/vstack graph (the glob+tile path breaks on mixed sizes).
2. **Delog.** `engine/raw/slog3_lut.py out.cube [ev] [sat]` builds a 33³ LUT: S-Log3 decode → S-Gamut3.Cine
   to Rec.709 matrix → soft filmic shoulder → gamma 2.4. Apply as `format=rgb48le,lut3d=…` after
   scaling. Then make graded 1080×1920 25 fps proxies of every clip (slow: 4K HEVC 422
   decodes in software; run it in the background).
3. **Find the voice.** The presenter's lav voice is on many clips, including b-roll shot while she
   talks. Transcribe all clip audio joined with 1.5 s gaps, then per clip; whisper hallucinates on
   wind/silence ("Hãy subscribe cho kênh…", "Cảm ơn các bạn đã theo dõi") - ignore those. Word times
   at a clip's start are unreliable; take in/out points from `silencedetect` / 0.1 s RMS instead.
4. **Voice edit.** Make a cut list: (clip, speech_in, speech_out) in script order, 0.12 s handles,
   20 ms crossfades. Prefer the take where the presenter is on camera; split a sentence across two
   takes at a breath. A take where she reads her phone or looks away is voice-off: use its audio,
   cover its picture with b-roll (lesson). Transcribe the joined voice - that transcript drives everything after.
5. **Picture edit.** Make a second list for the picture: A-roll follows the voice segments; b-roll replaces the
   picture over timeline ranges chosen from the transcript (one shot per phrase that names what it
   shows), frame-rounded. A 1.4 s tail holds the last shot for the CTA button.
6. **Finish** with the normal pipeline (prep → build → check → snapshot → finish). 