"""Flycam low-RCS design study: shell materials and drone detection range.

Run from the project root and pick a section:

    .venv\\Scripts\\python.exe flycam-low-rcs\\drone_demo.py shell
    .venv\\Scripts\\python.exe flycam-low-rcs\\drone_demo.py altitude
    .venv\\Scripts\\python.exe flycam-low-rcs\\drone_demo.py all

Each section prints its parameter tables and writes one figure to
``flycam-low-rcs/output/``.  The 3-D drawings are the CAD scripts in
``flycam-low-rcs/cad/`` (see ``build.ps1``).
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from radarlab import environment as env
from radarlab.absorber import (
    DielectricLayer as D,
    ResistiveSheet as S,
    optimize_thicknesses,
    reflection_loss_db,
)
from radarlab.materials import Medium, Relaxation

OUT = Path(__file__).resolve().parent / "output"


def _save(fig, filename: str):
    OUT.mkdir(exist_ok=True)
    path = OUT / filename
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    print(f"\nsaved {path}")


# --------------------------------------------------------------- drone shell
def demo_drone_shell():
    """Shell-material study for a small (~250 g) quadcopter.

    The point is not to turn a quadcopter into a stealth aircraft -- the
    propellers, motors, battery, camera and seams scatter too -- but to compare
    real, buyable material stacks for the shell: how much of the specular body
    return they remove per band, and at what mass.
    """
    # Representative values for common hobby materials (not measured data).
    PC = Medium("polycarbonate", eps_inf=2.9, tan_delta=0.01)
    FG = Medium("fiberglass", eps_inf=4.0, tan_delta=0.02)
    EVA = Medium("eva_foam", eps_inf=1.15, tan_delta=0.002)
    PU = Medium("pu_clearcoat", eps_inf=3.0, tan_delta=0.02)
    EPOXY = Medium("epoxy", eps_inf=3.4, tan_delta=0.02)
    CARBON_FOAM = Medium("carbon_foam", eps_inf=1.3, debye_eps=(Relaxation(1.2, 8e-12),), sigma=0.05)
    FERRITE = Medium("ferrite_sheet", eps_inf=10, tan_delta=0.05,
                     mu_inf=1.2, debye_mu=(Relaxation(9, 8e-11),))

    # Areal density estimates, kg/m2.
    areal = {
        "skin_pc_1mm": 1.2,
        "skin_fg_03mm": 0.54,
        "spacer_eva_1mm": 0.06,
        "spacer_cfoam_1mm": 0.10,
        "veil": 0.05,
        "ferrite_1mm": 3.5,
    }
    shell_area_m2 = 0.03  # rough wetted area of a small quadcopter shell

    def mass_of(layers) -> float:
        """Areal mass (kg/m2) of a stack."""
        total = 0.0
        for layer in layers:
            if isinstance(layer, S):
                total += areal["veil"]
            elif layer.medium is PC:
                total += areal["skin_pc_1mm"] * layer.thickness_m / 1e-3
            elif layer.medium is FG:
                total += areal["skin_fg_03mm"] * layer.thickness_m / 0.3e-3
            elif layer.medium is EVA:
                total += areal["spacer_eva_1mm"] * layer.thickness_m / 1e-3
            elif layer.medium is CARBON_FOAM:
                total += areal["spacer_cfoam_1mm"] * layer.thickness_m / 1e-3
            elif layer.medium is FERRITE:
                total += areal["ferrite_1mm"] * layer.thickness_m / 1e-3
        return total

    bands = {
        "2.4 GHz": 2.45e9,
        "5.8 GHz": 5.8e9,
        "10 GHz": 10e9,
        "24 GHz": 24e9,
    }
    stacks = {
        "1 mm PC skin (baseline)": [D(PC, 1e-3)],
        "0.3 FG + 28.5 mm EVA + veil 377  (2.4G)": [D(FG, 0.3e-3), S(377), D(EVA, 28.5e-3)],
        "0.3 FG + 12 mm EVA + veil 377  (5.8G)": [D(FG, 0.3e-3), S(377), D(EVA, 12e-3)],
        "0.3 FG + 7 mm EVA + veil 377  (10G)": [D(FG, 0.3e-3), S(377), D(EVA, 7e-3)],
        "0.3 FG + 3.1 mm EVA + veil 377  (24G)": [D(FG, 0.3e-3), S(377), D(EVA, 3.1e-3)],
        "0.3 FG + 5 mm C-foam + veil 377": [D(FG, 0.3e-3), S(377), D(CARBON_FOAM, 5e-3)],
        "0.3 FG + 2 mm ferrite + veil 800": [D(FG, 0.3e-3), S(800), D(FERRITE, 2e-3)],
    }

    print("Reflection loss of the shell stack [dB] (normal incidence), and areal mass")
    print(f"{'stack':38s} " + " ".join(f"{k:>8s}" for k in bands) + "  kg/m2   g(0.03m2)")
    for name, st in stacks.items():
        vals = [reflection_loss_db(np.array([f]), st)[0] for f in bands.values()]
        m = mass_of(st)
        print(f"{name:38s} " + " ".join(f"{v:8.1f}" for v in vals) +
              f" {m:6.2f} {m*shell_area_m2*1000:8.1f}")

    # Tune the 5.8 GHz shell: only the spacer is optimised, the skin is fixed.
    band = np.linspace(5.0e9, 6.6e9, 33)
    angles = [0.0, 30.0, 45.0]
    best = None
    for rs in (200.0, 377.0, 600.0):
        core_template = [S(rs), D(EVA, 8e-3)]
        tuned_core, score = optimize_thicknesses(
            band, angles, core_template, max_thickness_m=18e-3, min_thickness_m=2e-3,
            seed=1, maxiter=80, popsize=8,
        )
        if best is None or score < best[0]:
            best = (score, rs, tuned_core)
    score, rs, tuned_core = best
    tuned = [D(FG, 0.3e-3)] + tuned_core
    spacer = [layer for layer in tuned_core if isinstance(layer, D)][0]
    print(f"\nTuned 5.8 GHz shell: veil {rs:.0f} ohm/sq + {spacer.thickness_m*1e3:.1f} mm EVA "
          f"+ 0.3 mm FG, mass {mass_of(tuned):.2f} kg/m2 "
          f"({mass_of(tuned)*shell_area_m2*1000:.0f} g for 0.03 m2)")
    for a in angles:
        print(f"  {a:4.0f} deg: {reflection_loss_db(np.array([5.8e9]), tuned, a)[0]:5.1f} dB")

    # Easy build: graphite-painted shell + EVA foam + copper tape (or foil) backing.
    print("\nEasy build: graphite-painted shell + EVA foam + copper tape backing")
    for label, f0, band in (
        ("5.8 GHz", 5.8e9, np.linspace(5.2e9, 6.4e9, 25)),
        ("10 GHz", 10e9, np.linspace(9e9, 11e9, 25)),
    ):
        tuned_easy, _ = optimize_thicknesses(
            band, angles, [S(377.0), D(EVA, 8e-3)],
            max_thickness_m=20e-3, min_thickness_m=2e-3, seed=1, maxiter=80, popsize=8,
        )
        d = [layer for layer in tuned_easy if isinstance(layer, D)][0].thickness_m
        rl = [reflection_loss_db(np.array([f0]), tuned_easy, a)[0] for a in (0, 30, 45, 60)]
        added = (0.06 * d / 1e-3 + 0.05 + 0.03) * shell_area_m2 * 1000
        print(f"  {label}: foam {d*1e3:4.1f} mm -> RL "
              f"{rl[0]:5.1f}/{rl[1]:5.1f}/{rl[2]:5.1f}/{rl[3]:5.1f} dB (0/30/45/60 deg), "
              f"added mass ~{added:.0f} g")

    # Copper tape is a conductor, not a resistive sheet: as the outer layer it
    # just reflects, while as the backing it does the job of aluminium foil.
    # The last rows are the durable alternatives to bare graphite paint.
    print("\nEasy / durable sheet options, 5.8 GHz, 13.3 mm EVA, PEC backing")
    foam = D(EVA, 13.3e-3)
    options = {
        "copper tape as outer sheet": [S(0.02), foam],
        "graphite paint 377 ohm/sq": [S(377.0), foam],
        "graphite + 50 um PU coat": [S(377.0), D(PU, 50e-6), foam],
        "pencil graphite 500 ohm/sq": [S(500.0), foam],
        "carbon veil 500 + epoxy": [S(500.0), D(EPOXY, 100e-6), foam],
    }
    for name, stack in options.items():
        rl = [reflection_loss_db(np.array([5.8e9]), stack, a)[0] for a in (0, 30, 45)]
        print(f"  {name:28s} " + "/".join(f"{v:5.1f}" for v in rl) + " dB (0/30/45 deg)")

    freqs = np.linspace(2e9, 26e9, 481)
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.6))
    for name, st in stacks.items():
        axes[0].plot(freqs / 1e9, reflection_loss_db(freqs, st), label=name, lw=1.4)
    axes[0].set(xlabel="frequency [GHz]", ylabel="reflection loss [dB]", ylim=(0, 55),
                title="Buyable stacks, normal incidence")
    axes[0].grid(True, alpha=0.3)
    axes[0].legend(fontsize=6.5, loc="upper right")

    for a in angles:
        axes[1].plot(freqs / 1e9, reflection_loss_db(freqs, tuned, a),
                     label=f"tuned 5.8 GHz, {a:.0f} deg")
    axes[1].set(xlabel="frequency [GHz]", ylabel="reflection loss [dB]", ylim=(0, 55),
                title="Tuned shell: angle dependence")
    axes[1].grid(True, alpha=0.3)
    axes[1].legend(fontsize=8)

    _save(fig, "demo_drone_shell.png")


# ----------------------------------------------------------- altitude / radar
def demo_altitude_radar():
    """Radar coverage of a small drone versus altitude and range.

    Ground temperature is 30 C; the ICAO lapse rate is kept, so the profile is
    the standard atmosphere shifted to a hot surface day.  The radar is a
    ground-based X-band set (10 kW, 30 dBi, 10 GHz, 1 MHz, NF 3 dB).

    Coverage is free-space plus the radio horizon.  Ducting is diagnosed from
    the modified-refractivity profile but not propagated through a
    parabolic-equation solver, so the SNR numbers are the normal-atmosphere case.
    """
    ground_t_c = 30.0
    rh0_pct = 70.0
    humidity_scale_m = 2000.0
    earth_radius_m = 6371e3

    radar = dict(
        tx_power_w=10e3,
        antenna_gain_db=30,
        freq_hz=10e9,
        bandwidth_hz=1e6,
        noise_figure_db=3.0,
        system_losses_db=3.0,
    )
    snr_min_db = 13.0

    # Illustrative monostatic RCS at 10 GHz for a 250 g quad: bare airframe,
    # an easy painted-foam shell, and the tuned multilayer shell.
    targets = {
        "bare airframe 0.010 m2": 0.010,
        "easy shell 0.004 m2": 0.004,
        "tuned shell 0.0025 m2": 0.0025,
    }

    def atmosphere_profiles(h, humidity_scale_m=humidity_scale_m):
        atm = env.standard_atmosphere(h)
        temp_c = atm.temperature_K - 273.15 + (ground_t_c - 15.0)
        p_hpa = atm.pressure_Pa / 100.0
        rh = rh0_pct * np.exp(-h / humidity_scale_m)
        n_units = env.refractivity_n_units(temp_c, p_hpa, rh)
        m_units = n_units + 0.157 * h
        return temp_c, p_hpa, n_units, m_units

    def detection_range(rcs_m2):
        return env.max_detect_range_m(rcs_m2=rcs_m2, snr_min_db=snr_min_db, **radar)

    h = np.linspace(0, 4000, 801)
    temp_c, p_hpa, n_units, m_units = atmosphere_profiles(h)
    _, _, _, m_marine = atmosphere_profiles(h, humidity_scale_m=500.0)
    ducts = env.find_ducts(h, m_marine)

    print(f"Atmosphere with a {ground_t_c:.0f} C ground and {rh0_pct:.0f}% ground humidity")
    print(f"{'h [m]':>7s} {'T [C]':>8s} {'p [hPa]':>9s} {'N':>7s} {'M':>7s}")
    for hh in (0, 120, 250, 500, 1000, 2000, 3000):
        i = np.argmin(np.abs(h - hh))
        print(f"{h[i]:7.0f} {temp_c[i]:8.1f} {p_hpa[i]:9.1f} {n_units[i]:7.1f} {m_units[i]:7.1f}")
    if ducts:
        for d in ducts:
            print(f"  duct (RH scale height 500 m): {d['start_m']:.0f}-{d['end_m']:.0f} m, "
                  f"min dM/dh = {d['min_gradient']*1000:.0f} M-units/km")
    else:
        print("  no trapping layer (dM/dh >= 0 everywhere)")

    print("\nMonostatic detection range (SNR = 13 dB)")
    print(f"{'target':28s} {'slant [km]':>10s} {'ground@120m':>12s} {'ground@500m':>12s}")
    for name, rcs in targets.items():
        r = detection_range(rcs)
        print(f"{name:28s} {r/1000:10.2f} "
              f"{np.sqrt(max(r**2-120**2,0))/1000:12.2f} "
              f"{np.sqrt(max(r**2-500**2,0))/1000:12.2f}")

    horizon_120 = np.sqrt(2 * (4 / 3) * earth_radius_m * 120)
    print(f"\nradio horizon of a 120 m drone seen from the ground: {horizon_120/1000:.1f} km")
    print("  -> at these powers the target is detection-range limited, not horizon limited")

    fig, axes = plt.subplots(2, 2, figsize=(13, 9))

    ax = axes[0, 0]
    ax.plot(temp_c, h / 1000, color="tab:red", label="temperature [C]")
    ax.set(xlabel="temperature [C]", ylabel="altitude [km]",
           title=f"Temperature, ground = {ground_t_c:.0f} C")
    ax2 = ax.twiny()
    ax2.plot(n_units, h / 1000, color="tab:blue", label="N")
    ax2.set(xlabel="radio refractivity N [N-units]")
    ax.grid(True, alpha=0.3)

    ax = axes[0, 1]
    ax.plot(m_units, h / 1000, color="tab:purple", label="RH scale height 2 km")
    ax.plot(m_marine, h / 1000, color="tab:green", ls="--", label="RH scale height 0.5 km")
    for d in ducts:
        ax.axhspan(d["start_m"] / 1000, d["end_m"] / 1000, color="tab:orange", alpha=0.25,
                   label="trapping layer")
    ax.set(xlabel="modified refractivity M", ylabel="altitude [km]",
           title="M profile (duct shown when dM/dh < 0)")
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7)

    ranges = np.linspace(50, 6000, 600)
    ax = axes[1, 0]
    for name, rcs in targets.items():
        snr = env.radar_snr_db(range_m=np.sqrt(ranges**2 + 120**2), rcs_m2=rcs, **radar)
        ax.plot(ranges / 1000, snr, label=name)
    ax.axhline(snr_min_db, color="k", ls=":", label="13 dB threshold")
    ax.set(xlabel="ground range [km]", ylabel="SNR [dB]",
           title="SNR at 120 m altitude", ylim=(-10, 40))
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7)

    altitudes = np.linspace(0, 1000, 200)
    ax = axes[1, 1]
    for name, rcs in targets.items():
        r = detection_range(rcs)
        ground = np.sqrt(np.maximum(r**2 - altitudes**2, 0))
        ax.plot(ground / 1000, altitudes, label=name)
    ax.set(xlabel="detection ground range [km]", ylabel="altitude [m]",
           title="Detection contour vs altitude", xlim=(0, 4))
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=7)

    _save(fig, "demo_altitude_radar.png")


SECTIONS = {
    "shell": demo_drone_shell,
    "altitude": demo_altitude_radar,
}


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Run one flycam low-RCS design section (or all of them).",
    )
    parser.add_argument(
        "section",
        nargs="?",
        default="all",
        choices=[*SECTIONS, "all"],
        help="which section to run (default: all)",
    )
    args = parser.parse_args(argv)
    names = list(SECTIONS) if args.section == "all" else [args.section]
    for name in names:
        print(f"\n=== {name} ===")
        SECTIONS[name]()


if __name__ == "__main__":
    main()
