# Winter Ball dome show: handoff (for Pablo and his Claude)

Branch `winter-ball-show`. Built Nov–Dec 2026 by Emma with Claude for the MIT Astrophysics Winter Ball (Fri Dec 4 2026, MIT Media Lab E14).

## What it is
One continuous ~11.5 min looping fulldome show, played like a show for someone lying down: one idea per beat (30–60 s), the camera always moving, seamless crossfades.
- Storyboard: `outputs/winter_ball/show/STORYBOARD.md`
- Host lines: `outputs/winter_ball/show/HOST_SCRIPT.md`
- Contact sheet of rough cut 1: `outputs/winter_ball/show/show_rough1_contact.jpg`
- Rough cut 4 (Dec 2 night, 11:52): Act II Jupiter section rebuilt (`perform.py` act2b4/act2c4, `compose_show.py --r4`): solar-system overview with orbit trails after leaving Earth, a dive to Jupiter while it spins (sim time driven per frame by a `Clock` thread so playback is deterministic), and one continuous camera move from the Great Red Spot out to Io. Chain: `winter_ball/show/rough4_chain.sh` then `rough4_finish.sh`. Gotcha: anchoring the camera on far-away Jupiter breaks Io's globe rendering up close; anchor on Io with `Aim='Jupiter'`.

Two outputs, `show_clean*.mp4` (no text, for a live host) and `show_captioned*.mp4`. The videos are too big for git (~1.8 GB each), so they are shared separately.

## Dome format (all segments must match)
- 2048×2048 fisheye (180°), 30 fps, black outside the disk, H.264 crf 17.
- Top of the image = front of the dome (south in the sky acts); image left = west (the viewer's right).
- Captions are billboarded with `domesky.Dome(2048, front_az=180).billboard(...)` and composited with `domesky.composite`.
- Orientation and mirroring still need checking on the real dome: `orientation_test.py`.

## Acts and tools
| Part | Content | Tool | Code |
|---|---|---|---|
| act1 (0–220 s) | Sunset over the Charles with the MIT/Boston skyline → Saturn → city lights off → Orion/Taurus/Gemini → Geminids | Stellarium (4 passes crossfaded, plus a meteor layer from `sky_show.py --meteors-only`) | `show/gen_act1.py`, `stellarium/landscape/` |
| act2a–c | Lift-off from Cambridge → Earth crescent → Jupiter → Great Red Spot → Io in front of Jupiter → Saturn | OpenSpace 0.22 | `show/perform.py`, `show/run_act.sh` |
| act3a–b | Sun shrinks to a star → Orion Nebula → Milky Way from above → SDSS cosmic web → edge of the map → home | OpenSpace 0.22 | same |
| assembly | Crossfades, captions, fades at the loop ends | Python + ffmpeg | `show/compose_show.py --acts 1,2,3 --tag _X` |

## How OpenSpace frames are made (deterministic)
1. `perform.py` performs an act in real time over the OpenSpace JSON API (localhost:4681, handshake first), streaming `setNavigationState` at 60 Hz plus `createPath` hops and property fades, while `sessionRecording` records.
2. `playback.py` strips the `createPath` lines and plays the recording back frame-locked at 30 fps, saving screenshots.
3. Gotchas: only one `*` per property wildcard; `setTime` needs SPICE format ('2026 DEC 05 03:00:00'); cast numpy values to float before putting them in Lua; OpenSpace 0.22 tends to crash when idle, so restart it before each act; the Orion Nebula proplyd/shock models look blobby close up, so turn them off.

## Stellarium notes
- v2 stars: Bortle 1, `setAbsoluteStarScale(1.6)`, `setRelativeStarScale(1.25)`.
- `harvard_bridge` spherical landscape: texture x=0 is azimuth 90° (E). The photos are Wikimedia Commons, CC BY-SA 4.0 (credits in `outputs/winter_ball/stellarium/README.md`).
- Screenshots need a user dir with `flag_allow_screenshots_dir`; copy an existing one.

## Open items (Dec 2)
- Polish pass: drop the faint-planet labels (Uranus by Taurus), move closer on Io, trim the empty stretches (~7:15 and ~9:30), land "…and home" on Earth.
- Audio: a quiet ambient bed plus NASA sonifications (Juno/Jupiter, Cassini/Saturn); clean version gets music only plus a separate audio file.
- Optional: an IllustrisTNG galaxy-cluster fly-through between the cosmic web and the edge of the map.

Paths are machine-specific (`/home/echickle/opt/...` for the OpenSpace and Stellarium installs). Adjust them for your machine.
