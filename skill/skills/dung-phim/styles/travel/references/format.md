# Format: "Check tour" consultation video (learned from 2 reference videos)

References: two 9:16 Facebook reels, 1080×1920 30 fps, 2:43 and 4:42, Korea winter tours. A tour
consultant sits at a desk with a printed brochure; the asker (customer / host) is OFF camera - only
their hands, the brochure they flip, and their voice. Whenever the consultant names a place or an
experience, the picture cuts to that place in the destination country while the voice continues.
(The references carry a channel watermark "TravelSig+": that is THEIR brand - never copy it. Put the
user's own logo only if they give one.)

## Structure and timing
| Part | Length | What's on screen |
| --- | --- | --- |
| Hook | 0–7 s | Fast montage (cuts every 0.6–1.5 s): agency sign/logo wall, the most striking destination shots (festival, palace, snow). Stacked title over it: "Tour / HÀN QUỐC / sắp tới" (three sizes). |
| Agency intro | 3–8 s | Walk-in shot of the agency storefront / reception + a "CHECK TOUR" stamp. Then the consultant greets: "… đồng hành cùng gia đình bạn khám phá…" |
| Q&A blocks | the body, 20–40 s each | Asker asks (off camera, voice) → question caption. Consultant answers on camera → key-point captions. Every place / activity / hotel / show / shopping named → b-roll cut for 1.5–4 s with its caption over it, then back to the consultant. |
| Price / offer | inside a block | Price card (days + price), hotel stars, "TẶNG …" for gifts. |
| Close | 3–6 s | Consultant smiles, hands folded; last reassurance line. (Our version adds the house CTA card: agency name, hotline, "ĐĂNG KÝ NGAY".) |

Typical Q&A topics (in this order in the references): who is travelling (family, many members,
business-household owner, retired or not) → itinerary & cities → hotel standard & location → included
experiences (trượt tuyết, cung điện, painter show, tháp Namsan) vs. "tự túc" items → shopping stops
("có bắt buộc ghé không?", tour no-shop costs more) → flights (airline, landing time "đáp Việt Nam lúc
21h") → visa (đoàn thể vs cá nhân, documents, "không cần công chứng") → price.

## Captions: learn the RHYTHM here, take the DESIGN from talkinghead
 → never copy the references' white/yellow condensed caption look. Every
text element uses talkinghead's design (`.l1` + `.key` kinetic text with the TEXT_STYLE preset and
auto tone, `.serif` accents, `.glass` / `.pill` cards, Anton `.num` for numbers, blue palette) -
built by `templates/travel_components.py`.

What to learn from the references - WHEN and WHAT text jumps in:
| Moment | Text | Component |
| --- | --- | --- |
| Hook | destination title stacked in 3 levels: small word / BIG country / soft sub ("Tour / HÀN QUỐC / sắp tới") | `title_stack` |
| Agency shot | "CHECK TOUR" stamped on the storefront walk-in | `check_tour` |
| Asker asks | the question shortened to its point, on the asker's own words, held until the answer starts | `question` (glass pill + blue "?") |
| Consultant's key point | context + point, 2–6 words: "Khách sạn 4 sao / GẦN TRUNG TÂM", "Tour no shop / CAO HƠN 4–5 TRIỆU", "Photo hồ sơ / KHÔNG CẦN CÔNG CHỨNG" | `answer` |
| B-roll of a named place | the name alone or name + benefit: "BUSAN", "TRƯỢT TUYẾT", "Busan & Daegu / gần trung tâm" | `place` |
| Price / days | "5 ngày 4 đêm / 13.990K" | `price_card` (count-up) |
| Hotel class | stars one by one | `stars` |
| Inclusions / tự túc / visa papers | each row on its word, ✓ or ✗ | `tick_list` |
| Airline / landing time | "Bay / Vietnam Airlines", "Đáp Việt Nam / 21h" | `flight` |
| "mọi ngân sách", "trợ giá" | falling notes | `money_rain` |

Rhythm rules seen in the references (and kept):
- Text on roughly every 2nd–3rd sentence, NOT every sentence - a key point, a question, a place, a
  number. Small talk, greetings and connective sentences get nothing; the face carries them.
- One text idea on screen at a time; the next appears only after the previous left.
- Two levels per caption: a small context line, then the point as the big key (the key lands on
  the word that carries the point, often 0.3–0.8 s after the context line).
- A question's text stays until the consultant starts answering, then it leaves and the answer's
  key point comes in on its word.
- The same caption is held across a cut (consultant → b-roll) when the sentence continues.
- Every spoken number gets its own graphic, never just text.
- Placement: on medium shots of the consultant, the top band above the head (talkinghead default
  y ≈ 330) or the lower chest band (y ≈ 1150–1300) when the head is high in frame; on b-roll the
  calm area (sky, snow, road). Never over the face or the brochure being pointed at.

## Overlays seen
- Money-rain on "đáp ứng mọi ngân sách" (own SVG notes, never a downloaded overlay).
- A "CHECK TOUR" sticker on the agency shot and a price card - redrawn in talkinghead design.

## Picture rhythm
- A-roll: two angles of the consultant (wide with desk + brochure, and a tight medium); cut between
  them on sentence boundaries every 4–10 s; punch-ins on stressed words (talkinghead motion.md).
- Asker presence: over-the-shoulder hands flipping the brochure, pointing at a line - use these
  shots under the asker's questions (or the wide angle) so the viewer feels the conversation.
- B-roll: 1.5–4 s per shot, 1–3 shots per mention, matching EXACTLY what is said (ski lift for
  "trượt tuyết", the palace for "cung điện", night street for "gần trung tâm", outlet racks for
  "mua sắm"). Hook shots are the most cinematic (drone, golden hour, crowds in hanbok, snow falling).
- The consultant's voice never stops under b-roll; no music-only gaps except the first 0.5 s.
