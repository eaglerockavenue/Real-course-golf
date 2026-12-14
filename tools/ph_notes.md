# Palm Hills build notes

- Origin LAT0/LON0 = centre of nominatim bbox of way 260244662 (lat 12.6411568..12.6554913, lon 99.9154181..99.9409714). KX = 111320*cos(lat0).
- OSM (no golf features, only course boundary C, water A, buildings U, roads R): /home/claude/ph_feat.txt (local metres).
- Elevation (terrarium): rc/ph_hi.pkl keys ph (X0 -1575, Y0 -900, 631x361, S 5), pmid (R 3000 S 50 N 121), pfar (R 7200 S 200 N 73).
- Aerial: rc/aerial/ph_g.png Google z18, 4200x2400 at 0.75 m/px, extent x -1575..1575, y -900..900. (ph_raw.png = Esri, blurrier.) Mid/far: aerial/ph_midraw.png (6 km square), ph_farraw.png (14.4 km).
- Crop helper: /tmp/phc.py x0 y0 x1 y1 out.jpg scale grid
- Hole diagrams (yardage book): https://www.palmhills-golf.com/wp-content/uploads/2025/03/c1.webp .. c18.webp
- Tees Blue/Yellow/White/Red. Blue: 401 507 194 408 361 364 547 175 402 | 432 162 552 393 384 174 574 441 416. White = the video card.
- Clubhouse: building with car park at (-300,300).
