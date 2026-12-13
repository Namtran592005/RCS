"""Tessellate the flying-wing shell into an STL for the PO study.

Run from the project root with the CAD environment:

    .cad-venv\\Scripts\\python.exe drone-low-rcs\\cad\\export_mesh.py
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

from flying_wing import flying_wing_shell

OUT = Path(__file__).resolve().parents[1] / "output" / "flying_wing.stl"
TOLERANCE_MM = 5.0
ANGULAR_TOLERANCE_RAD = 0.25


def main():
    shape = flying_wing_shell()
    vertices, triangles = shape.tessellate(TOLERANCE_MM, ANGULAR_TOLERANCE_RAD)
    verts = np.array([[v.X, v.Y, v.Z] for v in vertices], dtype=np.float32)
    tris = verts[np.asarray(triangles)]
    normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-30)

    n = len(tris)
    record = np.zeros((n, 50), dtype=np.uint8)
    record[:, :12] = normals.astype("<f4").view(np.uint8).reshape(n, 12)
    record[:, 12:48] = tris.astype("<f4").view(np.uint8).reshape(n, 36)
    header = np.zeros(84, dtype=np.uint8)
    header[80:84] = np.array([n], dtype="<u4").view(np.uint8)
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_bytes(header.tobytes() + record.tobytes())
    print(f"wrote {OUT} ({n} triangles, tolerance {TOLERANCE_MM} mm)")


if __name__ == "__main__":
    main()
