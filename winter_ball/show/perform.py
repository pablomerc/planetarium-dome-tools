"""perform.py: perform an OpenSpace show act in real time while session-recording it.
The recording is then played back frame-locked at 30 fps (playback.py) for smooth, repeatable frames.
usage: perform.py act2|act3 <recording.osrectxt>"""
import sys, time, math
sys.path.insert(0, "/home/echickle/projects/planetarium-dome-tools/outputs/winter_ball/universe")
from osctl import OS
c = OS()
HZ = 60.0
def ease(s): s = min(1, max(0, s)); return s * s * (3 - 2 * s)
def lua(s): c.lua(s, ret=False)
def v(x): return "{%r,%r,%r}" % tuple(float(a) for a in x)
def nav(anchor, pos, up, pitch=0.0, aim=None):
    a = f", Aim='{aim}'" if aim else ""
    return f"{{Anchor='{anchor}'{a}, Position={v(pos)}, Up={v(up)}, Pitch={pitch!r}}}"
def stream(T, fn):
    """call fn(s) -> nav-state lua string for s in [0,1] over T seconds of real time"""
    t0 = time.time()
    while True:
        s = (time.time() - t0) / T
        lua(f"openspace.navigation.setNavigationState({fn(min(1, s))})")
        if s >= 1: break
        time.sleep(1 / HZ)
def path(target_nav, T):
    lua(f"openspace.pathnavigation.createPath({{TargetType='NavigationState', NavigationState={target_nav}, Duration={T}}})")
    time.sleep(T + 0.3)
def sph(lat, lon, r):
    la, lo = math.radians(lat), math.radians(lon)
    return [r * math.cos(la) * math.cos(lo), r * math.cos(la) * math.sin(lo), r * math.sin(la)]

# ---------- geometry ----------
CAM_LAT, CAM_LON = 42.36, -71.09
RE = 6371e3
north = [-math.sin(math.radians(CAM_LAT)) * math.cos(math.radians(CAM_LON)),
         -math.sin(math.radians(CAM_LAT)) * math.sin(math.radians(CAM_LON)), math.cos(math.radians(CAM_LAT))]
RJ = 71492e3; GRS_LAT, GRS_LON = -22.0, 245.0
RIO = 1821.6e3
Z = [0, 0, 1]

import numpy as np
def wp(n): return np.array(c.lua(f"return openspace.worldPosition('{n}')")['1'])
def wr(n):
    d = c.lua(f"return openspace.worldRotation('{n}')")['1']; return np.array([d[str(i)] for i in range(1, 10)]).reshape(3, 3)
def sun_lonlat(body, frm='Sun'):
    s = wp(frm) - wp(body); s /= np.linalg.norm(s); b = wr(body) @ s
    return math.degrees(math.atan2(b[1], b[0])) % 360, math.degrees(math.asin(b[2]))

def act2a():
    """Cambridge at night -> lift off -> Earth recedes, turning to its sunlit side -> out into space (80 s)"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 05 03:00:00')"); time.sleep(1)
    slon, slat = sun_lonlat('Earth')
    def s6(s):
        alt = 300 * (2.0e6 / 300) ** ease(s)
        pitch = math.pi * (1 - ease((s - 0.25) / 0.6))
        return nav('Earth', sph(CAM_LAT, CAM_LON, RE + alt), north, pitch)
    lua(f"openspace.navigation.setNavigationState({s6(0)})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    stream(40, s6)
    # S7: recede 2,000 km -> 400,000 km while swinging round to a gibbous, sunlit Earth (lat -5, lon = sun - 45)
    tlat, tlon = -5.0, slon - 45.0
    dlon = ((tlon - CAM_LON + 180) % 360) - 180
    stream(30, lambda s: nav('Earth', sph(CAM_LAT + (tlat - CAM_LAT) * ease(s), CAM_LON + dlon * ease(s),
                                         (RE + 2.0e6) * (1.5e8 / (RE + 2.0e6)) ** ease(s)), Z))
    # S8a: keep going until Earth is a dot (10 s)
    stream(10, lambda s: nav('Earth', sph(tlat, CAM_LON + dlon, 1.5e8 * (4e9 / 1.5e8) ** ease(s)), Z))

def act2b():
    """approach Jupiter (GRS sunlit at 11:10 UTC) -> GRS -> Io with Jupiter behind -> Saturn (~3 min)"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 05 11:10:00')"); time.sleep(1)
    def j(s_lon, s_lat, r): return nav('Jupiter', sph(s_lat, s_lon, r), Z)
    lua(f"openspace.navigation.setNavigationState({j(GRS_LON - 30, GRS_LAT, 80 * RJ)})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    # S8b approach 80 -> 6 R_J (20 s)
    stream(20, lambda s: j(GRS_LON - 30, GRS_LAT, RJ * 80 * (6 / 80) ** ease(s)))
    # S9 Jupiter fills the dome (30 s)
    stream(30, lambda s: j(GRS_LON - 30 + 22 * ease(s), GRS_LAT, RJ * 6 * (2.4 / 6) ** ease(s)))
    # S10 Great Red Spot (30 s)
    stream(30, lambda s: j(GRS_LON - 8 + 8 * ease(s), GRS_LAT, RJ * 2.4 * (1.3 / 2.4) ** ease(s)))

def act2c():
    """Io crossing in front of a full Jupiter (Sun behind the camera at this time), then Saturn (~75 s)"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 04 18:30:00')"); time.sleep(1)
    surveys(0)
    # Jupiter is at Io-frame lon 0; Sun at ~lon 190 now, so sit on the anti-Jupiter side, a little off-axis
    def io(s):
        r = RIO * 9 * (5 / 9) ** ease(s)
        lon = math.radians(200 - 8 * ease(s))
        return nav('Io', [r * math.cos(lon), r * math.sin(lon), 0.08 * r], Z)
    lua(f"openspace.navigation.setNavigationState({io(0)})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    stream(35, io)
    # S12 Saturn from the sunlit side, rings lit (40 s)
    RS = 58232e3
    slon, slat = sun_lonlat('Saturn')
    clat = -25.0 if slat < 0 else 25.0
    def sat(s): return nav('Saturn', sph(clat * (1 - 0.25 * ease(s)), slon + 35 - 20 * ease(s), RS * 4.0 * (2.6 / 4.0) ** ease(s)), Z)
    path(sat(0), 12)
    stream(15, sat)


PC = 3.0857e16; KPC = 1e3 * PC; MPC = 1e6 * PC
# 2dF dropped (Dec 2): its narrow, dense survey wedges show as a bright cyan stripe
SURVEYS = ['SloanDigitalSkySurvey', '2MASS', '6dF', 'TullyGalaxies', 'TullyGalaxiesImages', 'Abell', 'Quasars']
def surveys(alpha):
    lua("openspace.setPropertyValueSingle('Scene.2dF.Renderable.Enabled', false)")
    for n in SURVEYS:
        lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', {'true' if alpha > 0.002 else 'false'})")
        lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Opacity', {alpha:.4f})")
def stream2(T, fn, side=None, every=0.25):
    """like stream(), plus side(s) called every `every` s (for fades)"""
    t0 = time.time(); last = -1
    while True:
        s = (time.time() - t0) / T
        lua(f"openspace.navigation.setNavigationState({fn(min(1, s))})")
        if side and (time.time() - last > every or s >= 1): side(min(1, s)); last = time.time()
        if s >= 1: break
        time.sleep(1 / HZ)

def act3a():
    """leave the solar system (Sun shrinks to a star) -> into the Orion Nebula (~80 s)"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 05 03:00:00')"); time.sleep(1)
    surveys(0)
    d0 = [0.35, -0.6, 0.72]
    def sun(s): r = 1.5e12 * (3e16 / 1.5e12) ** ease(s); return nav('Sun', [x * r for x in d0], Z)
    lua(f"openspace.navigation.setNavigationState({sun(0)})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    stream(35, sun)
    # Orion Nebula from Earth's direction: path to 40 pc out (belt stars around it), then glide in to ~1.8 pc
    for n in ['OrionNebulaProplydsModel', 'OrionNebulaShocksModel']:
        lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', false)")
    o = wp('OrionNebulaModel'); su = wp('Sun'); u = (su - o) / np.linalg.norm(su - o)
    def ori(d): return "{Anchor='OrionNebulaModel', ReferenceFrame='Root', Position=%s, Up={0,0,1}}" % v(u * d * PC)
    path(ori(40), 22)
    stream(23, lambda s: ori(40 * (1.8 / 40) ** ease(s)))

def act3b():
    """rise out of the Milky Way -> galaxies fade in -> cosmic web -> edge -> rush home to Cambridge (~2.7 min)"""
    lua("openspace.time.setPause(true)"); lua("openspace.time.setTime('2026 DEC 05 03:00:00')"); time.sleep(1)
    surveys(0)
    # Sun sits at (-8 kpc, 0, 0) from the Milky Way node; rise to 45 kpc above the disk while swinging over the centre
    def mw(s):
        e = ease(s)
        x = -8 * KPC * (1 - e) - 4 * KPC * e; z = 0.4 * KPC * (1 - e) + 22 * KPC * e
        return nav('MilkyWayVolume', [x, 0.0, z], [1, 0, 0])
    lua(f"openspace.navigation.setNavigationState({mw(0)})"); time.sleep(4)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    stream(40, mw)
    # out to 400 Mpc: galaxies fade in from 1 Mpc
    end = mw(1)
    dirn = [-4 * KPC, 0.0, 22 * KPC]; r0 = math.sqrt(sum(x * x for x in dirn)); u = [x / r0 for x in dirn]
    def out(s): r = r0 * (4e2 * MPC / r0) ** ease(s); return nav('MilkyWayVolume', [x * r for x in u], [1, 0, 0])
    def fade(s):
        r = r0 * (4e2 * MPC / r0) ** ease(s)
        surveys(float(np.clip((math.log10(r) - math.log10(0.6 * MPC)) / (math.log10(6 * MPC) - math.log10(0.6 * MPC)), 0, 1)))
    stream2(40, out, fade)
    # edge of the map, 400 Mpc -> 3 Gpc (25 s)
    def edge(s): r = 4e2 * MPC * (3e3 / 4e2) ** ease(s); return nav('MilkyWayVolume', [x * r for x in u], [1, 0, 0])
    stream(25, edge)
    # rush home: 3 Gpc -> 10 kpc (fade galaxies out), then fly into Earth, over Cambridge at night
    def back(s): r = 3e3 * MPC * (10 * KPC / (3e3 * MPC)) ** ease(s); return nav('MilkyWayVolume', [x * r for x in u], [1, 0, 0])
    def unfade(s):
        r = 3e3 * MPC * (10 * KPC / (3e3 * MPC)) ** ease(s)
        surveys(float(np.clip((math.log10(r) - math.log10(0.6 * MPC)) / (math.log10(6 * MPC) - math.log10(0.6 * MPC)), 0, 1)))
    stream2(18, back, unfade)
    surveys(0)
    home = nav('Earth', sph(CAM_LAT, CAM_LON, RE + 2.0e6), north)
    path(home, 18)
    stream(10, lambda s: nav('Earth', sph(CAM_LAT, CAM_LON, RE + 2.0e6 * (1 - 0.3 * ease(s))), north))

# ======================= rough cut 4 (Dec 2 night) =======================
# act2b4: Earth dot -> solar system from above (orbits) -> dive to Jupiter while it spins (sim time runs fast)
#         -> Great Red Spot -> one continuous move out to Io with Jupiter behind it.
# act2c4: Io (same state/time as the end of act2b4) -> Saturn.
# Sim time is driven explicitly (setTime per frame from a second API connection), so playback is deterministic.
import threading
PLANET_TRAILS = ['MercuryTrail', 'VenusTrail', 'EarthTrail', 'MarsTrail', 'JupiterTrail', 'SaturnTrail', 'UranusTrail', 'NeptuneTrail']
def trails(a):
    for n in PLANET_TRAILS:
        lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Enabled', {'true' if a > 0.002 else 'false'})")
        lua(f"openspace.setPropertyValueSingle('Scene.{n}.Renderable.Opacity', {a:.4f})")
def j2000(utc):
    lua(f"openspace.time.setTime('{utc}')"); time.sleep(0.4)
    return float(c.lua("return openspace.time.currentTime()")['1'])
def settime(t): lua(f"openspace.time.setTime({t!r})")
def navR(anchor, pos, up, aim=None):
    a = f", Aim='{aim}'" if aim else ""
    return f"{{Anchor='{anchor}'{a}, ReferenceFrame='Root', Position={v(pos)}, Up={v(up)}}}"
def unit(x): x = np.asarray(x, float); return x / np.linalg.norm(x)
def slerp(a, b, s):
    a, b = unit(a), unit(b); om = math.acos(np.clip(a @ b, -1, 1))
    if om < 1e-6: return a
    return (math.sin((1 - s) * om) * a + math.sin(s * om) * b) / math.sin(om)

class Clock:
    """sets sim time = T(real seconds since start) at 60 Hz on its own connection"""
    def __init__(self, T): self.T, self.run = T, True; self.c2 = OS()
    def start(self):
        self.t0 = time.time(); self.th = threading.Thread(target=self.loop, daemon=True); self.th.start()
    def loop(self):
        while self.run:
            self.c2.lua(f"openspace.time.setTime({self.T(time.time() - self.t0)!r})", ret=False); time.sleep(1 / 60)
    def stop(self): self.run = False; self.th.join()

# segment lengths (real s): A path Earth->overview, B overview hold, C dive, D 80->6 RJ, E fill dome, F GRS, G GRS->Io, H Io
SEG4 = dict(A=14, B=10, C=14, D=20, E=28, F=28, G=24, H=16)
T_GRS = '2026 DEC 06 16:25:00'           # GRS just past the sub-solar point, Io near Jupiter's noon side (io-sun ~17 deg)
RD, RE_, RF0 = 800.0, 300.0, 1.0           # spin rates: 800x = one Jupiter day per ~45 s
def rate4(t, rB):
    """sim seconds per real second. Fast only while we look at the whole solar system (B), paused for the dive path (C),
    then a Jupiter day per ~2 min while it fills the dome, slowing to real time at the Great Red Spot."""
    S = SEG4; a = S['A']; b = a + S['B']; cc = b + S['C']; d = cc + S['D']; e = d + S['E']; f = e + S['F']
    if t < a: return 0.0
    if t < b: return rB * ease((t - a) / 2.0) * (1 - ease((t - (b - 2.0)) / 2.0))
    if t < cc: return 0.0
    if t < d: return RD * ease((t - cc) / 4.0)
    if t < e: return RD + (RE_ - RD) * ease((t - d) / S['E'])
    if t < f: return RE_ + (RF0 - RE_) * ease((t - e) / (0.6 * S['F']))
    return RF0
def clock4(T0, Tf):
    """returns T(t) with the rate scaled so T(end of F) == Tf exactly"""
    S = SEG4; tf = sum(S[k] for k in 'ABCDEF'); tt = np.arange(0, sum(S.values()) + 5, 0.01)
    def cum(rB):
        r = np.array([rate4(x, rB) for x in tt]); return np.concatenate([[0], np.cumsum(0.5 * (r[1:] + r[:-1]) * 0.01)])
    lo, hi = 300.0, 1e5
    for _ in range(50):
        m = 0.5 * (lo + hi); ct = cum(m); val = np.interp(tf, tt, ct)
        if val < Tf - T0: lo = m
        else: hi = m
    ct = cum(0.5 * (lo + hi)); print("rB", 0.5 * (lo + hi))
    return lambda t: T0 + float(np.interp(t, tt, ct))

def act2a_end():
    """the final nav state of act2a at its time (Earth a dot), to start act2b4 exactly there"""
    slon, slat = sun_lonlat('Earth'); tlat, tlon = -5.0, slon - 45.0
    dlon = ((tlon - CAM_LON + 180) % 360) - 180
    return nav('Earth', sph(tlat, CAM_LON + dlon, 4e9), Z)

def geom4():
    """everything that depends on planet positions, computed at the right sim times before recording"""
    G = {}
    G['T0'] = j2000('2026 DEC 05 03:00:00'); G['earth'] = act2a_end()
    G['Tf'] = j2000(T_GRS); Rf = wr('Jupiter'); G['Rf'] = Rf; G['axis'] = Rf.T @ np.array(Z, float)
    # ecliptic normal from Earth's motion
    e1 = wp('Earth') - wp('Sun'); j2000('2026 DEC 15 16:25:00'); e2 = wp('Earth') - wp('Sun'); n = unit(np.cross(e1, e2))
    G['n'] = n
    settime(G['Tf']); time.sleep(0.4)
    # Io end view at Tf + G + H: Io body frame, camera beyond Io on the sunlit side (sun ~lon 162 in Io frame)
    G['io_sunlon'] = sun_lonlat('Io')[0]
    return G

def act2b4():
    G = geom4(); S = SEG4; T = clock4(G['T0'], G['Tf']); Rf, n, ax = G['Rf'], G['n'], G['axis']
    lua("openspace.time.setPause(true)"); settime(G['T0']); time.sleep(1); surveys(0); trails(0)
    # overview: Sun-centred, 6.5e11 m out, 72 deg above the ecliptic; Jupiter's side of the system at the top of the view
    J0, S0 = wp('Jupiter'), wp('Sun'); hs = unit((J0 - S0) - ((J0 - S0) @ n) * n)
    def overn(s):   # slow drift: swing 10 deg around the vertical and ease in a little
        ang = math.radians(-5 + 10 * s); h2 = hs * math.cos(ang) + np.cross(n, hs) * math.sin(ang)
        el = math.radians(72); d = 6.5e11 * (1 - 0.08 * s)
        return d * (math.cos(el) * -h2 + math.sin(el) * n), h2
    dD = Rf.T @ np.array(sph(GRS_LAT, GRS_LON - 30, 1.0))
    def jr(lon, r): return Rf.T @ np.array(sph(GRS_LAT, lon, r))
    for nn in PLANET_TRAILS:
        lua(f"openspace.setPropertyValueSingle('Scene.{nn}.Renderable.Appearance.LineWidth', 5.0)")
        lua(f"openspace.setPropertyValueSingle('Scene.{nn}.Renderable.Appearance.EnableFade', false)")
    lua(f"openspace.navigation.setNavigationState({G['earth']})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    ck = Clock(T); ck.start()
    # A: path from the Earth dot up and out to the overview (time paused); orbits fade in
    p0, u0 = overn(0)
    lua(f"openspace.pathnavigation.createPath({{TargetType='NavigationState', NavigationState={navR('Sun', p0, u0)}, Duration={S['A']}}})")
    t0 = time.time()
    while time.time() - t0 < S['A'] + 0.3:
        trails(ease((time.time() - t0 - 4) / 8)); time.sleep(0.25)
    trails(1)
    # B: hold over the solar system with a slow drift; sim time races (inner planets creep along their orbits)
    stream(S['B'], lambda s: navR('Sun', *overn(s)))
    # C: dive to Jupiter (camera path, time paused); orbits fade out on the way
    lua(f"openspace.pathnavigation.createPath({{TargetType='NavigationState', NavigationState={navR('Jupiter', dD * 80 * RJ, ax)}, Duration={S['C']}}})")
    t0 = time.time()
    while time.time() - t0 < S['C'] + 0.3:
        trails(1 - ease((time.time() - t0) / (0.4 * S['C']))); time.sleep(0.25)
    trails(0)
    # D/E/F: as rough 3 but in a fixed (non-rotating) frame, so Jupiter visibly spins underneath; the GRS arrives at the end
    stream(S['D'], lambda s: navR('Jupiter', jr(GRS_LON - 30, RJ * 80 * (6 / 80) ** ease(s)), ax))
    stream(S['E'], lambda s: navR('Jupiter', jr(GRS_LON - 30 + 22 * ease(s), RJ * 6 * (2.4 / 6) ** ease(s)), ax))
    stream(S['F'], lambda s: navR('Jupiter', jr(GRS_LON - 8 + 8 * ease(s), RJ * 2.4 * (1.3 / 2.4) ** ease(s)), ax))
    # G: one continuous move from the GRS back out to just behind Io (sunward side), always facing Jupiter.
    #    The radius grows early and the direction swings late, so the camera crosses Io's orbit well away from Io
    #    and Io then slides in from the edge of the dome to sit in front of Jupiter.
    def io_rel(): return wp('Io') - wp('Jupiter')
    def io_cam(r_io, a_deg):
        u = unit(io_rel()); sdir = unit(wp('Sun') - wp('Jupiter')); w = unit(sdir - (sdir @ u) * u)
        a = math.radians(a_deg); return io_rel() + r_io * RIO * (math.cos(a) * u + math.sin(a) * w)
    pg = jr(GRS_LON, 1.3 * RJ); rg = np.linalg.norm(pg)
    def gmove(s):
        tgt = io_cam(9, 12); rt = np.linalg.norm(tgt)
        r = rg * (rt / rg) ** ease(min(1, s / 0.6)); d = slerp(pg, tgt, ease(max(0, (s - 0.15) / 0.85)))
        return navR('Jupiter', d * r, ax)
    stream(S['G'], gmove)
    # H: drift in toward Io (9 -> 5 Io radii)
    #    (anchored on Io, still aimed at Jupiter: anchoring on far-away Jupiter breaks Io's globe rendering up close)
    def hio(s): return navR('Io', io_cam(9 * (5 / 9) ** ease(s), 12 - 3 * ease(s)) - io_rel(), ax, aim='Jupiter')
    stream(S['H'], hio)
    ck.stop()
    cam = io_cam(5, 9)
    print("act2b4 end time", c.lua("return openspace.time.UTC()")['1'])
    open('/home/echickle/opt/openspace/act2b4_end.txt', 'w').write(repr(float(c.lua("return openspace.time.currentTime()")['1'])) + "\n" + " ".join(repr(float(x)) for x in ax) + "\n")

def act2c4():
    """Io in front of Jupiter (exactly where act2b4 ends) -> Saturn"""
    L = open('/home/echickle/opt/openspace/act2b4_end.txt').read().split("\n")
    tend = float(L[0]); ax = np.array([float(x) for x in L[1].split()])
    lua("openspace.time.setPause(true)"); settime(tend); time.sleep(1); surveys(0)
    io = wp('Io') - wp('Jupiter'); u = unit(io); sdir = unit(wp('Sun') - wp('Jupiter')); w = unit(sdir - (sdir @ u) * u)
    a = math.radians(9); cam = io + 5 * RIO * (math.cos(a) * u + math.sin(a) * w)
    lua(f"openspace.navigation.setNavigationState({navR('Io', cam - io, ax, aim='Jupiter')})"); time.sleep(3)
    lua("openspace.sessionRecording.startRecording()"); time.sleep(0.3)
    time.sleep(3)
    RS = 58232e3
    slon, slat = sun_lonlat('Saturn')
    clat = -25.0 if slat < 0 else 25.0
    def sat(s): return nav('Saturn', sph(clat * (1 - 0.25 * ease(s)), slon + 35 - 20 * ease(s), RS * 4.0 * (2.6 / 4.0) ** ease(s)), Z)
    path(sat(0), 12)
    stream(15, sat)

if __name__ == "__main__":
    act, rec = sys.argv[1], sys.argv[2]
    {"act2a": act2a, "act2b": act2b, "act2c": act2c, "act3a": act3a, "act3b": act3b, "act2b4": act2b4, "act2c4": act2c4}[act]()
    time.sleep(0.5)
    lua(f"openspace.sessionRecording.stopRecording('{rec}', 'Ascii', true)")
    time.sleep(1)
    print("recorded", rec)
