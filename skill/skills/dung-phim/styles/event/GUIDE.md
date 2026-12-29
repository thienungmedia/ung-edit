# Sự kiện (event)

Numbers are measured, not taste.
Type and colours stay house style. The user has not yet reviewed an edit made with this guide: say so in one line with the first one.

## Ask for (only what is missing)
Event name, date, place, organiser, logo; who must be seen (names and titles spelled by them); length and frame (16:9 is what they deliver most for events, 9:16 for social);
music or mood; live sound to keep (speech, drum, countdown).

## Rhythm (shot length in seconds: lower quarter / middle / upper quarter)
| Film | Shots | Slow motion |
| --- | --- | --- |
| Opening / recap | 1.3 / 1.6-1.7 / 2.2 | 2-10 % of shots at 50 % |
| Gala, party, team building, sport | 1.3 / 1.7-1.9 / 2.2-2.6 | same |
| Ground-breaking, corporate, factory | 1.6 / 2.0 / 2.6 | drone shots longer |
| Wedding (for comparison) | 1.6 / 2.0-2.5 / 3+ | 15-40 % at 50 % |
- Straight cuts nearly everywhere. A 1 s dissolve only opens and closes; 0-3 zoom blurs or light leaks per film, at a change of chapter.
- Cuts on the music were only slightly more frequent than chance in the finished films: so put the BIG moments (ribbon, confetti, drum hit, logo) on a strong beat and let the shot's own action decide the other cuts.
- Never two shots of the same size and subject in a row: wide → medium → detail → face.

## Order
1. **Opening 3-8 s**: building or gate from outside, drone or sunrise, logo / name title.
2. **Before**: decoration, flowers, lion heads, empty hall, name cards.
3. **Arrivals**: staff wave, guests come in, handshakes, check-in, badge.
4. **Photos** at the backdrop, laughing groups.
5. **Programme**: wide stage → MC → performance → audience faces; lion dance on the drum; speech (2-3 shots, keep one sentence only if it is good); gifts, certificates.
6. **Peak**: ribbon, button or ground-breaking + confetti, from 2-3 angles, slow motion once, music at its top.
7. **After**: toasts, tour of the place, singing, hugs.
8. **Close**: whole team in front of the building or stage, wide shot, logo + slogan card, 1 s dissolve to black.
A gala starts with the logo on black, then the stage; a corporate film adds interviews with name bars and longer shots.

## Do
1. Make small graded copies first (`engine/raw/event_scan.py <folder> <work>`): one line per clip (length, shake, brightness, sharpness) + contact sheets. LOOK at the sheets and give each clip a chapter and a mark. Clips that do not open are listed: tell the user, never skip them silently.
2. S-Log3 footage: `engine/raw/slog3_lut.py`, or the user's own LUT on their Mac (`1_SGamut3CineSLog3_To_LC-709.cube` in most of their projects); drone D-Log has its own. Deliver 25 fps; 50/60 fps files give clean slow motion at 50 % / 41.7 %.
3. For every clip choose the thumbnail on the sheet you actually like and cut around it (`"w": 0-2` in the cut list). The scanner only finds steady windows; steady is not the same as good (a steady window can be the second after people walked out). 1.3-2.5 s, action in the middle, no closed eyes, no one eating.
4. Music first, then `engine/raw/event_cut.py` with the cut list. Titles: `engine/references/titles.md`, at most name + place, 2-4 chapter words, end card.
5. Sound: music leads at -14 LUFS; live sound under it at the lion dance, countdown, applause; a riser before the peak, one impact on it. Not a whoosh on every cut.
6. An old Premiere project can be read for its exact cuts: `engine/raw/read_premiere.py <file.prproj>`.

## Never
A title over the team's or a guest's faces (closing group shot: small, in an empty corner, or on a card after it). A readable serial number, account, ID, phone or plate of a customer: use another shot. Invented names or titles; an unflattering frame of a guest; an empty chair row after the event started; footage from another day passed off as the event.
