# Stellarium dome loops (extra set for the Winter Ball, Fri Dec 4 2026)

Three more fulldome loops, rendered with **Stellarium 24.3** (the Ubuntu 25.04 package) through
its scripting engine. They complement the hand-built loops in `../` and use the **same dome
convention**:

- 2048 x 2048, 30 fps, H.264 High (level 5.1), yuv420p, MP4, no audio, CRF 16.
- 180° equidistant fisheye (Stellarium "Fisheye" projection, FOV 180°, disk viewport),
  disc centre = zenith, disc edge = horizon.
- **Top of the image = front of the dome. Front = south** for the two Earth-sky movies,
  so in the file S is at the top, N at the bottom, **E at image right, W at image left**,
  exactly like `01_tonights_sky_cambridge.mp4` (checked against Stellarium's own cardinal
  labels, which are drawn in movies A and C).
- 1.5 s fade in from black and 1.5 s fade out to black, so they loop and mix with the others.
- `preview/*_preview_1080.mp4`: 1080 x 1080 copies for a laptop or phone.
- `stills/*_f01125.png`: the middle frame of each movie at full resolution. `contact_sheet.jpg`: frames at
  10/30/50/70/90% of each movie.

| File | Length | What it shows |
|------|--------|---------------|
| `A_sunset_to_night_cambridge.mp4` | 75 s | Cambridge MA (42.36 N, 71.09 W), Fri Dec 4 2026, **4:15 pm to 7:30 pm EST** (~156x). The Sun has just set (4:11 pm) in the WSW, the glow fades through civil (ends 4:43), nautical (5:18) and astronomical twilight (5:52), Saturn appears high in the south, then the stars and the Milky Way (Cygnus–Cassiopeia–Perseus arch) come out. Atmosphere and the stock "Guéreins" landscape (trees/fields at the rim) on, planet labels and N/E/S/W on. **Front = south.** |
| `B_jupiter_from_io.mp4` | 75 s | **"A day on Io"**: the observer stands on Io at the point that always faces Jupiter, so Jupiter hangs at the zenith (~19° across). One full Io orbit (42.46 h, Dec 5 00:30 UT onward) in 75 s: Jupiter spins four times, goes from full through crescent to new as the Sun crosses the sky, the Sun passes behind Jupiter (Io in eclipse) and Europa, Ganymede and Callisto drift by. No atmosphere, no landscape, no labels. Front has no meaning here; the Sun's path runs across the dome. |
| `C_constellation_art_winter.mp4` | 75 s | Constellation art + stick figures + names (Stellarium's default "Modern" Western sky culture, art by Johan Meuris) over Cambridge, **9:00 pm Dec 4 to 2:00 am Dec 5 EST** (240x). Orion, Taurus, Gemini, Auriga and Canis Major climb from the east into the south; Pegasus and Andromeda set in the west; Jupiter (rises 9:53 pm) and Mars (10:23 pm) come up in the east. Atmosphere, landscape, Milky Way, N/E/S/W on. **Front = south.** |

## Long versions (240 s)

Same settings, orientation (front = south at top, E at image right), 1.5 s fades, encode and
licences as the 75 s loops; only the time span and speed differ, so the motion is slower.
Previews in `preview/*_long_preview_1080.mp4`, middle frames in `stills/*_long_f03600.png`,
and a second contact sheet `contact_sheet_long.jpg`.

| File | Length | Span | Speed |
|------|--------|------|-------|
| `A_sunset_to_night_cambridge_long.mp4` | 240 s | Dec 4, 4:15 pm to 9:00 pm EST | ~71x (75 s version: ~156x) |
| `B_jupiter_from_io_long.mp4` | 240 s | one Io orbit (42.46 h) from Dec 5 00:30 UT | ~637x; Jupiter turns once a minute (75 s version: ~2040x) |
| `C_constellation_art_winter_long.mp4` | 240 s | Dec 4 7:00 pm to Dec 5 5:00 am EST | 150x (75 s version: 240x) |

Notes on the long versions:
- No azimuth drift was added. The sky turns 71° (A), 150° (C) and a full 360° (B, as Io
  orbits) during the movie, so no scene sits still. A drift would also move "front = south"
  in A and C away from the convention shared with the other loops.
- A: the sky looks fully dark from about 30% in (5:40 pm; astronomical twilight ends 5:52 pm),
  so the last ~2.5 min are a slowly turning night sky with the Milky Way (it turns ~45° in
  that time) while Saturn sinks toward the southwest. If that feels too static on the dome,
  use the 75 s version or trim the long one. Jupiter rises only at 9:53 pm, after the end.
- C: Venus rises in the east at 3:17 am and the waning Moon (13% lit) at 3:46 am, so both
  appear at the east edge in the last ~40 s. Morning twilight starts at 5:17 am, after the end.
- Rebuild: `python3 winter_ball/stellarium/gen.py --long`, then `render.sh` and `encode.sh`
  on `{a,b,c}_long` as above.

## Simplifications / honest caveats

- **Light pollution:** A and C use Bortle class 3 (rural sky) so that the Milky Way shows.
  The real sky from Cambridge (Bortle 8–9) shows a few dozen stars and no Milky Way.
- **Landscape:** "Guéreins" is Stellarium's default panorama of a French village, not
  Cambridge. It is only a thin ring of trees and fields at the dome edge.
- **Exposure:** Stellarium's automatic eye adaptation was turned off so the brightness changes
  smoothly from frame to frame; the twilight sky is therefore a little darker than the eye
  sees it.
- **Io:** Stellarium puts the observer at Io longitude 0, latitude 0 (the sub-Jupiter point;
  checked: Jupiter sits at the centre of every frame). Jupiter's size, phases, moon
  positions and the eclipse come from Stellarium's ephemerides; Io's own sulphur-yellow
  ground is not shown (no landscape) since at 180° it would only be the dome edge.
- Stellarium labels are small (font 30–34 px on a 2048 master) and are drawn screen-upright,
  not turned to face the audience the way `../` labels are.

## How they were made

Stellarium was installed without root: `apt-get download stellarium stellarium-data` plus the
28 missing Ubuntu-archive Qt5/INDI/nlopt library packages, unpacked with `dpkg -x` into
`~/opt/stellarium/root` (not in this repo), and run through `~/opt/stellarium/run.sh`
(sets `LD_LIBRARY_PATH`, `QT_PLUGIN_PATH`, `STELLARIUM_DATA_ROOT`) under
`xvfb-run -s "-screen 0 2100x2100x24 +extension GLX"` (Mesa llvmpipe software GL; there is no
X server on the GPU). Window 2048 x 2048, GUI hidden, network plugins off.

The scripts are kept in `winter_ball/stellarium/` in this repo:
- `gen.py` writes one `.ssc` Stellarium script per movie (`a`, `b`, `c`). Each script sets
  the view to alt 89.99°, az 0° (S at top), fisheye 180°, and then for every frame sets the
  Julian day (`core.setJDay`) and saves `core.screenshot` as `fNNNNN.png`.
- `render.sh SCRIPT SUFFIX` runs Stellarium headless on that script (one user dir per movie
  so they can run in parallel). About 0.7 s per frame each with all three running at once
  (software GL); the three movies took ~25–30 min together on oreo.
- `encode.sh FRAMEDIR NAME` makes the master, the 1080 preview and a still with ffmpeg.
  The PNG frames were deleted after encoding.

## Credits and licences

| What | Used in | Licence |
|------|---------|---------|
| Stellarium 24.3 program (stellarium.org) | all | GPL-2.0-or-later. Only its rendered output is used; nothing of Stellarium is redistributed here. |
| Stellarium graphics in general (Debian `stellarium-data` copyright: `Files: *`, Fabien Chéreau et al.; CREDITS 4.1) — incl. the "Guéreins" landscape by Fabien Chéreau | A, C | GPL-2.0-or-later |
| Constellation art, "Modern" sky culture, by **Johan Meuris** | C | **Free Art License** (CREDITS 4.12; sky culture `info.ini`: "CC BY-SA 4.0 + Free Art License"). Free to show and copy with credit; derivatives under the same licence. |
| "Modern" sky culture lines and names | C | CC BY-SA 4.0 (Stellarium team) |
| Milky Way panorama by **Axel Mellinger** (Univ. Potsdam) | A, B, C | "Modify and redistribute this image if proper credit to the original image is given" (CREDITS 4.6) |
| Jupiter texture by **James Hastings-Trew** (Cassini data) | B | "free to download and use as source material or resource in artwork or rendering" (CREDITS 4.5a) |
| Galilean moon textures (Europa, Ganymede, Io) by Oleg Pluton; Callisto by John van Vliet / RVS | B (moons are a few pixels) | CC BY 4.0; Callisto CC BY-SA (CREDITS 4.5c, 4.5k) |
| Galilean-moon and Jupiter positions, eclipse | B | computed by Stellarium (checked by eye: the Sun disappears behind Jupiter's night side for a few seconds near 40% of the movie, then reappears at the other limb) |
| Star catalogues (Hipparcos, Tycho, Gaia via Stellarium), planetary theories (VSOP87, etc.) | all | data, as distributed with Stellarium |

Credit line to show if the movies are shown beyond the event or posted:
"Rendered with Stellarium (stellarium.org, GPL). Constellation art: Johan Meuris (Free Art
License). Milky Way: Axel Mellinger. Jupiter map: James Hastings-Trew." Because the art is
Free Art License and the sky-culture data CC BY-SA, movie C should be shared under a
compatible copyleft licence (CC BY-SA 4.0 / Free Art License) if it is distributed.

## Orientation doubt

Same as `../README.md`: the masters use the front-at-top, east-at-image-right convention
of the hand-built loops, which matches the `--mirror` output of `flat_to_dome.py`. If
`00_orientation_test.mp4` shows mirror writing on the real dome, flip these the same way
(`ffmpeg -vf hflip`). For movie B there is no front, but the same flip applies.

## v2 (Dec 1 evening)
- More visible stars: Bortle 1 sky, StelSkyDrawer absolute star scale 1.6, relative 1.25 (about 3-4x more stars seen at dome size). Files `*_long_v2.mp4`.
- Sunset (A) and constellation art (C) now use a custom "Harvard Bridge" landscape: MIT/Cambridge to the north, Back Bay to the SSE, open river to the west where the sun sets. Building heights exaggerated about 2x so they read on the dome.
- Landscape photo credits (CC BY-SA 4.0): "Cambridge skyline November 2016 panorama" and "Boston skyline from Cambridge November 2015 panorama 1" by King of Hearts, Wikimedia Commons. Sky removed and composited into a 360-degree panorama. The composite is a derivative and is likewise CC BY-SA 4.0.
