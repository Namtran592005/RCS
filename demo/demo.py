"""The pure radar / RF demo: materials, atmosphere, absorbers, RCS and FDTD.

Run from the project root and pick a section:

    .venv\\Scripts\\python.exe demo\\demo.py materials
    .venv\\Scripts\\python.exe demo\\demo.py environment
    .venv\\Scripts\\python.exe demo\\demo.py absorber
    .venv\\Scripts\\python.exe demo\\demo.py rcs
    .venv\\Scripts\\python.exe demo\\demo.py fdtd
    .venv\\Scripts\\python.exe demo\\demo.py all

Each section prints its parameter tables and writes one figure to
``demo/output/``.  ``all`` includes the FDTD section, which is by far the
slowest.  The drone design study lives in ``flycam-low-rcs/drone_demo.py``.
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from radarlab import absorber as ab
from radarlab import environment as env
from radarlab import materials as mat
from radarlab import rcs2d, rcs3d
from radarlab.absorber import (
    DielectricLayer as D,
    ResistiveSheet as S,
    reflection_loss_db,
)
from radarlab.fdtd import FDTD2D
from radarlab.materials import C0, get

OUT = Path(__file__).resolve().parent / "output"


def _save(fig, filename: str):
    OUT.mkdir(exist_ok=True)
    path = OUT / filename
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    print(f"\nsaved {path}")


# ------------------------------------------------------------------ materials
def demo_materials():
    """Material survey: frequency and temperature dependence."""
    f = 10e9
    print(f"Material survey at {f/1e9:g} GHz, 20 C")
    print(f"{'name':16s} {'eps_r':>22s} {'mu_r':>20s} {'tan d':>8s} {'skin depth':>12s}")
    for name in mat.names():
        med = mat.get(name)
        eps = med.eps_r(f)
        mu = med.mu_r(f)
        sd = med.skin_depth(f)
        sd_txt = "inf" if not np.isfinite(sd) else f"{sd*1e6:8.2f} um"
        print(f"{name:16s} {eps.real:9.3f}{eps.imag:+12.3f}j {mu.real:9.3f}{mu.imag:+10.3f}j "
              f"{-eps.imag/max(eps.real,1e-12):8.4f} {sd_txt:>12s}")

    print("\nCopper conductivity and skin depth vs temperature at 10 GHz")
    cu = mat.get("copper")
    for temp in (-40, 0, 20, 100, 200):
        print(f"  T={temp:5d} C   sigma={cu.conductivity(temp):.3e} S/m   "
              f"delta={cu.skin_depth(f, temp)*1e6:.2f} um")

    freqs = np.logspace(8, 11.5, 240)
    fig, axes = plt.subplots(1, 3, figsize=(14, 4))

    for name in ("copper", "aluminum", "steel", "titanium"):
        med = mat.get(name)
        axes[0].loglog(freqs / 1e9, med.skin_depth(freqs) * 1e6, label=name)
    axes[0].set(xlabel="frequency [GHz]", ylabel="skin depth [um]", title="Metal skin depth")
    axes[0].legend(fontsize=8)
    axes[0].grid(True, which="both", alpha=0.3)

    for name in ("carbon_foam", "ferrite", "carbonyl_iron", "seawater"):
        med = mat.get(name)
        eps = med.eps_r(freqs)
        axes[1].semilogx(freqs / 1e9, eps.real, label=f"{name} eps'")
        axes[1].semilogx(freqs / 1e9, -eps.imag, "--", label=f"{name} eps''")
    axes[1].set(xlabel="frequency [GHz]", ylabel="relative permittivity",
                title="Lossy / dispersive materials")
    axes[1].legend(fontsize=7, ncol=2)
    axes[1].grid(True, which="both", alpha=0.3)

    temps = np.linspace(-50, 250, 200)
    for name in ("copper", "aluminum", "steel"):
        med = mat.get(name)
        axes[2].plot(temps, med.skin_depth(f, temps) * 1e6, label=name)
    axes[2].set(xlabel="temperature [C]", ylabel="skin depth at 10 GHz [um]",
                title="Temperature effect")
    axes[2].legend(fontsize=8)
    axes[2].grid(True, alpha=0.3)

    _save(fig, "demo_materials.png")


# ---------------------------------------------------------------- environment
def demo_environment():
    """Atmosphere, refractivity, ducting and a radar link budget."""
    print("ICAO standard atmosphere")
    print(f"{'h [km]':>7s} {'T [C]':>8s} {'p [hPa]':>10s} {'rho [kg/m3]':>12s}")
    for h_km in (0, 1, 5, 11, 15, 20):
        atm = env.standard_atmosphere(h_km * 1000)
        print(f"{h_km:7.1f} {atm.temperature_C:8.2f} {atm.pressure_Pa/100:10.2f} "
              f"{atm.density_kg_m3:12.4f}")

    print("\nRefractivity at 20 C, 1013.25 hPa")
    for rh in (0, 25, 50, 75, 100):
        print(f"  RH={rh:3d}%   N={env.refractivity_n_units(20, 1013.25, rh):7.2f}   "
              f"n-1={env.refractivity_n_units(20, 1013.25, rh)*1e-6:.3e}")

    h = np.linspace(0, 3000, 3001)
    prof = env.modified_refractivity_profile(
        h, surface_temp_c=25, surface_rh_pct=90, humidity_scale_height_m=500
    )
    ducts = env.find_ducts(prof["h"], prof["M"])
    print("\nModified refractivity profile (humid marine boundary layer)")
    for d in ducts:
        print(f"  duct: {d['start_m']:.0f}-{d['end_m']:.0f} m  "
              f"({d['thickness_m']:.0f} m), min dM/dh={d['min_gradient']*1000:.1f} M-units/km")
    print("  (trapping requires dM/dh < 0)")

    params = dict(tx_power_w=10e3, antenna_gain_db=30, freq_hz=10e9, rcs_m2=1.0,
                  bandwidth_hz=1e6, noise_figure_db=3.0, system_losses_db=3.0)
    print("\nRadar link budget: 10 kW, 30 dBi, 10 GHz, 1 m2 target, 1 MHz, NF 3 dB")
    for r_km in (1, 5, 10, 20):
        snr = env.radar_snr_db(range_m=r_km * 1000, **params)
        print(f"  R={r_km:5.1f} km   SNR={snr:7.2f} dB")
    rmax = env.max_detect_range_m(snr_min_db=13, **params)
    print(f"  detection range at SNR=13 dB: {rmax/1000:.2f} km")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4))
    axes[0].plot(prof["M"], prof["h"] / 1000)
    axes[0].set(xlabel="modified refractivity M", ylabel="altitude [km]",
                title="M profile (500 m humidity scale height)")
    axes[0].grid(True, alpha=0.3)

    ranges = np.linspace(0.5, 30, 300) * 1000
    for rcs, label in ((0.01, "0.01 m2"), (1.0, "1 m2"), (10.0, "10 m2")):
        p = {**params, "rcs_m2": rcs}
        snr = env.radar_snr_db(range_m=ranges, **p)
        axes[1].plot(ranges / 1000, snr, label=label)
    axes[1].axhline(13, color="k", ls=":", label="13 dB threshold")
    axes[1].set(xlabel="range [km]", ylabel="SNR [dB]", title="Radar link budget")
    axes[1].legend(fontsize=8)
    axes[1].grid(True, alpha=0.3)

    _save(fig, "demo_environment.png")


# ------------------------------------------------------------------- absorber
def demo_absorber():
    """Salisbury screen and a broadband 3-sheet Jaumann stack."""
    f0 = 10e9
    lam0 = C0 / f0
    freqs = np.linspace(6e9, 14e9, 321)

    salisbury = ab.design_salisbury(f0)
    print(f"Salisbury screen at {f0/1e9:g} GHz: sheet {salisbury[0].ohms_per_square:.1f} ohm/sq, "
          f"spacer {salisbury[1].thickness_m*1e3:.2f} mm")
    print(f"  reflection loss at f0: {ab.reflection_loss_db(np.array([f0]), salisbury)[0]:.1f} dB")

    spacer = get("air")
    template = [
        S(377.0),
        D(spacer, lam0 / 4),
        S(377.0),
        D(spacer, lam0 / 4),
        S(377.0),
        D(spacer, lam0 / 4),
    ]
    band = np.linspace(8e9, 12e9, 41)
    before = ab.reflection_loss_db(band, template)
    print(f"\nJaumann start: mean RL 8-12 GHz = {before.mean():.2f} dB, "
          f"min = {before.min():.2f} dB")

    best, score = ab.optimize_sheets(
        band, [0.0, 30.0], template, min_ohms=30, max_ohms=5000, seed=1, maxiter=60
    )
    rl0 = ab.reflection_loss_db(band, best, 0)
    rl30 = ab.reflection_loss_db(band, best, 30)
    print(f"optimised: 0 deg mean {rl0.mean():.1f} dB (min {rl0.min():.1f}), "
          f"30 deg mean {rl30.mean():.1f} dB (min {rl30.min():.1f})")
    for layer in best:
        if isinstance(layer, S):
            print(f"  sheet: {layer.ohms_per_square:6.1f} ohm/sq")
        else:
            print(f"  spacer: {layer.thickness_m*1e3:.2f} mm of {layer.medium.name}")

    print("\nReflection loss [dB] at selected frequencies")
    print(f"{'f [GHz]':>8s} {'Salisbury':>10s} {'Jaumann 0deg':>13s} {'Jaumann 30deg':>14s}")
    for f in (8e9, 9e9, 10e9, 11e9, 12e9):
        print(f"{f/1e9:8.1f} "
              f"{ab.reflection_loss_db(np.array([f]), salisbury)[0]:10.1f} "
              f"{ab.reflection_loss_db(np.array([f]), best, 0)[0]:13.1f} "
              f"{ab.reflection_loss_db(np.array([f]), best, 30)[0]:14.1f}")

    fig, ax = plt.subplots(figsize=(8, 4.5))
    ax.plot(freqs / 1e9, ab.reflection_loss_db(freqs, salisbury), label="Salisbury (10 GHz)")
    ax.plot(freqs / 1e9, ab.reflection_loss_db(freqs, best, 0), label="Jaumann, 0 deg")
    ax.plot(freqs / 1e9, ab.reflection_loss_db(freqs, best, 30), "--", label="Jaumann, 30 deg")
    ax.set(xlabel="frequency [GHz]", ylabel="reflection loss [dB]", ylim=(0, 50),
           title="PEC-backed absorber stacks")
    ax.grid(True, alpha=0.3)
    ax.legend()

    _save(fig, "demo_absorber.png")


# ------------------------------------------------------------------------ RCS
def demo_rcs():
    """Canonical RCS: 3-D sphere/plate and the exact 2-D cylinder series."""
    f = 10e9
    lam = C0 / f
    print(f"3-D canonical RCS at {f/1e9:g} GHz (lambda = {lam*1e3:.2f} mm)")
    for a in (0.01, 0.05, 0.1, 0.25):
        print(f"  PEC sphere a={a*100:4.1f} cm: "
              f"{rcs3d.rcs_db(rcs3d.pec_sphere_rcs(a, f)):7.2f} dBsm")
    L = 0.3
    print(f"  PEC plate {L*100:.0f}x{L*100:.0f} cm, broadside: "
          f"{rcs3d.rcs_db(rcs3d.flat_plate_rcs(L, L, f)):7.2f} dBsm")
    for deg in (0, 10, 20, 30):
        print(f"    aspect {deg:2d} deg: {rcs3d.rcs_db(rcs3d.flat_plate_rcs(L, L, f, deg)):7.2f} dBsm")
    print(f"  PEC cylinder a=5 cm, L=1 m, broadside: "
          f"{rcs3d.rcs_db(rcs3d.cylinder_broadside_rcs(0.05, 1.0, f)):7.2f} dBsm")

    sphere_x = np.logspace(-2, 1.5, 200)
    sphere_norm = np.array([
        rcs3d.pec_sphere_rcs(1.0, x * C0 / (2 * np.pi)) / np.pi for x in sphere_x
    ])

    a2 = 0.5 * lam
    angles = np.linspace(-np.pi, np.pi, 361)
    pec = rcs2d.pec_cylinder_scattering_width(a2, f, angles)
    lossy = rcs2d.dielectric_cylinder_scattering_width(a2, f, 12 - 6j, angles)
    low_eps = rcs2d.dielectric_cylinder_scattering_width(a2, f, 2.5 - 0.05j, angles)

    print(f"\n2-D cylinder at 10 GHz, a = {a2*1e3:.1f} mm (ka = {2*np.pi*a2/lam:.2f})")
    for name, w in (("PEC", pec), ("eps=12-6j", lossy), ("eps=2.5-0.05j", low_eps)):
        print(f"  {name:14s} median {10*np.log10(np.median(w)):7.2f} dB, "
              f"max {10*np.log10(w.max()):7.2f} dB")

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    axes[0].loglog(sphere_x, sphere_norm, label="Mie")
    axes[0].loglog(sphere_x, 9 * sphere_x**4, "--", label="Rayleigh 9(ka)^4")
    axes[0].axhline(1, color="k", ls=":", label="optical pi a^2")
    axes[0].set(xlabel="ka", ylabel="RCS / (pi a^2)", title="PEC sphere", ylim=(1e-8, 3))
    axes[0].legend(fontsize=8)
    axes[0].grid(True, which="both", alpha=0.3)

    deg = np.degrees(angles)
    axes[1].plot(deg, 10 * np.log10(pec), label="PEC")
    axes[1].plot(deg, 10 * np.log10(lossy), label="eps = 12 - 6j")
    axes[1].plot(deg, 10 * np.log10(low_eps), label="eps = 2.5 - 0.05j")
    axes[1].set(xlabel="bistatic angle [deg]", ylabel="2-D scattering width [dB m]",
                title="Cylinder, ka = 3.14", xlim=(-180, 180))
    axes[1].legend(fontsize=8)
    axes[1].grid(True, alpha=0.3)

    _save(fig, "demo_rcs.png")


# ----------------------------------------------------------------------- FDTD
def demo_fdtd():
    """2-D FDTD: validation against the exact cylinder solution, shaping and coating."""
    f0 = 10e9
    lam = C0 / f0
    dx = lam / 25
    nx = ny = 240
    cx = cy = (nx // 2) * dx
    probe_r = 1.0 * lam
    nsteps = 1200

    def make_grid():
        g = FDTD2D(nx, ny, dx, npml=12)
        g.setup_plane_wave()
        return g

    def monostatic_db(res):
        i = np.argmin(np.abs(np.abs(res.angles_rad) - np.pi))
        return 10 * np.log10(max(res.scattering_width_m[i], 1e-30))

    t0 = time.time()
    results = {}

    # 1) validation: PEC cylinder
    g = make_grid()
    a = 0.5 * lam
    g.add_circle(cx, cy, a, pec=True)
    res = g.run(nsteps, f0, (cx, cy), probe_r, n_probe=180)
    exact = rcs2d.pec_cylinder_scattering_width(a, f0, res.angles_rad)
    fd_db = 10 * np.log10(np.maximum(res.scattering_width_m, 1e-30))
    ex_db = 10 * np.log10(np.maximum(exact, 1e-30))
    print(f"PEC cylinder validation: median |error| = {np.median(np.abs(fd_db-ex_db)):.2f} dB, "
          f"max = {np.max(np.abs(fd_db-ex_db)):.2f} dB")
    results["cylinder"] = (res, exact)

    # 2) flat PEC strip
    half = 0.5 * lam
    g = make_grid()
    g.add_rect(cx - dx, cy - half, cx + dx, cy + half, pec=True)
    results["flat"] = g.run(nsteps, f0, (cx, cy), probe_r, n_probe=180)

    # 3) tilted strip (30 deg)
    g = make_grid()
    th = np.deg2rad(30)
    corners = []
    for sx, sy in ((-dx, -half), (dx, -half), (dx, half), (-dx, half)):
        corners.append((cx + sx * np.cos(th) - sy * np.sin(th),
                        cy + sx * np.sin(th) + sy * np.cos(th)))
    g.add_polygon(corners, pec=True)
    results["tilted"] = g.run(nsteps, f0, (cx, cy), probe_r, n_probe=180)

    # 4) flat strip with a lossy coating on the illuminated side
    g = make_grid()
    coating = get("carbon_foam")
    g.add_rect(cx - 5 * dx, cy - half, cx - dx, cy + half, medium=coating, freq_hz=f0)
    g.add_rect(cx - dx, cy - half, cx + dx, cy + half, pec=True)
    results["coated"] = g.run(nsteps, f0, (cx, cy), probe_r, n_probe=180)

    print("\nMonostatic 2-D width at 10 GHz (strip height = 1 lambda)")
    for name in ("flat", "tilted", "coated"):
        print(f"  {name:8s} {monostatic_db(results[name]):7.2f} dB m")
    print(f"  reduction tilted vs flat: {monostatic_db(results['flat'])-monostatic_db(results['tilted']):5.1f} dB")
    print(f"  reduction coated vs flat: {monostatic_db(results['flat'])-monostatic_db(results['coated']):5.1f} dB")
    print(f"\ntotal FDTD time: {time.time()-t0:.1f} s")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    res, exact = results["cylinder"]
    deg = np.degrees(res.angles_rad)
    axes[0].plot(deg, 10 * np.log10(np.maximum(res.scattering_width_m, 1e-30)), label="FDTD")
    axes[0].plot(deg, 10 * np.log10(np.maximum(exact, 1e-30)), "--", label="exact series")
    axes[0].set(xlabel="bistatic angle [deg]", ylabel="2-D width [dB m]",
                title="PEC cylinder, ka = 3.14", xlim=(-180, 180))
    axes[0].legend(fontsize=8)
    axes[0].grid(True, alpha=0.3)

    for name, style in (("flat", "-"), ("tilted", "--"), ("coated", ":")):
        r = results[name]
        axes[1].plot(np.degrees(r.angles_rad),
                     10 * np.log10(np.maximum(r.scattering_width_m, 1e-30)),
                     style, label=name)
    axes[1].set(xlabel="bistatic angle [deg]", ylabel="2-D width [dB m]",
                title="PEC strip: shaping and coating", xlim=(-180, 180), ylim=(-45, 5))
    axes[1].legend(fontsize=8)
    axes[1].grid(True, alpha=0.3)

    _save(fig, "demo_fdtd.png")


SECTIONS = {
    "materials": demo_materials,
    "environment": demo_environment,
    "absorber": demo_absorber,
    "rcs": demo_rcs,
    "fdtd": demo_fdtd,
}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run one radar-lab demo section (or all of them).",
    )
    parser.add_argument(
        "section",
        nargs="?",
        default="all",
        choices=[*SECTIONS, "all"],
        help="which demo to run (default: all; fdtd is slow)",
    )
    args = parser.parse_args(argv)
    names = list(SECTIONS) if args.section == "all" else [args.section]
    for name in names:
        print(f"\n=== {name} ===")
        SECTIONS[name]()


if __name__ == "__main__":
    main()
