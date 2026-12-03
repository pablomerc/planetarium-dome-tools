# Winter Ball dome loops: "Under the Geminids" (Fri Dec 4 2026, MIT Media Lab)

These are short fulldome movies for the MKI portable planetarium (Starlab-style inflatable
dome). They play on a loop between the live shows. Every movie fades in from black and
out to black, so any playlist or loop order runs smoothly.

All masters: **2048 x 2048, 30 fps, H.264 High profile (level 5.1), yuv420p, MP4, no audio**.
Each is a 180° azimuthal-equidistant (equidistant fisheye) dome master: disc centre =
zenith, disc edge = horizon, **top of the image = front of the dome**.

| # | File | Length | What it shows |
|---|------|--------|---------------|
| 0 | `00_orientation_test.mp4` | 20 s | Test card: FRONT / LEFT / RIGHT / BACK, elevation rings every 10° (20° and 55° bright). **Play this first on the real dome** (see below). |
| 1 | `01_tonights_sky_cambridge.mp4` | 75 s | The real sky over Cambridge MA (42.36 N, 71.09 W), Fri Dec 4 2026, 7:00 pm to midnight EST, sped up about 250x. It holds 2 s at 7 pm and 3 s at midnight. Stars to mag 5.5, sized and coloured by brightness and B–V. All 88 constellation figures are drawn faintly; Orion, Taurus, Gemini, Cassiopeia, Ursa Major and Perseus are labelled and brighter. The Pleiades and 11 bright stars are labelled. Saturn is up all evening; Jupiter rises at 9:53 pm and Mars at 10:23 pm. N/E/S/W on the horizon, a running clock, and 5 short captions. **Front = south.** |
| 2 | `02_under_the_geminids.mp4` | 75 s | Geminid peak night, Sun Dec 13 2026, 11:00 pm to 12:15 am EST, at 60x (1 s = 1 sky minute). Meteors stream from the radiant near Castor (RA 7h28m, Dec +32.5°) at dark-sky peak rates: ZHR 150 x sin(radiant altitude), with magnitudes drawn for population index 2.6. About 145 meteors in the movie, a handful of them bright. Captions cover Phaethon, 35 km/s and the rates. The Moon (21% crescent) sets about 8:30 pm, so the night is moonless. **Front = south.** |
| 3 | `03_solar_system.mp4` | 62 s | The eight planets around the Sun, seen from above the solar system's north pole (counter-clockwise). True heliocentric longitudes from DE421, starting Dec 5 2026 0h UT, at 1 s = 20 days (about 3.4 years in total). Distances are log-scaled, sizes are not to scale and the background stars are decorative. The captions say so. Earth starts at the front. |
| 4 | `04_star_trails_polaris.mp4` | 60 s | "The Turning Earth": 6 s of the still sky, then 12 hours (6 pm to 6 am, Dec 4–5) of star trails building up around Polaris in 40 s, then a 14 s hold. Real stars to mag 4.8. **Front = north** (Polaris is 42° up, in front of the audience). |

Other files:
- `preview/*_preview_1080.mp4`: the same masters downscaled to 1080 x 1080 for checking on a phone or laptop.
- `stills/*.png`: full-resolution frames of each movie, for checking.
- `*_frametimes.json`: the local time shown in every frame of movies 1 and 2, used by `winter_ball/verify.py`.
- `CREDITS.md`: data sources and licences.

To rebuild: `cd ~/projects/planetarium-dome-tools/winter_ball && OMP_NUM_THREADS=1 ../.venv/bin/python sky_show.py tonight` (also `geminids`, plus `solar_system.py`, `star_trails.py` and `orientation_test.py`). Each takes about 5–20 minutes on oreo. The data lives in `resources/sky/`, which git ignores: `hygdata_v41.csv` (github.com/astronexus/HYG-Database, `hyg/CURRENT/`), `stellarium_modern_index.json` (Stellarium repo `skycultures/modern/index.json`) and `de421.bsp` (downloaded automatically by skyfield).

## Orientation: please check on the real dome

The masters follow the standard domemaster handedness: the image is the dome **as seen
from inside**, but rotated so that the front is at the top. In the file, the FRONT caption
appears upside-down and BACK reads normally; that is expected. For the sky movies (front =
south), **east is on the audience's left when they face the front**, which is correct for
people looking up. Rotate any sky master by 180° and you get an ordinary N-up, E-left
star chart.

One caution: `flat_to_dome.py` in this repo, run *without* `--mirror`, writes the opposite
handedness. These movies match its `--mirror` output.

On the dome, before the event:
1. Play `00_orientation_test.mp4`. Stand facing the word FRONT.
2. If FRONT/LEFT/RIGHT read normally and LEFT is on your left, everything is correct.
3. If the words are mirror-written, the projector chain flips the image. Make flipped copies:
   `for f in 0*.mp4; do ffmpeg -i "$f" -vf hflip -c:v libx264 -crf 16 -preset medium -pix_fmt yuv420p -movflags +faststart "flipped_$f"; done`
4. If the words read normally but FRONT is not where the audience faces, nothing needs
   changing: either sit people facing FRONT or rotate the projector or the playback setting.
   The sky stays correct under rotation.

## Playing on the Starlab laptop (best inference: not tested on the hardware)

- **What Pablo's repo implies:** his tools write square fisheye masters at 2160 x 2160
  (videos) or 2048 x 2048 (stills), 30 fps, H.264 (`avc1`) MP4, no audio, front at top.
  He presumably played those successfully, so this format is the best evidence. These
  masters match it except at 2048 rather than 2160.
- 2048 x 2048 / 30 fps H.264 is also the common "small dome, direct playback" format
  (for example NOIRLab/ESO publish their fulldome clips that way). Older Digital Starlab
  units are listed as playing a 1024-circle QuickTime MOV, or sliced MPGs. If the laptop
  stutters, make a 1024 version:
  `ffmpeg -i IN.mp4 -vf scale=1024:1024:flags=lanczos -c:v libx264 -crf 18 -pix_fmt yuv420p OUT_1024.mp4`
- **Starry Night:** its dome edition can play fulldome video (domemaster) files through
  its own video or "fulldome movie" playback. I could not confirm the exact menu or the
  accepted formats from documentation. If it will not take the MP4s, play them full-screen
  in VLC (fullscreen, loop, no on-screen text: `vlc --fullscreen --loop --no-osd --no-video-title-show 0*.mp4`)
  on the projector output. The projector's fisheye lens then does the work, because the
  master is already in fisheye format. Check that the disc fills the dome: the projector
  output is probably 16:9 (e.g. 3840 x 2160 or 4096 x 2160), so the square master
  letterboxes with black at the sides, which is what a fisheye projector expects.
- No audio track. Add music with ffmpeg if wanted.

## Accuracy checks done (see `winter_ball/verify.py`)

- Projection maths: asserted S at top, E at image right (viewer's left), and an exact
  pixel ↔ (alt, az) round trip.
- Positions: for every saved still, planets, the Moon and 10 bright stars were recomputed
  with an independent skyfield call (`observe().apparent().altaz('standard')`) at that
  frame's exact time. Results are in the section below.
- Rise times in the captions come from skyfield almanac: Jupiter 9:53 pm, Mars 10:23 pm,
  Moon 3:46 am (13% lit) on Dec 4–5 2026. On Dec 13 2026 the Moon is a 21% crescent that
  sets about 8:30 pm; new Moon is Dec 8.

Verification result (2026-12-01; full table in `verify_log.txt`):

| Check | Result |
|-------|--------|
| Cardinal points in the master (front = S) | S top (1023, 0), E right (2047, 1023), N bottom, W left. Asserted by `verify.py` |
| Pixel ↔ (alt, az) round trip | < 0.01 px |
| Renderer's fast star path vs a full skyfield `altaz('standard')` (10 bright stars x 7 stills) | max 0.06 arcmin |
| Rendered star/planet centroid in the PNG vs skyfield's position (80 body-frames) | max 0.8 px (0.07°); planets ≤ 0.4 px |
| Example: 01 at 7:10 pm | Saturn alt 48.4°, az 175.4° (S); Jupiter −25°, Mars −29° (not yet risen); Moon −59° |
| Example: 01 at 11:23 pm | Jupiter 15.9° / 86° (E), Mars 10.4° / 82°, Saturn 21.9° / 250° (WSW) |
| Example: 02 at 11:38 pm Dec 13 | Castor 62° up at az 101°; Jupiter 25° / 95° |

The orientation test card was checked by eye in the still (FRONT is upside-down at the
top of the file, LEFT is at image right, BACK reads normally at the bottom). That is the
expected look of a front-at-top domemaster.

## Known simplifications / uncertainties

- The Moon is not above the horizon in any movie (on Dec 4 it rises at 3:46 am), so the
  phase renderer in `sky_show.py` is never visible. A caption gives the moonrise instead.
- Constellation lines and stars use one apparent place computed at mid-movie and then
  rotated by sidereal time. The error is under an arcminute (see the table).
- Refraction uses the Bennett formula for stars and lines and skyfield's standard model
  for planets. Extinction near the horizon is a cosmetic dimming only.
- Movie 2: the meteor rates assume a dark site with limiting magnitude 6.5. From Cambridge
  you would see far fewer, and the caption says "Dark sky". The radiant is fixed (its
  drift is about 1°/day). Meteor lengths (6–30°) and durations (0.35–0.8 s, shown in real
  time) are typical, not measured.
- Movie 3: planets are drawn on circles at mean distance (log scale) at their true
  longitude. Eccentricity is ignored in the drawing.
- Text sits at 20–40° elevation toward the front; the clock is at 20°. Planet, star and
  constellation labels are small and oriented to read upright for someone facing that part
  of the sky.
- Not done: movie (e), the "zoom out" to galaxies. It was skipped to keep the time budget
  and to avoid image-licence questions.
