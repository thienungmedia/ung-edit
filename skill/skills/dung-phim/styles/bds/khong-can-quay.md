# BĐS không cần quay (no footage at all)

Learned from four clips the user sent: voice-over + tilted satellite flight + outline + tower + apartment. House fonts and colours stay.
Code: `engine/map/` = `outline.py` (exact outlines), `map3d.mjs` (flight), `building3d.js` + `unit3d.js` (tower, apartment), `building.py` (numbers), `map3d_film.py` (`MapFilm`: everything on top).

## 1. ASK FIRST (one message, only what is missing)
User's rule: "trong skill nên yêu cầu thêm bản vẽ dự án và concept khi hoàn thành của dự án để chính xác hơn, nếu người dùng trả lời không có thì mới tự làm".
| Shown in the film | Ask for | They say there is none |
| --- | --- | --- |
| Outline | Corner table (X, Y) + **kinh tuyến trục** on the sổ / trích lục; or the project's name | see section 2 |
| Tower | Master plan, elevation or number of floors + floor height, finished renders (front and side) | Real footprint from OpenStreetMap or a rectangle, preset facade, `MapFilm(model="tu-dung")` |
| Apartment | Typical floor plan, apartment plan with sizes, which floor, which side, interior photos | `auto_plan()` / `flat()` presets, `model="tu-dung"`, sign says "MẪU MINH HỌA" |
| Facts | Price, area, legal status, handover, payment schedule, script | leave it out. Never invent |
Do not start on the tower before they answered. `model=` is required whenever a tower is on screen: it writes the "minh họa" note that must stay visible.

## 2. Exact outline (`engine/map/outline.py`)
| Best source first | Command | Accuracy |
| --- | --- | --- |
| Corner table of the certificate (VN-2000) | `outline.py vn2000 goc.txt --kt 105.75 -o lot.json` | formula equals PROJ to 0.1 mm; then only as good as the paper |
| Ward, project, park, building with a name | `outline.py osm "Tên, Tỉnh" -o zone.json` (`--pick n` when several) | as drawn by OpenStreetMap; say so |
| Corners measured on site | `outline.py gps goc.txt -o lot.json` | phone GPS is off by metres |
| Drawing or photo only | `outline.py photo pairs.json -o lot.json`: 6+ landmarks seen in both pictures | an estimate; error is printed in metres |
- `--kt` comes from the paper. If it is not on the paper ask; do not take it from memory (provinces were merged in 2025). A wrong one moves the lot by many km: the preview shows it.
- ALWAYS open the `.png` it writes, compare the printed area and side lengths with the certificate, and show it to the user before the film when it is a lot for sale.
- The satellite picture itself can be shifted a few metres against a correct outline: `outline.py nudge lot.json --east 2 --north -1 -o lot2.json`, only so it sits on the visible fence, and say that it was moved.

## 3. Order of the film (reference: 109 s, about 235 words a minute)
1. 0-3 s: price or question hook + plane carrying the project name over the wide map, clouds part.
2. 3-9 s: fall to the site, spark runs round the outline, ground lights up, headline.
3. Location: pull back, routes draw, pins with real road distance (`road()`), at most 3 at once. Minutes only if the script gives them.
4. From lot to tower: yellow line → blue tiles → tower grows out of glowing cells while the camera orbits.
5. Cut at a floor → coloured floor plan → one apartment slides out with furniture + sign → beam shows what the balcony faces. Repeat for 2-3 types.
6. Price cards one by one (`price()` over `shade()`), the drawback said openly, then a closing question that invites comments.
Every cue sits on its spoken word. No voice: 2.5-4 s a scene.

## 4. Build
```bash
E=S/engine/map
python3 build.py                   # writes map3d.json, index.html, compositions/
node $E/map3d.mjs . --draft        # 5 fps, 20 s of work: look at it
node $E/map3d.mjs .                # every frame, about 1 minute for a 30 s film
```
Worked example: `engine/map/example_film.py`. Text, colours, pins, outline and their times can change without a new bake. Camera, tower and apartment times need one.
- Camera key: `{t, center|fit, zoom, pitch, bearing, height, ease}`. `fit:[points]` + `box` keeps all points inside the frame: use it for every route scene. `height` keeps a point in the air centred.
- Zoom guide: country 9-10, project 14, lot 18, tower 18.4 (pitch 55-60), apartment 20.7 (pitch 46-50), view beam 17.4.
- `aim(B, i)` returns camera fields for apartment i and its facade bearing: stand on that side (`bearing + 180`, then 20-35° off).
- Real drawings: `flat(kind, x, y, w, d, out, rooms=[(type, u, v, w, d)])` in metres; `plan.image` = the floor-plan picture cropped to the outer walls; `facade: {front, side}` = straightened crops of the render; `colors` picked from the render.
- Title and apartment sign must not overlap: end the title before the unit's `t + .75`, or leave its support line out.
- Zones: `style="net-dut"` for one lot, `"lop"` (stacked glowing lines) for wards and phases, one colour each, one after another.

## 5. Known limits
- Preset facade is plain on purpose; the real look needs the render. Curved or very stepped towers: pass the real footprint, piers switch off by themselves.
- Satellite tiles stop at zoom 18, so the ground is soft behind an apartment. OpenStreetMap roads and buildings may lag behind the site.
- Credit line stays on screen. Travel time is never computed.
