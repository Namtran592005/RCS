"""How far can the drone's RCS be pushed, and what does that buy in range?

Detection range goes as the fourth root of RCS, so the study asks two things:
what RCS is needed for a 1-2 km detection against different radars, and what
a realistic treatment budget (RAM, edge care, inlet shielding) actually
delivers.

The RAM number is computed with :mod:`radarlab.absorber`; the baseline is the
PO aspect sweep of the CAD mesh (:mod:`radarlab.po`).  The non-RAM measures are
literature estimates, marked as such -- the sandbox cannot simulate a serrated
edge or an S-duct.

    .venv\\Scripts\\python.exe drone-low-rcs\\stealth_study.py
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from radarlab import absorber as ab
from radarlab import environment as env
from radarlab import po
from radarlab.materials import ETA0, Medium

OUT = Path(__file__).resolve().parent / "output"

SNR_MIN_DB = 13.0
FREQ_HZ = 10e9

RADARS = {
    "fighter AESA": dict(
        tx_power_w=10e3, antenna_gain_db=35, freq_hz=FREQ_HZ,
        bandwidth_hz=1e3, noise_figure_db=4.0, system_losses_db=6.0,
    ),
    "long-range X-band": dict(
        tx_power_w=1e6, antenna_gain_db=40, freq_hz=FREQ_HZ,
        bandwidth_hz=1e3, noise_figure_db=4.0, system_losses_db=6.0,
    ),
    "short-range anti-drone": dict(
        tx_power_w=10.0, antenna_gain_db=20, freq_hz=FREQ_HZ,
        bandwidth_hz=1e3, noise_figure_db=5.0, system_losses_db=4.0,
    ),
}

# PO front-sector median of the CAD mesh (rcs_study output), dBsm.
PO_BASELINE_DBSM = -4.4
# Literature estimates the sandbox cannot simulate, dB.
ASSUMED_MEASURES = [
    ("RAM on the leading edges and inlet lip", "computed", None),
    ("Planform edge alignment (parallel edges)", "assumed", 8.0),
    ("Serrated / absorbing trailing edges", "assumed", 4.0),
    ("S-duct inlet + shielded exhaust", "assumed", 8.0),
    ("Gap, antenna and surface-current management", "assumed", 6.0),
]


def _save(fig, filename: str):
    OUT.mkdir(exist_ok=True)
    path = OUT / filename
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    print(f"\nsaved {path}")


def ram_loss_db() -> float:
    """Reflection loss of the easy RAM stack at 10 GHz (PEC backing)."""
    eva = Medium("eva_foam", eps_inf=1.15, tan_delta=0.002)
    stack = [ab.ResistiveSheet(377.0), ab.DielectricLayer(eva, 7.7e-3)]
    return float(ab.reflection_loss_db(np.array([FREQ_HZ]), stack)[0])


def required_rcs_m2(radar: dict, range_m: float) -> float:
    snr_at_1 = env.radar_snr_db(rcs_m2=1.0, range_m=range_m, **radar)
    return 10.0 ** ((SNR_MIN_DB - snr_at_1) / 10.0)


def detection_range_km(radar: dict, rcs_m2: float) -> float:
    return env.max_detect_range_m(rcs_m2=rcs_m2, snr_min_db=SNR_MIN_DB, **radar) / 1000.0


def demo_range():
    """RCS needed for 1-2 km, and the range each RCS milestone buys."""
    ram = ram_loss_db()
    budget = PO_BASELINE_DBSM - ram - sum(v for _, kind, v in ASSUMED_MEASURES if kind == "assumed")
    milestones = {
        "PO baseline (untreated)": PO_BASELINE_DBSM,
        "+ RAM only": PO_BASELINE_DBSM - ram,
        "+ full treatment budget": budget,
        "goal for 1 km": 0.0,
        "goal for 2 km": 0.0,
    }

    print("RCS needed for a 1 km / 2 km detection (SNR 13 dB, 10 GHz)")
    print(f"{'radar':26s} {'1 km [dBsm]':>12s} {'2 km [dBsm]':>12s} {'200 km [dBsm]':>14s}")
    for name, radar in RADARS.items():
        r1 = 10 * np.log10(required_rcs_m2(radar, 1000.0))
        r2 = 10 * np.log10(required_rcs_m2(radar, 2000.0))
        r200 = 10 * np.log10(required_rcs_m2(radar, 200e3))
        print(f"{name:26s} {r1:12.1f} {r2:12.1f} {r200:14.1f}")
    milestones["goal for 1 km"] = 10 * np.log10(required_rcs_m2(RADARS["fighter AESA"], 1000.0))
    milestones["goal for 2 km"] = 10 * np.log10(required_rcs_m2(RADARS["fighter AESA"], 2000.0))

    print(f"\nRAM stack at 10 GHz: {ram:.1f} dB reflection loss")
    print(f"treatment budget: PO {PO_BASELINE_DBSM:.1f} dBsm - RAM {ram:.1f} dB - "
          f"assumed {sum(v for _, k, v in ASSUMED_MEASURES if k == 'assumed'):.0f} dB "
          f"= {budget:.1f} dBsm")

    print(f"\n{'RCS milestone':28s} {'dBsm':>7s} " + " ".join(f"{n:>22s}" for n in RADARS))
    for label, dbsm in milestones.items():
        if label.startswith("goal"):
            continue
        rcs = 10 ** (dbsm / 10)
        row = " ".join(f"{detection_range_km(r, rcs):22.1f}" for r in RADARS.values())
        print(f"{label:28s} {dbsm:7.1f} {row}")

    fig, ax = plt.subplots(figsize=(8.6, 5.0))
    rcs_axis = np.linspace(-80, 30, 300)
    for name, radar in RADARS.items():
        ranges = [detection_range_km(radar, 10 ** (d / 10)) for d in rcs_axis]
        ax.plot(rcs_axis, ranges, label=name)
    for label, dbsm, style in (
        ("PO baseline", PO_BASELINE_DBSM, ":"),
        ("+ RAM", PO_BASELINE_DBSM - ram, "--"),
        ("+ full budget", budget, "-"),
    ):
        ax.axvline(dbsm, color="k", ls=style, lw=1.0)
        ax.text(dbsm + 1, 180, label, rotation=90, fontsize=7, va="top")
    ax.axhspan(1.0, 2.0, color="tab:green", alpha=0.2, label="1-2 km goal")
    ax.set(xlabel="target RCS [dBsm]", ylabel="detection range [km]",
           title="Detection range vs RCS (SNR 13 dB, 10 GHz)")
    ax.set_yscale("log")
    ax.set_ylim(0.05, 400)
    ax.grid(True, alpha=0.3)
    ax.legend(fontsize=8)
    _save(fig, "stealth_range.png")


def demo_measures():
    """What each measure contributes, and where the remaining gap is."""
    ram = ram_loss_db()
    print(f"{'measure':48s} {'dRCS [dB]':>10s}  basis")
    total = 0.0
    for name, kind, value in ASSUMED_MEASURES:
        value = ram if kind == "computed" else value
        total += value
        print(f"{name:48s} {value:10.1f}  {kind}")
    final_dbsm = PO_BASELINE_DBSM - total
    print(f"{'total':48s} {total:10.1f}")
    print(f"\nresulting front-sector RCS: {final_dbsm:.1f} dBsm "
          f"({10**(final_dbsm/10):.2e} m2)")

    print(f"\n{'radar':26s} {'range [km]':>11s}")
    for name, radar in RADARS.items():
        print(f"{name:26s} {detection_range_km(radar, 10**(final_dbsm/10)):11.2f}")
    print("\nGap to 1-2 km against the fighter radar:")
    for goal_km in (1.0, 2.0):
        need = 10 * np.log10(required_rcs_m2(RADARS["fighter AESA"], goal_km * 1000))
        print(f"  {goal_km:g} km needs {need:.1f} dBsm, i.e. a further {final_dbsm - need:.1f} dB")


SECTIONS = {"range": demo_range, "measures": demo_measures}


def main(argv=None):
    import argparse

    parser = argparse.ArgumentParser(description="Run one part of the stealth study.")
    parser.add_argument("section", nargs="?", default="all",
                        choices=[*SECTIONS, "all"], help="which part to run")
    args = parser.parse_args(argv)
    names = list(SECTIONS) if args.section == "all" else [args.section]
    for name in names:
        print(f"\n=== {name} ===")
        SECTIONS[name]()


if __name__ == "__main__":
    main()
