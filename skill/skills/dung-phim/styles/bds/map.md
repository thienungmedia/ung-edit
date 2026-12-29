# Motion map (real-estate location)

The map engine lives in `engine/map/` (`mapplan.mjs`, `bake.mjs`, `mapscene.mjs`, `geo.mjs`, `icons.mjs`).
It draws in this skill's house style (Be Vietnam Pro / Anton / Playfair, dark glass, blue accents,
varied moves, SFX) on real satellite imagery, 1080×1920 at 25 fps. Imagery is Esri World Imagery
(credit stays on screen while the map shows) — not Google Maps.

## What the user sends
- **Lot**: one coordinate (Google Maps gives "lat, lng" → map.json wants `[lng, lat]`), plus a
  **photo with the lot circled** (`lot.image`, copy it into `assets/map/`). The photo is shown as a
  glass photo card; the satellite view gets a pulsing ring on the coordinate. Only draw a polygon
  when the user gives corner coordinates (`lot.polygon`) — never trace one from the photo by guess.
- **Amenities**: name + coordinate each. Distance: if the script/voice gives a time or distance for
  it ("5 phút", "800 m"), write exactly that in `label`; otherwise leave `label` out and the engine
  shows the straight-line distance it computes ("1,4 km"). Never invent travel times.

## map.json
```json
{
  "lot": { "center": [106.8085, 10.8001], "name": "Lô góc 2MT", "label": "LÔ ĐẤT",
           "image": "assets/map/lot-photo.jpg", "image_caption": "Ảnh khoanh lô thực tế" },
  "rings_km": [1, 2],
  "pois": [ { "id": "benhvien", "name": "Bệnh viện Quận 9", "at": [106.81, 10.80], "label": "5 phút" } ],
  "segments": [
    { "id": "map1", "view": "area", "from": 12.30, "to": 21.10,
      "cues": { "pin": 12.45, "rings": 13.10, "benhvien": 14.62, "truong": 16.80 } },
    { "id": "map2", "view": "lot", "from": 31.00, "to": 37.20,
      "cues": { "outline": 33.40, "photo": 34.10 } }
  ],
  "title": { "kicker": "…", "name": "…", "sub": "…" },
  "facts": [ { "label": "Diện tích", "value": "120 m²" }, { "label": "Giá bán", "value": "5,2 tỷ", "big": true } ],
  "cta": { "name": "…", "address": "…", "phone": "…", "button": "XEM ĐẤT NGAY" },
  "camera": { "area_zoom": 14.5, "lot_zoom": 18.2 }
}
```
- `segments` are ABSOLUTE film seconds. While a segment plays, the map replaces the picture and the
  voice keeps running. `view: "area"` flies from wide to the neighbourhood; `"lot"` flies from the
  neighbourhood down to the lot. `"fly": false` holds the view instead (a second visit).
- `cues` = the start time of the spoken word (from the transcript), same rule as every graphic:
  nothing before its word. Area cues: `pin`, `rings`, `title`/`title_out`, and one per POI `id`.
  Lot cues: `outline`, `photo`, `facts`, `cta` (each has an optional `_out`). Lower-band cards in the
  lot view show one at a time; each leaves 0.3 s before the next.
- On the area view only the POI being spoken about has a full card; when the next POI comes, the
  previous card shrinks to a small chip by its marker.
- Map-only film (no footage): leave `segments` out and the engine lays out title → pin → rings →
  POIs → lot → photo → facts → CTA on a default rhythm.
- Changing `from`/`to`, `view`, `fly`, zooms or the coordinates needs a re-bake; cue, text and style
  changes don't (bake skips unchanged segments).

## Commands
```
node S/engine/map/mapscene.mjs <project>               # hybrid: writes compositions + map_layer.json
node S/engine/map/mapscene.mjs <project> --standalone  # map-only: also writes index.html
node S/engine/map/bake.mjs <project>                    # satellite moves → assets/map/<id>.mp4 (run in background, needs network)
```
In a hybrid, run `mapscene.mjs` before `python3 build.py`; the template reads `map_layer.json` and
splices the map videos, overlays, root tweens and SFX cues in. Don't put talking-head graphics inside
a map segment's time span, and don't punch the camera there (the map is outside `#cam`).

## Look checks (snapshot)
- After each POI cue + 0.6 s: card readable, not over the pin, the lot tag or another card.
- Lot view: the ring sits on the right spot of the imagery; the photo card doesn't cover the ring.
- Satellite imagery can be years old; tell the user if the lot on it looks different from the photo.
