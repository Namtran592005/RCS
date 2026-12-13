"""Physical-optics RCS of the flying-wing CAD mesh: a real 3-D aspect sweep.

The mesh is the tessellated CAD shell (``output/flying_wing.stl``, made by
``cad/export_mesh.py``).  PO integrates the illuminated surface currents
exactly per triangle, so this captures the actual planform, the inlet lip and
the exhaust notch -- at X-band and above.

    .venv\\Scripts\\python.exe drone-low-rcs\\rcs_study.py

Read the limits in ``radarlab.po``: no edge diffraction, no multiple bounce, no
RAM.  The numbers are for relative comparison of aspects and shapes.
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

from radarlab import po

OUT = Path(__file__).resolve().parent / "output"
MESH = OUT / "flying_wing.stl"
FREQ_HZ = 10e9


def _save(fig, filename: str):
    OUT.mkdir(exist_ok=True)
    path = OUT / filename
    fig.tight_layout()
    fig.savefig(path, dpi=130)
    plt.close(fig)
    print(f"\nsaved {path}")


def demo_aspect():
    """Monostatic PO RCS versus azimuth and elevation."""
    tris = po.merge_triangles(po.read_stl(MESH)) / 1000.0  # the CAD is in mm, PO works in metres
    size = tris.reshape(-1, 3).max(axis=0) - tris.reshape(-1, 3).min(axis=0)
    print(f"mesh {MESH.name}: {len(tris)} triangles, {size[0]:.1f} x {size[1]:.1f} m")
    print(f"PO at {FREQ_HZ/1e9:g} GHz (lambda = {po.C0/FREQ_HZ*100:.1f} mm)")

    azimuth = np.arange(0.0, 360.0, 2.0)
    sigma_az = po.po_monostatic_rcs(tris, FREQ_HZ, po.aspect_directions(azimuth))
    db_az = po.rcs_db(sigma_az)

    elevation = np.arange(-40.0, 41.0, 2.0)
    sigma_el = po.po_monostatic_rcs(
        tris, FREQ_HZ, po.aspect_directions(np.zeros_like(elevation), elevation)
    )
    db_el = po.rcs_db(sigma_el)

    print(f"{'azimuth [deg]':>13s} {'RCS [dBsm]':>11s}")
    for angle in (0, 30, 60, 90, 120, 150, 180, 270):
        i = int(np.argmin(np.abs(azimuth - angle)))
        print(f"{azimuth[i]:13.0f} {db_az[i]:11.1f}")
    front = np.abs((azimuth + 180) % 360 - 180) <= 30
    print(f"\nfront sector (+-30 deg): median {np.median(db_az[front]):.1f} dBsm, "
          f"mean {np.mean(db_az[front]):.1f} dBsm")
    print(f"all aspects: median {np.median(db_az):.1f} dBsm, max {db_az.max():.1f} dBsm, "
          f"min {db_az.min():.1f} dBsm")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    axes[0].plot(azimuth, db_az, lw=1.0)
    axes[0].set(xlabel="azimuth [deg] (0 = nose-on)", ylabel="monostatic RCS [dBsm]",
                title="Azimuth sweep, PO, 10 GHz", xlim=(0, 360))
    axes[0].grid(True, alpha=0.3)
    axes[0].axvspan(330, 360, color="tab:green", alpha=0.1)
    axes[0].axvspan(0, 30, color="tab:green", alpha=0.1)

    axes[1].plot(elevation, db_el, lw=1.0, color="tab:orange")
    axes[1].set(xlabel="elevation [deg] (0 = level)", ylabel="monostatic RCS [dBsm]",
                title="Elevation sweep, nose-on, PO, 10 GHz")
    axes[1].grid(True, alpha=0.3)
    _save(fig, "rcs_aspect.png")


SECTIONS = {"aspect": demo_aspect}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run one part of the PO RCS study.")
    parser.add_argument("section", nargs="?", default="aspect",
                        choices=[*SECTIONS, "all"], help="which part to run")
    args = parser.parse_args(argv)
    names = list(SECTIONS) if args.section == "all" else [args.section]
    for name in names:
        print(f"\n=== {name} ===")
        SECTIONS[name]()


if __name__ == "__main__":
    main()
