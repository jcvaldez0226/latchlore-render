"""009 How does a gas pump know your tank is full? Hook and payoff at a US gas station (sedan, dispenser, Rivet),
explanation in the Latch Lab on a 4x giant automatic shut-off nozzle with x-ray internals and a glass test tank."""
import os, math
import bpy
from mathutils import Vector

S = [0.0, 2.08, 3.85, 5.4, 7.35, 11.1, 15.0, 18.2, 20.25, 22.58, 26.14, 28.5, 32.94, 37.45, 41.3, 46.6]
W = {"full": 1.5, "never": 2.36, "air": 4.5, "secret": 5.5, "tip": 6.24, "nozzle": 6.64, "hole": 7.88, "tube": 8.94,
     "handle": 10.44, "rushes": 12.24, "throat": 13.32, "venturi": 14.28, "suction": 15.76, "sipping": 16.6,
     "rises": 18.52, "covers": 19.24, "no": 20.34, "spikes": 21.8, "pulls": 22.7, "diaphragm": 24.04,
     "trips": 24.98, "spring": 26.2, "snaps": 26.38, "shut": 27.12, "clicks": 28.08, "early": 30.04,
     "splashes": 30.98, "spout": 32.22, "since": 33.0, "1996": 33.16, "rules": 34.54, "10": 36.16, "gallons": 36.42,
     "chip": 37.56, "sensor": 38.0, "tiny": 39.6, "puff": 40.4, "clicks2": 41.74, "thank": 42.16,
     "follow": 43.74}
SC = 4.0                                # giant lab nozzle scale
NL = Vector((-0.2, 0.6, 1.3))           # lab nozzle root
RIV_LAB = (-1.15, 0.05, 0.0)


def ease(u):
    u = max(0.0, min(1.0, u)); return u * u * (3 - 2 * u)


def on(t, key, lead=0.05):
    return t >= W[key] - lead


def lab(p, dy=0.0):
    """Lab nozzle local point (scale 1) -> world."""
    return NL + Vector((p[0], p[1], p[2])) * SC + Vector((0, dy, 0))


def build(ll, sc, ctx):
    sky = os.path.join(ctx["assets"], "sky.hdr")
    ll.world_hdri(sc, strength=0.7, path=sky) if os.path.exists(sky) else ll.world_hdri(sc, "interior", 0.5)
    st = {"ll": ll, "sc": sc}
    F = ctx["font"]
    G = Vector(ll.GS_LOC); st["G"] = G
    ll.build_latch_lab(F)
    ll.lab_lights((0.1, 0.6, 1.15), 380)
    st["gs"] = gs = ll.build_gas_station(F)
    # car nozzle: rotated 180 so the spout points -X into the filler neck
    neck = G + Vector(gs["car"]["neck"]) + Vector((-0.03, 0, -0.008))
    tip = Vector(ll.NZ_TIP); tip_w = Vector((-tip.x, -tip.y, tip.z))
    st["Nc"] = ll.build_fuel_nozzle("nz_car", loc=tuple(neck - tip_w), rot_z=math.radians(180), scale=1.0)
    inlet = neck - tip_w + Vector((0.155 + 0.03, 0, 0))
    hose_out = G + Vector((2.0, -0.6, 0.16)) + Vector(gs["disp"]["hose_out"])
    ll.build_hose([tuple(hose_out), tuple(hose_out + Vector((-0.25, -0.1, -0.45))),
                   tuple(inlet + Vector((0.25, -0.05, -0.25))), tuple(inlet)], radius=0.016, material="rubber")
    st["Nc_body"] = neck - tip_w + Vector((0.04, 0, 0))
    # canopy lights (area) for the station
    for x, y in ((0.5, -1.5), (2.5, -1.5), (1.0, 1.5)):
        ll.area("canopy", tuple(G + Vector((x, y, 4.2))), tuple(G + Vector((x, y, 0))), 1.6, 650, (1.0, 0.97, 0.92))
    ll.area("gs_fill", tuple(G + Vector((2.5, -5.0, 2.0))), tuple(G + Vector((1.0, -1.2, 0.9))), 2.0, 260, (0.85, 0.9, 1.0))
    # giant lab nozzle on a stand + glass test tank
    st["Nl"] = ll.build_fuel_nozzle("nz_lab", loc=tuple(NL), scale=SC, tank=True)
    ll.cyl("stand_post", 0.05, NL.z - 0.13 - 0.47, "dark", loc=(NL.x - 0.16, NL.y, (NL.z - 0.6) / 2 + 0.02))
    ll.cyl("stand_base", 0.3, 0.04, "steel", loc=(NL.x - 0.16, NL.y, 0.02), bevel=0.01)
    ll.box("stand_clamp", (0.12, 0.12, 0.08), "dark", bevel=0.01, loc=(NL.x - 0.16, NL.y, NL.z - 0.5))
    tank_bottom = lab(tuple(st["Nl"]["tank_c"])) if False else NL + st["Nl"]["tank_c"] * SC
    ll.cyl("tank_post", 0.035, tank_bottom.z - 0.22, "dark", loc=(tank_bottom.x, NL.y, (tank_bottom.z - 0.22) / 2))
    ll.cyl("tank_base", 0.22, 0.04, "steel", loc=(tank_bottom.x, NL.y, 0.02), bevel=0.01)
    st["rivet"], st["J"] = ll.build_rivet("stand", loc=RIV_LAB, rot_z=30, font_path=F)

    tags = st["tags"] = {}

    def tag(key, body, size, m, pos):
        tags[key] = ll.text("tag_" + key, body, size, m, F, extrude=0.002, loc=tuple(pos))
        ll.tag_plate(tags[key])
    tag("hole", "SENSING HOLE", 0.06, "amber_soft", lab((0.26, 0, 0.0), -0.3))
    tag("tube", "SENSING TUBE", 0.075, "amber_soft", lab((0.13, 0, 0.06), -0.25))
    tag("venturi", "VENTURI", 0.07, "amber_soft", lab((0.03, 0, 0.075), -0.25))
    tag("suction", "SUCTION", 0.07, "cyan_glow", lab((0.09, 0, 0.06), -0.25))
    tag("covered", "HOLE COVERED", 0.06, "white_glow", lab((0.3, 0, 0.0), -0.3))
    tag("spike", "SUCTION SPIKES", 0.06, "cyan_glow", lab((0.0, 0, 0.085), -0.25))
    tag("dia", "DIAPHRAGM", 0.06, "amber_soft", lab((-0.03, 0, 0.085), -0.25))
    tag("latch", "LATCH", 0.06, "amber_soft", lab((0.03, 0, 0.085), -0.3))
    tag("spring", "SPRING", 0.07, "amber_soft", lab((-0.1, 0, 0.07), -0.25))
    tag("click", "CLICK!", 0.14, "amber_soft", lab((-0.05, 0, 0.12), -0.3))
    tag("splash", "SPLASHBACK", 0.06, "amber_soft", lab((0.27, 0, -0.005), -0.3))
    tag("chip", "NO CHIP. NO SENSOR.", 0.11, "amber_soft", lab((0.02, 0, 0.13), -0.25))
    disp = G + Vector((2.0, -0.6, 0.16))
    tag("since", "SINCE 1996", 0.09, "amber_soft", disp + Vector((-0.45, -0.1, 1.58)))
    tag("gpm", "10 GAL/MIN", 0.11, "amber_soft", disp + Vector((-0.45, 0.0, 0.8)))
    tag("gpm_m", "(38 L/MIN)", 0.055, "white_glow", disp + Vector((-0.45, 0.0, 0.67)))
    tag("gclick", "CLICK!", 0.07, "amber_soft", st["Nc_body"] + Vector((0.02, -0.12, 0.17)))
    cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "VERTICAL"; cam.sensor_height = 36
    st["cam"] = ll.link(bpy.data.objects.new("cam", cam)); sc.camera = st["cam"]
    return st


def _g(x, y, z):
    from ll import GS_LOC
    return (GS_LOC[0] + x, GS_LOC[1] + y, GS_LOC[2] + z)


def _l(lx, lz, dx=0.0, dy=0.0, dz=0.0):
    p = lab((lx, 0, lz)); return (p.x + dx, p.y + dy, p.z + dz)


NB = (1.12 + 0.04, -1.25, 0.86)      # car nozzle body (gas station local), see build
# (start, name, cam0, cam1, target0, target1, lens, fstop)
SHOTS = [
    (S[0],  "hook",     _g(1.75, -2.0, 1.12), _g(1.62, -1.85, 1.08), _g(1.08, -1.25, 0.8), _g(1.08, -1.25, 0.8), 32, 2.8),
    (S[1],  "shrug",    _g(3.0, -5.6, 1.6), _g(2.8, -5.2, 1.55), _g(0.9, -1.0, 0.95), _g(0.9, -1.0, 0.95), 24, None),
    (S[2],  "lab",      (0.4, -3.0, 1.5), (0.25, -2.75, 1.48), (-0.25, 0.6, 1.0), (-0.25, 0.6, 1.0), 28, None),
    (S[3],  "tip",      _l(0.27, -0.04, 0.12, -1.2, 0.1), _l(0.27, -0.05, 0.06, -1.05, 0.08), _l(0.245, -0.08), _l(0.245, -0.08), 35, 4.0),
    (S[4],  "tube",     _l(0.06, 0.0, 0.25, -2.7, 0.15), _l(0.08, 0.0, 0.1, -2.55, 0.12), _l(0.06, -0.05), _l(0.08, -0.05), 32, None),
    (S[5],  "venturi",  _l(0.03, 0.0, 0.18, -1.45, 0.12), _l(0.02, 0.0, 0.08, -1.35, 0.1), _l(0.0, -0.025), _l(0.0, -0.025), 35, None),
    (S[6],  "suction",  _l(0.12, 0.0, 0.2, -2.3, 0.18), _l(0.13, 0.0, 0.1, -2.15, 0.15), _l(0.12, -0.05), _l(0.13, -0.05), 32, None),
    (S[7],  "covers",   _l(0.27, -0.08, 0.3, -1.55, 0.14), _l(0.27, -0.08, 0.22, -1.42, 0.12), _l(0.27, -0.11), _l(0.27, -0.11), 35, None),
    (S[8],  "spike",    _l(0.0, 0.03, 0.2, -1.45, 0.14), _l(0.0, 0.03, 0.1, -1.35, 0.12), _l(0.0, -0.005), _l(0.0, -0.005), 35, None),
    (S[9],  "dia",      _l(-0.01, 0.01, -0.2, -1.4, 0.17), _l(-0.01, 0.01, -0.1, -1.3, 0.14), _l(-0.01, -0.015), _l(-0.01, -0.015), 35, None),
    (S[10], "snap",     _l(-0.02, 0.0, 0.25, -2.9, 0.18), _l(-0.02, 0.0, 0.15, -2.75, 0.15), _l(-0.02, -0.06), _l(-0.02, -0.06), 30, None),
    (S[11], "splash",   _l(0.27, -0.08, 0.35, -1.65, 0.14), _l(0.27, -0.08, 0.25, -1.5, 0.12), _l(0.26, -0.11), _l(0.26, -0.11), 35, None),
    (S[12], "rules",    _g(0.85, -2.35, 1.5), _g(0.95, -2.15, 1.48), _g(1.72, -0.55, 1.15), _g(1.72, -0.6, 1.15), 32, None),
    (S[13], "hero",     _l(0.05, 0.0, 1.0, -2.2, 0.25), _l(0.05, 0.0, -0.7, -2.3, 0.25), _l(0.05, -0.09), _l(0.05, -0.09), 26, None),
    (S[14], "thanks",   _g(2.3, -4.6, 1.45), _g(2.15, -4.3, 1.42), _g(1.0, -1.5, 0.92), _g(1.0, -1.5, 0.92), 28, None),
    (43.65, "outro",    _g(2.0, -4.6, 1.35), _g(1.95, -4.4, 1.33), _g(1.3, -2.2, 0.98), _g(1.3, -2.2, 0.98), 30, None),
]
XRAY = {"tube", "venturi", "suction", "covers", "spike", "dia", "snap", "splash"}
GAS = {"hook", "shrug", "rules", "thanks", "outro"}


def animate(st, t):
    ll, J = st["ll"], st["J"]
    i = max(k for k, s in enumerate(SHOTS) if s[0] <= t + 1e-6)
    start, name, c0, c1, g0, g1, lens, fstop = SHOTS[i]
    end = SHOTS[i + 1][0] if i + 1 < len(SHOTS) else S[-1]
    e = ease((t - start) / max(end - start, 1e-6))
    loc = Vector(c0).lerp(Vector(c1), e); tgt = Vector(g0).lerp(Vector(g1), e)
    if name == "snap" and W["snaps"] <= t < W["snaps"] + 0.4:
        k = 1 - (t - W["snaps"]) / 0.4
        loc = loc + Vector((0.012 * math.sin(t * 90), 0, 0.008 * math.cos(t * 70))) * k
    cam = st["cam"]; cam.location = loc
    cam.rotation_euler = (tgt - loc).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = lens; cam.data.dof.use_dof = bool(fstop)
    if fstop:
        cam.data.dof.aperture_fstop = fstop; cam.data.dof.focus_distance = (tgt - loc).length

    # lab nozzle state
    kw = dict(t=t, lever=1.0, valve=1.0, flow=0.0, air=0.0, level=0.3, dia=0.0, latch=0.0, suck=0.0, splash=0.0,
              xray=name in XRAY, glow=())
    g = []
    if name == "lab":
        kw.update(lever=0.0, valve=0.0, level=0.15)
    elif name == "tip":
        kw.update(level=0.2)
        if on(t, "secret", 0.0) and (t < W["tip"] - 0.05 or on(t, "tip")):
            g.append("hole")
    elif name == "tube":
        kw.update(level=0.2, flow=0.5)
        if on(t, "hole"):
            g.append("hole")
        if on(t, "tube"):
            g.append("tube")
    elif name == "venturi":
        kw.update(level=0.25, flow=ease((t - W["rushes"]) / 0.4))
        if on(t, "throat"):
            g.append("venturi")
    elif name == "suction":
        kw.update(level=0.3, flow=1.0, air=ease((t - W["sipping"] + 0.3) / 0.4), suck=ease((t - W["suction"]) / 0.5) * 0.6)
        if on(t, "sipping"):
            g.append("hole")
    elif name == "covers":
        lv = 0.35 + 0.4 * ease((t - W["rises"]) / 1.0)
        kw.update(level=lv, flow=1.0, air=0.0 if lv > 0.62 else 1.0, suck=0.6)
        if on(t, "covers"):
            g.append("hole")
    elif name == "spike":
        kw.update(level=0.75, flow=1.0, air=0.0, suck=0.6 + 0.8 * ease((t - W["spikes"]) / 0.3))
        if on(t, "spikes"):
            g.append("tube")
    elif name == "dia":
        kw.update(level=0.75, flow=1.0, suck=1.4, dia=ease((t - W["pulls"]) / 0.4), latch=ease((t - W["trips"]) / 0.25))
        if on(t, "diaphragm", 0.3):
            g.append("dia")
        if on(t, "trips"):
            g.append("latch")
    elif name == "snap":
        v = 1 - ease((t - W["snaps"]) / 0.12)
        kw.update(level=0.75, dia=1.0, latch=1.0, valve=v, flow=v, suck=1.4 * v,
                  lever=1 - ease((t - W["clicks"]) / 0.15))
        if on(t, "spring", 0.2):
            g += ["spring", "valve"]
    elif name == "splash":
        sp = (t - W["splashes"]) / 0.9
        kw.update(level=0.3 + 0.38 * math.sin(math.pi * max(0.0, min(1.0, sp))), flow=1.0 if t < W["splashes"] + 0.25 else 0.0,
                  splash=max(0.0, min(1.0, sp)), air=1.0 if t < W["splashes"] else 0.0,
                  valve=0.0 if t >= W["splashes"] + 0.25 else 1.0, lever=0.0 if t >= W["splashes"] + 0.3 else 1.0)
        if on(t, "splashes"):
            g.append("hole")
    elif name == "hero":
        x = on(t, "tiny", 0.1)
        kw.update(level=0.3, xray=x, flow=1.0 if x else 0.0, air=1.0 if on(t, "puff") else 0.0)
        if x:
            g += ["hole", "tube"]
    kw["glow"] = tuple(g)
    ll.set_fuel_nozzle(st["Nl"], **kw)
    # car nozzle: squeezed, clicks off on "full" (hook) and "clicks" (thanks)
    lever = 1.0
    if name == "hook":
        lever = 1 - ease((t - W["full"]) / 0.12)
    elif name == "shrug":
        lever = 0.0
    elif name in ("thanks", "outro"):
        lever = 1 - ease((t - W["clicks2"]) / 0.12)
    ll.set_fuel_nozzle(st["Nc"], t=t, lever=lever)
    gal = {"hook": 11.4 + min(t, W["full"]) * 0.165, "shrug": 11.65}.get(name)
    if name == "rules":
        gal = 4.0 + (t - start) * 0.165
    elif name in ("thanks", "outro"):
        gal = 13.2 + min(t - start, W["clicks2"] - start) * 0.165
    if gal is not None:
        st["gs"]["disp"]["count"].data.body = f"{gal:.3f}"

    # tags
    T = st["tags"]
    vis = {
        "hole": name == "tip" and on(t, "tip", 0.1) or (name == "tube" and on(t, "hole") and t < W["tube"] - 0.05),
        "tube": name == "tube" and on(t, "tube"),
        "venturi": name == "venturi" and on(t, "throat"),
        "suction": name == "suction" and on(t, "suction"),
        "covered": name == "covers" and on(t, "covers"),
        "spike": name == "spike" and on(t, "spikes"),
        "dia": name == "dia" and on(t, "diaphragm", 0.2) and t < W["trips"] - 0.05,
        "latch": name == "dia" and on(t, "trips"),
        "spring": name == "snap" and on(t, "spring", 0.1) and t < W["clicks"] - 0.05,
        "click": name == "snap" and on(t, "clicks"),
        "splash": name == "splash" and on(t, "splashes"),
        "chip": name == "hero" and on(t, "chip") and t < W["tiny"] - 0.1,
        "since": name == "rules" and on(t, "since", 0.1),
        "gpm": name == "rules" and on(t, "10", 0.1), "gpm_m": name == "rules" and on(t, "10", 0.1),
        "gclick": (name == "hook" and on(t, "full")) or (name == "thanks" and on(t, "clicks2") and t < W["thank"] + 0.6),
    }
    for k, o in T.items():
        o.hide_render = not vis.get(k, False)
        for ch in o.children:
            ch.hide_render = o.hide_render
        if not o.hide_render:
            o.rotation_euler = (loc - o.location).to_track_quat("Z", "Y").to_euler()

    # Rivet: lab presenter / gas station customer
    extra = {"head": (2 * math.sin(t * 2.0), 0, 0)}
    G = st["G"]
    if name in GAS:
        rloc = tuple(G + Vector((1.3, -2.15, 0.0))); rz = 25
    else:
        rloc = RIV_LAB; rz = 30
    pose = "stand"
    if name == "hook":
        pose = "peek"
    elif name == "shrug":
        pose = "shrug" if on(t, "never", 0.2) else "stand"
    elif name in ("lab", "hero"):
        pose = "present"
    elif name == "rules":
        pose = "side"
    elif name == "thanks":
        pose = "thumbs" if on(t, "thank", 0.3) else "stand"
    elif name == "outro":
        pose = "wave"; extra["elbow_R"] = (0, 18 * math.sin(t * 7), 0); rz = 15
    ll.set_pose(J, pose, extra)
    ll.show(st["rivet"], name in ("hook", "shrug", "lab", "hero", "rules", "thanks", "outro", "tube", "snap"))
    st["rivet"].location = rloc
    st["rivet"].rotation_euler = (0, 0, math.radians(rz))
