# West Coast Golf: full handoff

This file is for a new Claude chat to continue the West Coast Golf project without having seen the old chat. Read it top to bottom once. Everything you need is either written here or in the GitHub repo.

Last updated: Dec 14, 2026 (evening): Firecliff and PGA West Mountain added; data now downloads directly.

## 1. What the project is

Jeff Pecaro loves WGT Golf but wanted a game with the real courses he plays or is thinking of visiting. West Coast Golf (first called Real Course Golf) is a WGT-style 3D golf game that runs in the phone browser and plays real courses rebuilt from open data. He uses it to scout courses before he plays them, and it should be a beautiful, enjoyable game in its own right. He was getting it ready to show friends in December 2026.

The look comes from real data: hole layouts from OpenStreetMap (or traced by hand when OSM has none), elevation from USGS lidar in the US (SRTM terrarium tiles abroad), satellite photos for the ground, and backdrops built from mid-distance and far-distance photos and terrain. Jeff sends photo packs of each course, and we tune the game against them.

## 2. Where everything lives

- **Live game:** a Claude artifact titled "West Coast Golf", slug `38f39920-115f-4815-8d05-62c387c9e0ed`, shared publicly. URL: https://claude.ai/artifact/82tjicTzmXYVcpGVigrkMa (code view: https://claude.ai/code/artifact/38f39920-115f-4815-8d05-62c387c9e0ed). Latest version when this was written: `1797314608-b22d`.
- **Source code:** GitHub repo `eaglerockavenue/Real-course-golf`, branch `main`. Everything is committed there: the game, course data, imagery, tools, test scripts and this file.
- **Full code:** too big to paste here. `game.js` is about 760 KB because some course data (houses, palms, walls) is inline, and the built `index.html` is about 810 KB. Read it from the repo.

### Picking it up in a new chat

1. Attach the repo with the `add_repo` tool (owner `eaglerockavenue`, repo `Real-course-golf`, access `push`), clone it to `/home/claude/rc`, and register it.
2. Install the test pieces: `cd /home/claude/rc && npm i three@0.128.0`. test.html loads three from `node_modules`; index.html uses `vendor/three.min.js`. Screenshots use Playwright with the system Chrome at `/usr/bin/google-chrome` (swiftshader flags are in the scripts).
3. Build: `python3 build.py`. This turns `game.js` + `template.html` into `index.html` (what ships) and `test.html` (local tests), and copies each course's `geo_K.txt` / `elev_K.txt` into `data/`.
4. Copy the test helpers to where they expect to run: `cp tools/test/* /home/claude/`. Start the local server with `. /home/claude/srv.sh` (port 8765, serves `/home/claude/rc`). It dies often; rerun it before each test.
5. Publish with the artifact tool `publish_files`: the slug above, `base_version` = the current version (get it with `get_artifact`), `shared_live: "public"`, `artifact_title: "West Coast Golf"`. Without those last two the publish fails with HTTP 422. Send `index.html` and `sw.js` for code changes, plus any changed `data/`, `assets/`, `cards/`, `heroes/` files. A publish keeps the files you don't list.
6. Commit and push: `git -c push.negotiate=true push -q origin main`. End commit messages with the attribution lines the system gives you.

## 3. How the game plays

- **Aim:** drag left or right on the course. A dashed arc shows where a full straight shot lands, with a ring on the spot. The club is chosen automatically; the arrows change it.
- **Swing:** tap Swing, tap again to set power as the bar fills, then tap when the marker returns to the white line. Early fades right, late draws left. Even a perfect swing has a little random scatter.
- **Shot shapes:** Straight, Draw, Fade, Low, High.
- **Putting:** the same two taps. Arrows on the green show the break.
- **Lies:** sloped lies off the green; the distance box says when the ball is above or below your feet.
- **Wind** is shown top right. The distance box shows the real distance and "plays X" after elevation and wind.
- **Map:** overhead view; tap a spot to aim there. **Fly:** a flyover of the hole.
- **Water and penalty areas** give a drop. Autoplay logs these as "water!".
- **Scoring:** a scorecard and a round summary at the end (Next, Replay, Menu).
- **Options:** Easy mode (wider sweet spot), My bag (Jeff can set each club's carry; his real bag has no 5 iron and no 3 wood and has a 7 wood), graphics level, 3D trees, offline files, quick tour, Sound, Redo.

## 4. Current screen and UI decisions

Top left: the orange hole number badge with par, yards and course name, and the distance box below it. Top right: wind. Right-side rail: Hide/More, Map, Aim, Fly, Redo (only when switched on), Menu. The buttons are now 42 px, and icon-only on phones shorter than 740 px. Bottom: shot shape row, club picker with arrows, swing meter, orange Swing button.

Decisions Jeff made (keep them):

- **No in-game sound button.** Removed Dec 13 to declutter. Sound lives in the menu under Options. (The hidden `#sndBtn` element is kept but never shown.)
- **Redo is a hidden Easter egg.** Tap the orange hole number five times quickly to switch Redo on (a toast confirms), five more to switch it off. It is also in Options. Redo replays the last shot, handy for scouting. The old trick was five taps on the sound button, which went away with that button.
- **While the ball is in the air,** the hole info, distance box, shot shape row, club picker and meter fade out (`body.inflight`, set from `S.mode === 'play'` in the frame loop). The Swing button stays and reads "Tap to skip".
- **Clean view:** Hide collapses the right rail to one button. It defaults to collapsed after the player's first finished hole (`rcg_played`, `rcg_clean`).
- **No tee picker.** The default tee is Blue on every course (`tees.def`).
- **International courses are a hidden Easter egg:** tap the menu title five times to show or hide the International section.
- **Menu:** collapsible region sections with photo banners (`SEC_HERO`, images in `heroes/`), course cards (`cards/K.jpg`), favourites, recents, search, and an Options drawer. A course card can carry a season picker.
- **First run:** quick tour (`#howto`), a one-time "add to home screen" tip, link preview image (`thumb.jpg`), logo (`logo.svg`).
- **Daily rotating pin positions** (`rotatePins`; `?pin=0` in the URL turns them off).
- **Seasons:** a course can carry `seasons: { key: { label, ...overrides } }`; the first is the default. Examples: Maderas "Frosty morning" (frost on holes 1 to 2, fog to hole 4, then normal) and Fuji Classic summer/autumn. Jeff wants season options built out course by course over time.

## 5. Courses in the game (menu order, key in brackets)

- **Los Angeles:** Angeles National (an), La Cañada Flintridge CC (lcf), Chevy Chase CC (cc, 9 holes), Eaton Canyon (eat), Marshall Canyon (mar), DeBell (deb), The Ike at Industry Hills (ike), Los Verdes (lv).
- **Ventura County & Santa Clarita:** Rustic Canyon (rc), Tierra Rejada (tr), Moorpark CC Ridgeline / Creekside / Canyon Crest (mpr, mpc, mpk), Sand Canyon Valley / Desert / Mountain (scv, scd, scm).
- **Central Coast & Ojai:** Soule Park (soule), Sandpiper (sand), Morro Bay (mb), Pacific Grove (pg), Dairy Creek (dc, 9 holes).
- **Orange County:** Coyote Hills (ch), Monarch Beach Golf Links (mbl).
- **Inland Empire & San Diego:** Oak Quarry (oak), Goose Creek (gc), Aviara (av), The Crossings at Carlsbad (cx), Torrey Pines South (tps), Torrey Pines North (tpn), Steele Canyon (stc), Maderas (mad), Rams Hill (rh).
- **Palm Springs Desert:** PGA West Stadium (pgw), PGA West Mountain (pwm), Desert Willow Firecliff (dwf).
- **Northern California:** Pebble Beach (pb), Spyglass Hill (spy), Pasatiempo (pt), Yocha Dehe (yd), Northwood (nw).
- **Oregon & Washington:** Bandon Dunes (bd), Pacific Dunes (pd), Bandon Trails (bt), Sheep Ranch (sr), Chambers Bay (cb), Gamble Sands (gs).
- **International (hidden):** Pineapple Valley (pv), Black Mountain (bm), Palm Hills (ph), Fuji Classic (fuji), Kawana Fuji (kw), Jack's Point (jp), Te Arai Links South (ta), Fairmont Banff Springs (bs).

Region banners were rendered from courses Jeff picked: Gamble Sands, Bandon Trails, Pebble, Oak Quarry, Monarch, Soule, Rustic and Angeles National, plus PGA West for the desert and Banff for International.

## 6. Photo packs: what they are and how to use them

Jeff provides two kinds of packs. They are uploaded to a chat and do not carry over to a new one, so ask him to re-upload a pack when you need it.

1. **Course photo packs:** `<course>-golfer-tees.zip`, `-golfer-fairways.zip`, `-golfer-greens.zip`, `-flyover-tees.zip` / `-flyover-greens.zip` / `-flyover-flyovers.zip` (`-aerial-*` on some), plus a `-golfer-view.pdf` and an `-18-holes.pdf` contact sheet. One still per hole, for example `pga-west-stadium-hole-04-tee.jpg` or `pga-west-stadium-tee-04.jpg`. Golfer stills often show a scorecard thumbnail of the hole on the right edge, which is the best guide to routing. For par 3s, the "fairway" frame is just after the tee shot.
2. **"Every-shot" packs** for the Thai courses, cut from Golf with Shan YouTube rounds: `H01-S1-tee.jpg` style stills for every shot, a PDF and a QA log with par, yards, handicap and any missing shots.

How we use them: render the same view in the game (tee, fairway, green, map) with the test scripts, put them side by side, and fix what differs: tee positions and aim, missing water, bunker shapes, walls, bridges, mounding, trees, colour. Trust the layout over turf colour, since vlog colour is seasonal. Jeff also sends his own phone photos and panoramas from rounds (Angeles National, Rustic Canyon, DeBell, Maderas frost and others).

### Packs provided so far

- Course photo packs: Bandon Trails, Banff Springs, Desert Willow Firecliff, PGA West Mountain, The Crossings at Carlsbad, Dairy Creek (9 holes), Monarch Beach, Pasatiempo, Pebble Beach, PGA West Stadium, Rams Hill, Sheep Ranch, Soule Park, Spyglass Hill, Steele Canyon, Te Arai Links, Torrey Pines North, Torrey Pines South, Yocha Dehe. Oak Quarry came as a tee-box PDF.
- Every-shot packs: Black Mountain, Pineapple Valley (holes 2 to 18; hole 1 was not played), Palm Hills (84 stills, 5 shots missing where the video was cut).

## 7. Adding or rebuilding a course

Course data per key K:

- `geo_K.txt`: one feature per line. C course boundary, `H<n>/<par>/<si>` hole line (tee, bends, green), T tee points (one per tee set), G greens, B bunkers, F fairways, A ponds, W rivers, K cart paths, P pins, R rough. Points are local metres; the first is absolute and the rest are deltas.
- `elev_K.txt`: elevation.
- Imagery: `assets/K_aerial.jpg` (extent set by `aerial: [x0, x1, y0, y1]` in metres), `K_mid.jpg/.json` (6 km ring), `K_far.jpg/.json` (14.4 km ring), `K_trees.json` (x, y, radius triples).
- Card: `cards/K.jpg`, 480x330. Settings: the `COURSES` entry in `game.js`. Scorecard: `tools/cards_wa.json` (par, si, tee names, yards per tee).

**Since Dec 14 the workspace can reach the data hosts directly** (Jeff allowed api.openstreetmap.org, server.arcgisonline.com,
elevation.nationalmap.gov and s3.amazonaws.com in Settings, Capabilities). Use `tools/fetch_direct.py` (no Chrome needed):

- `python3 fetch_direct.py osm K lat0 lon0 x0 x1 y0 y1` writes `K_feat.json` for mk_geo.py.
- `... aerial K lat0 lon0 x0 x1 y0 y1 mpp` writes `aerial/K_raw.png` and `assets/K_aerial.jpg` (Esri, reprojected to local metres).
- `... elev K lat0 lon0 x0 x1 y0 y1 4` writes `elev_K.txt` (USGS 3DEP, keeps the grid in /tmp/K_elev.npy). The 3DEP export
  silently widens the box to keep square pixels, so the script asks in Web Mercator with f=json and samples by the extent it reports.
- `... rings K lat0 lon0` writes the mid and far backdrops (then run bake_mid3.py K).
- Outside the US, run `elev` with `DEM=terrarium` (AWS terrarium tiles, about 10 m outside the US; Nikanti used it).
- After that: teefit / teeridge.py (fills dips between tee pads) / bunkerclip / fixC / capgreens, gen_trees_strict.py, roofs.py for houses.

Chrome screenshots stopped working on Dec 14 (script injection times out on every page), so the old route below is a fallback only.
Chrome JS still runs and can read same-origin images as pixel statistics (that is how the Mountain Course hole diagrams were read).

Old route, Chrome:

1. Load the helpers in a tab: `eval(await (await fetch('https://raw.githubusercontent.com/eaglerockavenue/Real-course-golf/main/tools/pd_tab.js')).text())`. Overpass is banned for us. Fetch OSM from `api.openstreetmap.org/api/0.6/map.json` in small bbox tiles, and use nominatim to find the course.
2. Imagery: Esri via `drawImg` (pd_tab.js) or Google satellite tiles. Google is sharper and greener but teal-tinted; correct it roughly with R*1.1+6 and B*0.62. Elevation: USGS 3DEP via `addGrid` and `ring` in the US, terrarium tiles abroad.
3. Moving data out of the browser: the javascript tool's output gets truncated, so data is packed into 2-bit pixel pages (`packAll`) on a fixed 1400x800 canvas, scaled to map 1:1 onto the 1483x812 screenshot, screenshotted at full scale, and decoded with `tools/fixlast3.py decode_known(keys, last_bytes, PB=5, W=1400, H=800)`. Pass each page's true last byte. Images go through the same canvas in 1400x800 crops and are joined with `tools/stitch.py`. Screenshots land in `/tmp/claude-tool-results/<session>/` as jpgs named with the screenshot id.
4. Pipeline in the workspace: `tools/mk_geo.py`, `hi_elev.write_elev`, `tools/geo_finish.py`, `fixC.py` (course boundary), `teefit.py`, `bunkerclip.py`, `capgreens.py K 0.04`, `gen_trees.py` or `gen_trees_strict.py`, `bake_mid3.py`.
5. Add the key to `build.py`, the `COURSES` entry and its menu section, the card, then test: autoplay must hole all 18, and check tee, fairway and map shots.

Palm Hills had no golf data in OSM and was built by hand in `tools/mk_ph.py` (see section 9 and `tools/ph_notes.md`).

## 8. Testing tools (in `tools/test/`, run from `/home/claude`)

- `rc_t3d.py on '[[holeIdx,"tee|fw:<yards>|map","name"]]'` with env `CK=<course>` and `WAIT=<ms>`: renders 390x844 shots to `rc/name_on.png`. `rc_t3y.py` is the same plus `YW=<radians>` to turn the camera.
- `sh.py '[["ck",holeIdx,"name"]]'`: quick tee shots to `/tmp/name.png` (optional `YAW`).
- `rc_auto.py ap_K.js`: autoplays a course. Make `ap_K.js` with `sed "s/'av'/'K'/g" autoplay_av.js`. Every course should finish 18/18 "holed".
- `rc_cards.py '{"K":holeIdx}'`, `rc_hero.py`, `rc_menu.py`: menu cards, region banners, menu screenshots.
- `prof.py`: elevation and surface profile along a line. `phc.py`: gridded crops of the Palm Hills aerial. `flight_check.py`: checks the in-flight fade.
- In the page, `window.__game` exposes `startHole(i, {noFly: true, course})`, `S`, `height(x, y)`, `surfaceAt(x, y)` and `prepShot()`.

## 9. Open to-dos

- **PGA West Mountain:** confirm the routing of holes 3, 4, 5, 8 and 10 to 13 with Jeff; refine greens (ovals) against the pack.
- **Firecliff:** tee 14 shows a smeared bank from the forward tee pad edge; the mid backdrop SW of the course reads as a pale hill.

- **Bandon Trails:** Jeff mentioned "the Trails tasks". The course is built (Coore & Crenshaw, OSM holes) and its full photo pack was provided, but the repo history shows no hole-by-hole photo pass against that pack. The exact list he meant could not be recovered from the old chat, so ask him what he wants changed, then compare all 18 holes against the pack.
- **Palm Hills (ph):** live since Dec 13. Holes were placed by hand from the club's yardage book (https://www.palmhills-golf.com/wp-content/uploads/2025/03/c1.webp to c18.webp) and the satellite photo. The back nine matches the book well (11 over the pond, water in the middle of 12, water by 13's green, 14 doglegs left around the creek). The front nine routing in the west end is a best reading and may be wrong; Jeff may have played it on his Hua Hin trip, so ask. Greens are mostly 30x24 m ovals because photo detection found few. There are no fairway polygons (the game draws turf from the aerial). Elevation is SRTM, flattened inside the course. About 12,900 trees fill the forest hill; check that it runs smoothly on his phone. Next: compare against the 84 stills and refine greens and bunkers. Notes in `tools/ph_notes.md`.
- **PGA West Stadium:** railroad-tie and rock walls, stadium mounds on 18 and a desert tree mix are done. The tee views on 4, 6 and 13 look heavier with water or sand than his photos; the layouts were checked against the satellite and are right, and the difference is the phone's narrow view. Left as is unless he asks.
- **Pineapple Valley hole 18:** a big tree blocks the tee view. Cause not found yet.
- **Sand Canyon:** Jeff was out photographing it on Dec 13; no photos have arrived.
- **Possible new courses** suggested on Dec 13: La Purisima, Old Macdonald, Spanish Bay, Ojai Valley Inn, Pelican Hill, Bayonet & Black Horse, Poppy Hills, Harding Park, Half Moon Bay, Rancho Park, Brookside.
- **Seasons:** add season options course by course over time.
- Jeff passed for now on round stats, shot replay, a friends challenge, a daily challenge and penalty-drop options.

## 10. Recent changes (Dec 14 evening)

- Desert Willow Firecliff (dwf) added: OSM holes, 18/18 autoplay. New course option `carries: 1` keeps desert sand and scrub
  across forced carries (desert mode no longer paints a 26 m turf strip along the hole line).
- PGA West Mountain (pwm) added: routing hand-traced (see tools/pwm_notes.md; holes 3, 4, 5, 8 and 10 to 13 are a best reading,
  ask Jeff). Uses scrub + desert + carries + turfNorm 0.42, houses from roofs.py.
- 32 unused files (DeBell reference photos, two old images) removed from the live artifact to stay under its 512-file cap.
  They are still in the repo. The artifact holds about 500 files now, so check the count before adding a course.
- Default tee: neither new course has Blue tees, so White is the default on both.

## 10b. Changes Dec 13 to 14

- PGA West: walls, mounding on 18, tree mix.
- Removed the in-game sound button. The HUD, club picker and meter fade out while the ball is in the air.
- Palm Hills added to the hidden International section with a Blue/Yellow/White/Red scorecard (Blue 6,887 yds, White 6,034).
- Smaller right-side buttons, so Menu no longer hides behind the club arrow. The Redo Easter egg moved to five taps on the hole number.

## 11. Working with Jeff

- He reads on his phone. Keep replies short, lead with the answer, and send screenshots of changes when they help.
- No em dashes and no horizontal divider lines in anything written. Run an anti-AI-writing check on written deliverables.
- Never share a new doc with anyone before he has reviewed it.
- Only place bridges that appear in his photos. No geese, ever.
- Mountain and tree visuals matter more than sound (Angeles National's mountain views especially).
- Default to the Blue tees, no tee picker. Keep the international courses hidden.
- He wants a clean, uncluttered play screen. Ask before adding buttons to it.
- If image generation is ever needed, use Nano Banana Pro, never ElevenLabs.

### Moorpark CC photo pass (Dec 16)
- Jeff's photos: all of Creekside 1 to 9 (signs + tee/green panos), plus a few Ridgeline signs (6, 7, 9). He did not play Ridgeline or Canyon Crest fully.
- Creekside tees from the stone signs: Black/Blue/White/Red/Yellow, default Blue. Ridgeline and Canyon Crest have no tee sets yet (only 3 Ridgeline signs).
- New `pylons` extra (transmission lines from OSM power=line, tools/mp_power.json): twin tan H-frame 220kV runs, a gray lattice run, a 66kV pole line; towers merged into one mesh per run (mergeG helper), wires as LineSegments with sag.
- `bridge` now takes `truss: 1` (brown steel truss sides, like the Creekside cart bridges). Three OSM cart bridges placed.
- Water tanks from OSM storage_tank, agave field and pampas at Creekside 5 tee, two fan palms between Creekside 8 green and 9 tee, tree mix now pepper-heavy with sycamores. All shared via MP_X on mpr/mpc/mpk.
- Moorpark wilderness (options on mpr/mpc/mpk): `chaparral: 1` (white sage, coastal sage, buckwheat photo cells), `carryScrub: 190` (no scrub clearance along the hole line for the first 190 m, so carries and tee sides fill in; tee clear radius 7 m), `wasteDense: 1.9`, `dryEdge: 1` (tan dry grass band where scrub meets turf), `darkShrub: 0.12` (laurel sumac style dark mounds), `wsageTint`, shrubMax 2.8. Open idea: OSM rough polygons still turf over some barranca carries (Creekside 3).
- Creekside barranca (3 approach and 4 tee shot): traced from the DEM thalweg (MP_BARRANCA). Carved with a negative `hills` entry (MP_HILLS, rise -5.5), floor is a `sandWashes` hazard (penalty area, red stakes in photos) with new `bank` option painting eroded sandstone walls, and new course option `wildZones` (MP_WILD) forces native lies and scrub on the banks even inside the mown corridor. Note: the mp nines have only 6 fairway polygons, so the corridor fairway is still needed (a `noCorr` test turned whole holes to rough; the guard is in surfaceAt but unused).
- Sand Canyon (scv/scd/scm): `chaparral: 1` scrub cards, denser (`scrubDense` on scv, `wasteDense`/`dryEdge`/`darkShrub` on scd/scm), dry grass tint toned down from orange.
- Coyote Hills 18: stream with a tiny waterfall in front of the green (creek extra with new `rs` rock scale and `plants` density options; falls extra takes `rs`). New course option `creeks: [{ pts, w }]` makes the stream a penalty area.
- Moorpark barrancas: new course option `obZones` (MP_OB, 104 polygons from DEM troughs minus aerial turf, within 85 m of a hole) returns 'ob' after real fairway polygons and before the mown corridor; scrub fills them (0.9 density) and nativeClear skips them. Applied to all three nines; Jeff confirmed only Creekside (e.g. hole 2).

- **Dec 18: one data file per course.** build.py packs geo, elev and the small asset json (far, trees, mid, greens) into
  `data/<src key>.json`; game.js `getPack()` loads it. The live artifact went from 507 to 301 files (cap 512); each new course now
  adds 5 files (aerial, far.jpg, mid.jpg, card, data json). Publish in calls of at most 256 paths (files plus remove together).
  Nikanti, Half Moon Bay Ocean and La Purisima are live.
- **SilverRock `srk`:** live. East lakes traced from the photo (OSM's lake covered fairways 10-12); hole 12 tees from the east bank.
- **Nikanti `nik`:** no hole-by-hole card in the pack; one Blue tee set from the vlog HUD yardages (13 holes) and mapped lengths.
- **Half Moon Bay Ocean `hmo`:** OSM refs are "Ocean N" / "Old N" (retagged before mk_geo). Holes 4 and 18 keep the mapped back
  tees (teefit pushed them onto the 3 and 17 greens), so they play short of the Black card. Hole 18 tee shot crosses a ravine.
- **La Purisima `lpg`:** OSM complete (par and handicap match the card). Five tee sets incl. Combo; Blue default.
- **Pelican Hill Ocean South `phs`:** waiting for a routing map; aerial, 1 m DEM and rings already downloaded (origin 33.5900, -117.8400).
- **Dec 19 offline fix:** once a phone has saved all courses (flag `rcg_offline_all`, or a saved-files cache of 100+ entries),
  `keepOfflineFresh()` re-saves new or renamed files whenever it is online and prunes replaced data files. A course that is not
  saved returns to the menu with a note; start-up falls back to any saved course. Tested with tools in /home/claude/offtest.py.
- **Dec 19 courses:** Annandale `ann` (canopy trees: `tools/canopy_trees.py` for grey-blue aerials), Pronghorn Nicklaus `prn`
  (Black default, sage desert, Cascade peaks), Erin Hills `ehl` and Whistling Straits `wss` (new Wisconsin section; Straits holes
  picked by hole name, Lake Michigan as `ocean.level 177.2`), LACC North `lan` (holes picked by start point; White default).
- **Pronghorn Fazio `pfz`:** live as a best reading (tools/mk_pfz.py, HOLES list). Sure: 1 (lake left of the tee, per the golfer still),
  15-18 (OSM lines), 17 split greens, 18 around the island pond. Best reading: 2-14 (turf strips on the aerial, walking order,
  OB fence on 3-5 and 14-16). The pack's Stracka "flyover" frames show a different, Florida-style course; don't use them.
  The scorecard PDF (juniperpreserve.com/wp-content/uploads/2023/08/PRHF-SC.pdf) has a tiny routing diagram; if Jeff sends a
  screenshot, re-route 2-14 against it. Greens are mostly 561 m2 ovals (photo detection found few).- **Old Macdonald `omd`:** OSM holes (the Old Mac set is the one with handicaps and no names; Sheep Ranch and Pacific Dunes share
  the map). Ocean at 1.8 m, Black default like the other Bandon courses. The golfer-view PDF calls 13 a par 3; the card says par 4.
- **Ojai Valley Inn `ovi`:** OSM has hole lines for 1-10 only but all 18 greens and 19 tees; lines for 11-18 were inferred (tee chosen
  by card length from its green and nearness to the previous green). Hole 4 keeps its mapped tee (teefit put it on 3's green).
- **The Lido `lid` (Sand Valley):** OSM holes named "Lido - N" (the whole resort is mapped: Sand Valley, Mammoth Dunes, Sedge Valley,
  Commons, Sandbox; the tiled download for it is svx_feat.json, origin 44.1750, -89.8600). The Esri aerial is from grow-in, so the
  turf is pale: `greenWash` plus removing an 868,000 m2 OSM "bunker" (the whole sand site). No photo pack yet; Jeff will send one.

## Dec 19: hidden Las Vegas section ('intl', same five taps as International)
- bhg Bali Hai (OSM BALI). Teefit pushed 9 and 11 onto other holes' tees, so both were put back. 2 in 5 trees are swapped for palm extras. Card has all four tees, Bali is the default.
- cas Cascata: card is Black only (other tees not found per hole). Its hills come out yellow.
- psn Snow Mountain (Black, Yellow), psu Sun Mountain (4 tees), pwf Wolf (Tournament, Black default, Yellow). OSM tags each hole with golf:course:name.
- Pipeline script: /home/claude/pipe/run.sh K lat lon x0 x1 y0 y1 "course name". It handles teefit reverts and retries rings. add_entry.py adds a desert COURSES entry.
- Title card heroes/vg.jpg comes from Bali Hai 16. Peaks are guesses: Mt Charleston W with snow, Sheep Range N.

## Dec 19 (evening): Lido refresh from Jeff's photo pack
- The card now has Navy, White and Green, the official card with the Macdonald hole names. Navy is the default.
- The satellite image is from the construction years and was nearly all sand. tools/lid_paint.py repaints it from the geometry: green fairways, greens, tees and a 22 m corridor along each hole line, golden fescue between holes, a few sandy waste patches, and natural sand outside the course. The original image is in aerial/lid_aerial_orig.jpg (not shipped).
- The mid and far wash is darker so the pine tree line reads on the horizon.

## Dec 19: The Links at Spanish Bay (spb), Central Coast section
- Found by the hole ids inside OSM relation 4073921 (MPCC Dunes and Shore share the bounding box). run.sh accepts "@ids", which reads /tmp/K_ids.json.
- Card has Blue, Gold, White, Green and Red; Blue is the default. Ocean level 1.8 is copied from Half Moon Bay.
- Teefit moved tee 1 onto another hole and was reverted. Tee 18 moved 31 m to reach 582 yds.

## Dec 21: Old Ranch Country Club (orc), Seal Beach, Orange County section
- Card has Black, Gold, Silver and Bronze from the club's site; Gold is the default. Hole 5's handicap is set to 17 because the site lists 13 twice.
- Holes come from the ids inside OSM way 40630560. Teefit pushed tee 18 back 97 m onto the 15th green, so it was reverted; 18 plays 307 yds against 413 on the card.
- gen_trees_strict found only 38 trees, so canopy_trees.py was used instead (2,344 trees).

## Dec 21: Cypress Point (cyp), Central Coast section
- OSM has no hole 5, so I traced it by hand from the aerial: it starts beside the 4th green and curves NE to the green by the 6th tee, 427 yds against 491 on the card. Hole 16 sits outside the club polygon and was added by id.
- The card has Blue only (6,524). Golf Digest's "Every Hole at Cypress Point" flyover exists but can't be downloaded here; Jeff could send stills.

## Dec 21: Indian Wells Golf Resort Celebrity (iwc), Palm Springs Desert section
- OSM ways are named "Celebrity N"; their ids are in /tmp/iwc_ids.json. The card comes from the resort's own scorecard PDF: Cabernet, Blue, Yellow, White, with Blue the default (6,642).
- Peaks: the Santa Rosas 4.5 km south, snowy San Jacinto to the NW, Little San Bernardinos to the N.

## Dec 22: Angeles National, bigger real-terrain backdrop
- The far backdrop is now 27 km in radius at a 150 m grid (it was 15 km), so the San Gabriel crest ridges show behind the course. Made with /home/claude/pipe/an_far.py, origin 34.26810945, -118.3290581. The old files are in pipe/an_bak.
- I tried drawn peaks first (as at Indian Wells), but they looked cut-out against AN's clear sky, so I took them out.
- Indian Wells looks dramatic because its Santa Rosas sit inside the standard 7.2 km real-terrain ring, and the drawn range at 4.5 km adds to that.

## Dec 23: Lofoten Links (lof), International section (hidden)
- Card in metres converted to yards (×1.0936); tees are named 61/55/48/42 as on the card, and 61 is the default.
- Elevation comes from terrarium (DEM=terrarium). Its coastal land sits at 0, which flooded the 4th and 17th tees, so tools/lof_land.py lifts land below 0.6 m to about 3.4 m wherever the aerial isn't blue. It writes /tmp/K_elev.npy, because teeridge reads that file. The ocean level is 0.3.
- No trees (assets/lof_trees.json is []). The far backdrop is 27 km (tools/big_far.py with terrarium z12); the camera's far plane is 16 km, so ridges beyond that get clipped.

## Dec 23: La Cañada card fix
- The lcf card in game.js held another course's numbers (403/478/155...). It's now the real par-70 card from golfpass: Blue 5,783, White 5,576, Gold 5,230 (golfpass labels that row Red). Pars and handicaps in geo_lcf.txt already matched.
- Tee 1 moved back to -28,-111 (now 145 yds against 171) and tee 10 to -28,-144 (437 against 455). Both stop short of the lodge footprint. Hole 14 stays at 197 yds against 328: teefit's spot was blind behind a hill, so I reverted it.

## Dec 26: Pelican Hill Ocean South (phs), Orange County section
- Holes come from Jeff's GolfTraxx-based GeoJSON (18 lines, all within 1% of the Black card). OSM's Pelican Hill holes are all Ocean North, so they were dropped from phs_feat.json and the 18 lines added with ids 6000000001-18. The new origin is 33.5842, -117.8494; the old Dec 18 files are in pipe/phs_old.
- The USGS DEM had 4,000 m spikes over the ocean in the SW; those were set to -3 in /tmp/phs_elev.npy. OSM has almost no South greens or fairways, so tools/phs_aug.py adds oval greens (sized from the GeoJSON front and back points), turf-detected fairways and a C boundary. It also adds T at each hole start, since there are no OSM tees and teefit wasn't run.
- Trees come from canopy_trees, with trees within 16 m of hole lines removed. The card has Black, Blue, White, Red; Blue is the default. Hole 13 uses the left green.

## Dec 26: Wine Valley (wvg, Oregon & Washington) and We-Ko-Pa Saguaro (wkp, new Arizona section)
- Wine Valley card comes from the scorecard image in Jeff's pack. It's par 72 / Gold 7,600; the pack text says par 73 / 7,523, but the card shows hole 5 (515) is a par 4. Tees are Gold, Black, Blue, White, with Blue the default. Tee 15 was reverted (plays 532 against 515). Trees are cleared ([]); the 4,661 the generator found were field patches.
- We-Ko-Pa: OSM golf:course:name "Saguaro". Card has Saguaro, Purple, White, with Purple the default. Tee 18 was reverted (484 against 508). The Arizona title card is heroes/az.jpg from hole 15.

## Ba Na Hills (bnh), hidden Vietnam section (Dec 26)
- OSM GC way 1120439042, origin 16.0128,108.0540, extents [-950,950,-900,900], DEM terrarium.
- Teefit moved tees 169-531 m, so the pre-teefit geo was restored. Plays within ~10 yds of the card except 8, 16, 17.
- OSM had only 1 green and 1 fairway: pipe/aug.py (general version of phs_aug) added oval greens + fairways from hole lines, then capgreens, then trees cleared off holes (6,076 left).
- Card: Black/Yellow/Blue/White, Blue default. Night golf/floodlights not modeled.
- Hoiana Shores, Legend Da Nang Norman, Laguna Lang Co: no hole routing in OSM. Need routing packages or hand tracing.
- Dec 26: GFIT was stale on bnh (1 fit for 18 greens) and phs (5 for 19), so added greens took the wrong height. pipe/refit.py re-measures; run it after adding greens, then capgreens.

## Poppy Hills (ppy), Northern California after spy (Dec 26)
- OSM holes by id (/tmp/ppy_ids.json; Spyglass holes nearby are the named 6887941xx ones). Origin 36.5824,-121.9384, extents [-700,450,-650,1150].
- Card Black/Blue/White/Orange/Green, Blue default. Teefit moves 7-68 m kept.
- Trees: canopy_trees (100, 6 m, reach 90) = 12,945; strict version saved in pipe/ppy_trees_strict.json.
- Look: hqLook overcast, muted grade, softer sand, ocean in the far ring.
- Hosted copy hit its 256 MiB cap on Dec 26. Recompressed 14 aerials >2.4 MB to q82 (originals in pipe/orig_jpg). ~4 MB headroom left; next course needs more room (q80 on all large aerial/mid/far frees ~16 MB).

## Poppy Ridge (prg), Northern California after ppy (Dec 26)
- New 2025 18-hole layout. OSM has old and new holes; new ones are the 15731xxxxx ids plus hole 1 = 688534908 (/tmp/prg_ids.json). Aerial already shows the new layout.
- Origin 37.6516,-121.6849, extents [-320,820,-580,870]. Teefit fixed short lines on 14 and 17; hole 5 move reverted.
- Card Orange/Blue/White/Gold/Green, Blue default. 11 trees (open grassland). desert native + muted grade.
- Freed 10.4 MB more by recompressing 53 aerial/mid/far photos >900 KB to q80 (originals in pipe/orig_jpg).

## We-Ko-Pa Cholla (wkc), Arizona after wkp (Dec 26)
- OSM golf:course:name "Cholla". Origin 33.58354,-111.6961, extents [-840,840,-960,960]. Card Cholla/Purple/Composite/White/Green, Purple default. Hole 15 tee move reverted.
- Copied wkp look, but: far backdrop extended to 16 km (big_far.py, 200 m grid; old 7.2 km saved in pipe/wkc_far_7k.*), fog [3000,40000,26000] + hqCoolFog so real ridges show, and the drawn peaks removed (they showed as a white cutout once the fog thinned).
- Saguaro (wkp) still has the old 7.2 km backdrop and default fog, so its horizon is flat. Same fix would apply (+~1.3 MB hosted).
- Aerial/mid saved at q80.

## Wolf Creek (wcm), new Nevada section (visible) after Arizona (Dec 26)
- OSM holes have no par tags: ids 697659660..697660172 (/tmp/wcm_ids.json). Origin 36.83721,-114.05743, extents [-720,720,-900,900].
- Card from Jeff's pack (GolfPass): Challenger/Champions/Masters, Champions default. No hole handicaps found, so si is all 0 (the game hides Hcp when 0).
- Teefit moved 9 back 82 m and 12 forward 73 m to match the card; checked on the aerial. Hole 6 move reverted.
- Look: wkc-style desert, 16 km backdrop (big_far), long cool fog. Aerial/mid/far warmed toward red rock (non-grass pixels R*.97 G*.78 B*.68); originals in pipe/wcm_orig.
- Nevada title card heroes/nv.jpg from hole 12.

## Dec 26: course data packs
- build.py also writes data/K.z.json = {"z": base64 of gzip(data/K.json)}. getPack loads it via DecompressionStream and falls back to the plain .json. (A first try with binary .pack files failed: the hosted copy serves unknown types as downloads that public-link visitors cannot fetch.)
- OFFLINE_FILES lists only .z.json. 36 MB of json -> 18.3 MB.
- Hosted copy: plain .json removed, .z.json uploaded (no plain fallback there). GitHub Pages keeps both.
- Backups of the pre-change build.py/game.js in pipe/*_prepack.*

## Troon North Monument (tnm), Arizona after wkc (Dec 26)
- OSM golf:course:name "Monument Course" (Pinnacle Course right next to it is also tagged). Origin 33.74327,-111.86190, extents [-1540,1540,-830,830].
- Card from the 2023 scorecard in Jeff's pack: Black/Gold/Silver/Copper/Jade, Gold default. Flyover graphics show older yardages on 3, 9, 14; the card numbers are used.
- Copied the wkc look (16 km backdrop, long cool fog, no drawn peaks) with a paler desertColor. Aerial/mid/far at q80. 9,384 trees.

## Bayonet (byn), Northern California after ppy (Dec 26)
- OSM hole refs are "Bayonet - N" (renamed to N in byn_feat.json before running run.sh with @ids). Origin 36.63226,-121.82053, extents [-900,900,-740,740].
- Card Black/Blue/Combo/White/Red, Blue default. Fit within 18 yds; tees moved <=17 m.
- Trees: canopy_trees (100, 7 m, reach 80) = 7,562; strict version in pipe/byn_trees_strict.json. Ocean in the far ring; muted grade.
- Space: all mid/far backdrops recompressed to q70 (freed 21.5 MB; originals in pipe/orig_jpg). New courses: aerial q80, mid/far q70.

## Ventana Canyon (pending)
- OSM has only ONE Ventana 18 (ids 834745633..650, pars 4,5,4,4,3,4,5,3,4 / 4,4,5,3,4,4,3,4,5) = the Canyon Course. The Mountain Course is not mapped. Card for Mountain saved as 'vcm' in cards_wa.json; Jeff asked whether to send a routing package or hand-trace.

## Black Horse (bkh), Northern California after byn (Dec 27)
- OSM holes 1558725236..253 (refs 1-18, no course name). Origin 36.62766,-121.82127, extents [-880,880,-800,800]. First elev try failed (USGS DEM image); rerun worked.
- Card Black/Blue/Combo/White/Red, Blue default. Fit within 8 yds after a 22 m tee move on 7.
- Copied byn look; canopy_trees (100, 7 m, reach 80) = 4,960. Aerial q80, mid/far q70.

## Dec 27: Monterey Peninsula section
- New section ['Monterey Peninsula', pb, spy, spb, cyp, ppy, byn, bkh] placed before Northern California (now prg, hmo, pt, yd, nw). spb and cyp moved out of Central Coast & Ojai. Title cards: Monterey Peninsula keeps mb.jpg (Pebble); Northern California gets heroes/nc.jpg (Half Moon Bay Ocean, 18th).

## Dec 27: Wolf Creek moved into Las Vegas (hidden, 'intl'); Nevada section and heroes/nv.jpg removed.

## Ventana Canyon Mountain (vcm), Arizona after tnm (Dec 27)
- Built from Jeff's routing package (copy in /home/claude/vcm_pkg/routing.geojson): pipe/vcm_feat.py drops OSM holes (they are the Canyon Course), adds the 18 lines (ids 7000000001+), the package's green/fairway/bunker/water polygons, and a 12 x 9 m tee box at each distinct tee point. OSM's raw features are in pipe/vcm_feat_osm.json.
- Built with pipe/run_noteefit.sh (run.sh minus teefit/revert): the package's lines are traced from the yardage book and 4, 5, 7, 12, 14, 18 are well short of the card on purpose; teefit would drag tees onto roads.
- New course option `cardYards: 1` (game.js): the header and fly card show the card yardage for the active tee (holeYds), and when the back-tee card is longer than the line, forward tees go at the card ratio along the line (teeLine). Only vcm uses it.
- Card Black/Gold/Silver/Turquoise/Copper, Gold default. 16 km backdrop (Catalinas, 2,777 m), tnm look. Origin 32.3208,-110.8435, extents [-800,800,-950,950].
- Also fixed tnm place: Scottsdale, AZ (was Fort McDowell, copied from wkc).
- Canyon Course: OSM has it (ids 834745633..650), so it needs no package.

## Sand Canyon look from Jeff's photos (Dec 29, Mountain 8 green and 9)
- Origin 34.4108, -118.4089 (worked out from OSM; not recorded before). 16 km backdrop via big_far (max 1,635 m). Old 7.2 km far, mid and aerial in pipe/sc_far_7k/.
- Hills recolored from golden to olive-gray chaparral: far and mid fully, aerial non-turf pixels only (grass mask on g-r and g-b).
- All three nines: noGold, chapHills, washFill olive, nativeGrassTint [0.62,0.64,0.5], mustard 0, fog [3000,40000,26000] + hqCoolFog, grade 'saturate(0.82) brightness(0.9) contrast(1.06)'.
- Tried hqLook 'overcast' (Jeff's photos are a stormy day): reads as flat white fog, so kept the sunny sky.
- **Whistling Straits (Dec 29, Jeff's photo of 17):** the Esri aerial is dormant/winter, so the dunes read as bleached tan. Recolored aerial (q80) and mid (q70) non-grass, non-water, non-sand pixels toward fescue olive-green; originals in pipe/wss_orig/. Tried juniper clumps from the aerial on 17 but they rendered beyond the green, so removed.
- **Sand Canyon dry pond (Dec 29, per Jeff):** no water at Mountain 1's tee or beside 9's green, just tall reeds. Dropped the A pond at about (253, 40) from geo_scm/scv/scd (originals in pipe/geo_sc*.txt) and added reed rings (outline, 0.68x, 0.36x) as extras on scm holes 1 and 9.

## Thailand section (Dec 30): new hidden section ['bm','pv','ph','srl','nik','sbs'], hero heroes/th.jpg (Santiburi 9)
- Jeff asked for Nikanti, Black Mountain, Springfield and Santiburi; Pineapple Valley and Palm Hills (also Thailand) moved too. International keeps fuji, kw, jp, ta, bs, lof.
- Outside the US the elevation needs DEM=terrarium (run.sh does not set it): `DEM=terrarium bash pipe/run.sh ...`.

## Santiburi Samui (sbs)
- OSM has all 18 holes (one course). Origin 9.56044, 99.97317, extents [-900,900,-760,760]. Esri has no imagery at 0.6 m here (grey "map data not available" tiles), so the aerial is 1.2 m/px.
- Sea to the north: ocean { level: 0.5 }, seaZ 1. noGold; far/mid recolored to jungle green (originals pipe/th_orig/).
- Coconut palms: 26 trees per hole (18-55 m off the line) swapped for 'palms' coconut extras on that hole; originals in pipe/sbs_trees_orig.json.
- Card Gold/Blue/White/Red, Blue default.

## Springfield Royal (srl), A Mountain + B Lake, hand traced
- OSM has only the course outlines (A, B, C) and lakes: no holes, greens, tees or bunkers. Routing traced from the Esri aerial: pipe/srl_route.json (tee, bend, green per hole), converted by pipe/srl_feat.py (17 x 13 m green ellipses, tee boxes for each set by card ratio along the line, 36 m fairway corridors on par 4/5). Built with run_noteefit.sh "@ids".
- Mountain is the north block (dry in the Esri image), Lake the south block with the reservoirs; Lake 9 ends on the island green by the clubhouse, Lake 5 is the par 3 over the lower lake. The west holes along the highway were assigned to Lake 1-2 by length; they may actually be the C (Valley) nine.
- No bunkers (aerial detection picked the concrete lake rims, not the sand). Mountain turf greened along the hole corridors (original pipe/srl_aerial_orig.jpg). cardYards: 1. Origin 12.70881, 99.87086, extents [-1250,1250,-950,950].

## Arizona National (azn), Arizona after vcm (Dec 30)
- OSM has all 18 holes. Origin 32.30307, -110.78088, extents [-860,860,-620,620]. Card Black/Blue/White/Teal, Blue default; hole 10 is the men's par 4.
- 16 km backdrop (big_far, max 2,778 m). Far/mid desaturated toward gray rock (far original pipe/azn_far_orig.jpg); noGold, desertColor rgba(150,146,134,0.7), grade. The near foothills still render warmer than Jeff's photos.
- Ventana Canyon (vcc) NOT built: not enough room for a full separate course after azn. OSM has 13 of its 18 holes (missing 3, 4, 5, 6, 13); its holes reach x -960..874 in the vcm frame, past vcm's aerial [-800,800], so sharing vcm's pack means rebuilding vcm's aerial/elev/trees larger.
