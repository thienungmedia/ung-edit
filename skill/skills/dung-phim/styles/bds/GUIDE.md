# Bất động sản (real estate)

Paths are relative to the skill folder. Map details: `styles/bds/map.md`. Example input: `styles/bds/map.example.json`.

| They sent | Do |
| --- | --- |
| No clip, but a script, a project name, a tower or an apartment to show | **Không cần quay**: `styles/bds/khong-can-quay.md` (3D flight, exact outline, tower, apartment) |
| Only a coordinate / map link / circled-lot photo, quick location clip | **Map only**: `engine/map/mapscene.mjs --standalone` (default rhythm), music, finish |
| A clip **and** coordinates | **Hybrid**: `styles/talkinghead/GUIDE.md` pipeline + map segments where the voice talks about the place or an amenity |
| A clip, no coordinates | Ask for the lot coordinate and the amenities. If there are none, edit it as a talking head |

## Ask for (only what is missing)
Lot coordinate, photo with the lot circled, amenities with coordinates, area / frontage / legal status / price, seller name and phone, script.

## Steps
1. Write `map.json` in the project (see `styles/bds/map.md`). Google Maps gives "lat, lng"; the file wants `[lng, lat]`.
2. `node engine/map/mapscene.mjs <project> [--standalone]`, then `node engine/map/bake.mjs <project>` in the background (needs network).
3. Hybrid: build the talking-head part around the map segments. No talking-head graphics inside a map segment.
4. Check, snapshot at every cue, look. Music and finish: `engine/references/sound.md`, `python3 engine/scripts/finish.py`.

## Rules
- A time or distance said in the script goes on screen exactly as said. Otherwise show the straight-line distance the engine computes. Never invent a travel time.
- Never draw a boundary by eye. `engine/map/outline.py` gives an exact one (certificate corners, OpenStreetMap, GPS, or photo + landmarks): `khong-can-quay.md` section 2.
- Tower or apartment in 3D: ask for the drawings and finished renders first; make them up only when the user says there are none, with the "minh họa" note on screen.
- Price, area, legal status and phone only as given. A phone number stays on one line.
- Satellite pictures can be years old: tell the user when the lot looks different from the photo. The imagery credit stays on screen.
- Card position (left / centre / right) is decided per video by looking at the frame.
