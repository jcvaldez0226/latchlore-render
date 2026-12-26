"""Kaggle pipeline test: the Latch Lab with Rivet and the cutaway wheel, two camera setups (t=0 host, t=1 cutaway)."""
import os
import bpy


def build(ll, sc, ctx):
    hdr = os.path.join(ctx["assets"], "lab.hdr")
    if os.path.exists(hdr):
        ll.world_hdri(sc, strength=0.35, path=hdr)
    else:
        ll.world_hdri(sc, "interior", 0.12)
    ll.build_latch_lab(ctx["font"])
    ll.build_rivet("wave", loc=(0.42, 0.3, 0), rot_z=-14, font_path=ctx["font"])
    ll.build_wheel_stand((-0.62, 0.7, 0))
    ll.build_wheel(cutaway=True, loc=(-0.62, 0.7, 0.95))
    ll.build_gauge(os.path.join(ctx["brand"], "dial-psi.png"), (-0.82, 0.28, 1.42), value=0.64, scale=1.15, face=(-6, 0, 18))
    ll.lab_lights((0.2, 0.4, 1.1))
    cams = [ll.camera(sc, (0.35, -3.7, 1.25), (0.05, 0.5, 1.12), lens=38, fstop=4.0, focus=(0.42, 0.3, 1.3)),
            ll.camera(sc, (-0.12, -1.3, 1.5), (-0.75, 0.7, 1.2), lens=50, fstop=8, focus=(-0.62, 0.6, 1.35))]
    return {"sc": sc, "cams": cams, "hdr": os.path.exists(hdr)}


def animate(state, t):
    state["sc"].camera = state["cams"][min(int(t), len(state["cams"]) - 1)]
