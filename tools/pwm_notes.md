# PGA West Mountain (pwm): how the routing was traced

OpenStreetMap has no hole lines here, only the lakes and two rows of tee boxes. The Citrus Club relations come from TIGER and are rough.
The routing was read from the satellite photo, Jeff's Terminator Golf pack (golfer and drone stills, Dec 14 2026) and the resort's
hole diagrams (laquintaresort.com Mountain-Course-Hole-N-1.jpg). Those diagrams were read in Chrome as pixel statistics, which gave
the water side per hole: 2 left, 3 left near the tee, 6 right, 7 right, 9 left near the green, 12 right; no water on the others.

Origin: lat 33.6866, lon -116.3161. Hole lines are in tools/mk_pwm.py (HOLES), tee then bends then green centre.

Confident:
- 1: east from the clubhouse into the morning sun, lake on the left, long diagonal bunker mid fairway, OSM green.
  The OSM tee row north of the northeast lake (x 366..458, y -340) is not hole 1. It is probably a Dunes hole.
- 2: OSM tee row, west over the long lake.
- 6: north up the narrow strip between the rock spur and the pond's west bank (pond right, mountain left).
- 7: from the rocks above the pond, south down the pond's east side (the long sand strip on the near bank).
- 14: north up the east arm of the cove past the pot bunkers, wash on the left, green at the top.
- 15: south down the west arm along the mountain to a green ringed by sand.
- 16: downhill desert carry from the rocks (Black tee near -455,392) to the green at about -374,272.
- 17: south between the homes (left) and the mountain (right).
- 18: from the rocks above the pond east past the homes to the green west of the big lake.

Best reading, ask Jeff:
- 3, 4, 5, 8: 3 plays southwest toward the south mountain, 4 is the par 5 west along the mountain into the cove green,
  5 is the short par 3 north out of the rocks, 8 runs east past the big waste bunker.
- 10 to 13 through the housing (10 northwest from the clubhouse, 11 north between the house rows, 12 northeast with the
  pond right, 13 the par 3 west).
- Greens are mostly 30 x 24 m ovals snapped to the flattest turf near the traced centre (1 m USGS lidar).

Fixes in the data: tools/teeridge.py fills dips between tee pads; green slopes are capped at 4% (capgreens).
Houses are detected from roofs in the photo (tools/roofs.py), kept 35 m from tees and at most 30 m long.
