# West Coast Golf: handoff notes

Read this first when picking the project up in a new chat.

## Where things live

- Live game: Claude artifact slug `38f39920-115f-4815-8d05-62c387c9e0ed` (shared publicly). Republish with `publish_files`, `shared_live: "public"`, `artifact_title: "West Coast Golf"`, and the current version as `base_version` (get it with `get_artifact`).
- Source: this repo. `game.js` + `template.html` are built into `index.html` / `test.html` by `python3 build.py`.
- Course data: `geo_K.txt` (holes, greens, bunkers, paths) and `elev_K.txt` (elevation) per course key K. `build.py` copies them into `data/`, which the game fetches when a course is opened.
- Imagery per course: `assets/K_aerial.jpg`, `K_mid.jpg/.json`, `K_far.jpg/.json`, `K_trees.json`; menu card `cards/K.jpg`; region banners `heroes/*.jpg`.
- Course settings: the `COURSES` object near the top of `game.js`. Menu regions: `COURSE_SECTIONS`. Region banners: `SEC_HERO`.
- Scorecards (par, stroke index, tee names, yardages): `tools/cards_wa.json`.

## Adding a course

1. In Chrome, load helpers: `eval(await (await fetch('https://raw.githubusercontent.com/eaglerockavenue/Real-course-golf/main/tools/pd_tab.js')).text())`. Overpass is banned for us; fetch OSM in tiles from `api.openstreetmap.org/api/0.6/map.json`. Nominatim finds the course relation.
2. Build features, start the elevation grid (`addGrid`, `pump`), imagery (`drawImg` aerial, 3 km mid, 7.2 km far) and rings (`ring`).
3. Move data out by drawing 2-bit pages on a canvas (`packAll`), screenshotting them, and decoding with `tools/fixlast3.py decode_known` (pass each page's true last byte; it is unreliable in the image).
4. Pipeline: `tools/mk_geo.py`, `hi_elev.write_elev`, `tools/geo_finish.py`, `fixC`, `teefit`, `bunkerclip`, `capgreens`, `gen_trees` (or `gen_trees_strict` where the rough is dark), `bake_mid3`.
5. Add the `COURSES` entry, the section, the key in `build.py`, the card in `cards_wa.json`. Test with autoplay (18/18 holed), screenshots, then publish and push.

## Jeff's standing wishes

- No em dashes, no horizontal divider lines, run the anti-AI-writing check on anything written. Replies are read on a phone: short, lead with the answer.
- Default tee is Blue; no tee picker.
- Only place bridges that appear in his photos. No geese.
- No in-game sound button (sound is in the menu's Options). Redo is hidden: five taps on the hole number, or Options.
- Mountain and tree visuals come before sound. International courses stay a hidden Easter egg.
- He sends photo packs (golfer-view and aerial stills per hole); compare the game against them and fix what differs. Turf colour in vlog footage is often seasonal, so trust layout over colour.

## Courses with no golf data in OSM

- Palm Hills (key `ph`, Hua Hin) has no holes in OSM. The holes are hand-placed in `tools/mk_ph.py` from the club's yardage book (palmhills-golf.com/wp-content/uploads/2025/03/c1.webp to c18.webp) and Google satellite tiles, with the forest hill filled by `tools/ph_forest.py`. The elevation is SRTM (terrarium) flattened inside the course. The front nine routing is the least certain part.
