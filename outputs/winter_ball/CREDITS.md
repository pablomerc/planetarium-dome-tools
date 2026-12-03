# Credits and licences — Winter Ball dome loops

Every movie here is computer-rendered from the code in `winter_ball/` of
`~/projects/planetarium-dome-tools`. There are **no photographs, logos or third-party images**
in any movie.

| What | Used for | Source | Licence / terms |
|------|----------|--------|-----------------|
| HYG star database v4.1 (Hipparcos + Yale BSC + Gliese compilation, D. Nash / astronexus) | star positions, magnitudes, B–V colours, proper names | https://github.com/astronexus/HYG-Database (`hyg/CURRENT/hygdata_v41.csv`) | CC BY-SA 4.0 (attribution: "HYG Database, astronexus.com") |
| Stellarium "modern" sky culture: constellation stick figures | constellation lines (HIP star pairs) and Latin names | https://github.com/Stellarium/stellarium/blob/master/skycultures/modern/index.json | Text and data CC BY-SA 4.0 (per that sky culture's `description.md`); Stellarium illustrations were **not** used |
| JPL DE421 planetary ephemeris | Sun, Moon, planets: positions, Moon phase, rise times | NASA/JPL via skyfield (`de421.bsp`) | US government work, public domain |
| skyfield (B. Rhodes) | astronomy computations (apparent places, alt/az, refraction, almanac) | https://rhodesmill.org/skyfield/ | MIT |
| Geminid radiant (RA 112°, Dec +32.5°), ZHR 150, population index r = 2.6 | meteor radiant and rates in movie 02 | International Meteor Organization (IMO) meteor shower calendar / working list | facts, not copyrightable; cite IMO |
| Phaethon as Geminid parent; 35 km/s entry speed | caption in movie 02 | standard values (IMO; NASA) | facts |
| Planet periods (Mercury 88 d … Neptune 164.8 yr) | caption in movie 03 | standard values | facts |
| Noto Sans (Google) | all captions and labels | system font `/usr/share/fonts/truetype/noto/` | SIL Open Font License 1.1 |
| ffmpeg / libx264 | encoding | ffmpeg.org | LGPL/GPL tools (used, not distributed) |
| Decorative background stars in movie 03 | scenery only | random numbers (not a real star field) | n/a |

ShareAlike note: the HYG and Stellarium data are CC BY-SA 4.0, so the movies are arguably
adapted works of that data. If these movies are ever posted or distributed beyond the
event, credit "Star data: HYG Database (astronexus.com), constellation lines: Stellarium,
both CC BY-SA 4.0" and release the movies under CC BY-SA 4.0 as well.

## Code
The dome conventions follow Pablo Mercader-Perez's `planetarium-dome-tools`
(https://github.com/pablomerc/planetarium-dome-tools). That repository has **no licence file**,
so by default it is all rights reserved; none of its code is copied into `winter_ball/`.
Only the convention (square 180° azimuthal-equidistant master, centre = zenith, top = front)
was reused, re-implemented from scratch in `winter_ball/domesky.py`.

## Audio (show soundtrack, Dec 2026)
- Background music: generated for this show (winter_ball/show/ambient.py), no samples.
- "Juno Listens to Jupiter's Auroras" (Juno Waves, Aug 2016), University of Iowa, CC BY 3.0. https://space.physics.uiowa.edu/juno/audio/201608/jno-bKOM-16-240.html  (NASA/JPL-Caltech/SwRI/Univ. of Iowa)
- "Juno Records Jupiter's Bow Shock" (Juno Waves, Jun 2016), University of Iowa, CC BY 3.0. https://space.physics.uiowa.edu/juno/audio/201606/jno-bshock-16-176-0700-0900-blk.html
- "The Eerie Sounds of Saturn's Radio Emissions" (Cassini RPWS, 2003), University of Iowa, CC BY 3.0. https://space.physics.uiowa.edu/space-audio/cassini/SKR1
