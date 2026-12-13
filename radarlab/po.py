"""Physical optics on triangle meshes: high-frequency 3-D RCS of real shapes.

PO is the high-frequency limit of the surface-current integral over the
*illuminated* part of a perfectly conducting body:

    J_s = 2 n x H_inc        (on the lit side, 0 on the dark side)
    E_s = -j k eta / (4 pi R) exp(-j k R) int [ J_s - (J_s . k_s) k_s ] ...

This module evaluates the surface integral analytically per triangle
(Gordon's method), so the mesh can be coarse: the phase is integrated exactly,
not sampled.  The result is the full vector polarisation.

Limits (read before trusting a number):

* No edge diffraction (PTD/UTD): for sharp wedges -- a flying wing's leading
  edge -- the fringe currents are often the dominant return at nose-on
  aspects, so PO alone is optimistic there.
* No multiple bounce: a buried inlet or a dihedral is under-estimated.
* No material impedance: PEC only (RAM is not modelled).
* Shadowing is by orientation only (back-facing triangles are dropped).  That
  is exact for a convex body, approximate in cavities.

Validated in the tests against the exact flat-plate formula and the optical
limit of the Mie sphere.
"""
from __future__ import annotations

from pathlib import Path

import numpy as np

C0 = 299_792_458.0


# ----------------------------------------------------------------------- mesh
def read_stl(path: str | Path) -> np.ndarray:
    """Read a binary STL into an (n, 3, 3) float array of triangles."""
    data = Path(path).read_bytes()
    if len(data) < 84:
        raise ValueError(f"{path}: not a binary STL")
    count = int(np.frombuffer(data, dtype="<u4", count=1, offset=80)[0])
    body = np.frombuffer(data, dtype=np.uint8, count=count * 50, offset=84)
    if len(body) != count * 50:
        raise ValueError(f"{path}: truncated STL ({len(body)//50} of {count} triangles)")
    records = body.reshape(count, 50)
    vertices = records[:, 12:48].copy().view("<f4").reshape(count, 3, 3)
    return vertices.astype(float)


def write_stl(path: str | Path, triangles: np.ndarray) -> None:
    """Write triangles ((n, 3, 3)) as a binary STL."""
    tris = np.asarray(triangles, dtype=np.float32)
    n = len(tris)
    normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-30)
    record = np.zeros((n, 50), dtype=np.uint8)
    record[:, :12] = normals.astype("<f4").view(np.uint8).reshape(n, 12)
    record[:, 12:48] = tris.astype("<f4").view(np.uint8).reshape(n, 36)
    header = np.zeros(84, dtype=np.uint8)
    header[80:84] = np.array([n], dtype="<u4").view(np.uint8)
    Path(path).write_bytes(header.tobytes() + record.tobytes())


def triangle_normals(triangles: np.ndarray) -> np.ndarray:
    tris = np.asarray(triangles, dtype=float)
    normals = np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0])
    length = np.linalg.norm(normals, axis=1, keepdims=True)
    return normals / np.maximum(length, 1e-30)


def merge_triangles(triangles: np.ndarray, decimals: int = 9) -> np.ndarray:
    """Drop duplicated triangles (STL exports repeat shared facets)."""
    tris = np.asarray(triangles, dtype=float)
    keys = np.round(np.sort(tris.reshape(len(tris), 9).reshape(len(tris), 3, 3), axis=1)
                    .reshape(len(tris), 9), decimals)
    _, keep = np.unique(keys, axis=0, return_index=True)
    return tris[np.sort(keep)]


# ------------------------------------------------------------ PO integration
def _triangle_integral(triangles: np.ndarray, normals: np.ndarray, w: np.ndarray) -> np.ndarray:
    """Integral of exp(j w.r) over each triangle, vectorised (Gordon's method)."""
    tris = np.asarray(triangles, dtype=float)
    n = len(tris)
    area = 0.5 * np.linalg.norm(np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]), axis=1)
    edge_len = np.max(
        np.linalg.norm(np.roll(tris, -1, axis=1) - tris, axis=2), axis=1
    )
    w_dot_n = normals @ w
    w_par = w[None, :] - w_dot_n[:, None] * normals
    w_par_norm2 = np.sum(w_par * w_par, axis=1)

    # Near edge-on triangles (tiny in-plane phase gradient) are numerically
    # singular in Gordon's formula; there the phase is constant and the area
    # approximation is accurate to O(phase^2).
    flat = np.sqrt(w_par_norm2) * edge_len < 0.5
    total = np.zeros(n, dtype=complex)
    total[flat] = area[flat] * np.exp(1j * (tris[flat].mean(axis=1) @ w))

    for i in range(3):
        r0 = tris[:, i, :]
        e = tris[:, (i + 1) % 3, :] - r0
        cross = np.cross(w_par, e)
        cross_n = np.sum(cross * normals, axis=1)
        e_dot_w = e @ w
        phase0 = np.exp(1j * (r0 @ w))
        num = cross_n * phase0 * (np.exp(1j * e_dot_w) - 1.0)
        den = -w_par_norm2 * e_dot_w
        ok = ~flat & (np.abs(e_dot_w) > 1e-12 * np.linalg.norm(w) * np.linalg.norm(e, axis=1))
        total[ok] += num[ok] / den[ok]
        # edge perpendicular to w (0/0): the limit of (exp(j e.w) - 1)/e.w is j
        limit = ~flat & ~ok
        total[limit] += -1j * cross_n[limit] * phase0[limit] / w_par_norm2[limit]
    return total


def _polarisation_basis(k: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Two unit vectors perpendicular to k (horizontality is arbitrary)."""
    k = k / np.linalg.norm(k)
    seed = np.array([0.0, 0.0, 1.0]) if abs(k[2]) < 0.9 else np.array([0.0, 1.0, 0.0])
    e1 = np.cross(k, seed)
    e1 /= np.linalg.norm(e1)
    e2 = np.cross(k, e1)
    return e1, e2


def po_monostatic_rcs(
    triangles: np.ndarray,
    freq_hz: float,
    directions,
    polarization: str = "average",
) -> np.ndarray:
    """Monostatic PO RCS [m^2] of a PEC triangle mesh.

    ``directions`` are incident propagation unit vectors (from the radar
    towards the target); the return goes back along ``-k``.  ``polarization``
    is ``"average"`` (mean of two orthogonal incident polarisations), ``"h"``
    or ``"v"`` (arbitrary perpendicular pair -- for a flat plate they agree).
    """
    tris = np.asarray(triangles, dtype=float)
    normals = triangle_normals(tris)
    k_vec = 2.0 * np.pi * freq_hz / C0
    dirs = np.atleast_2d(np.asarray(directions, dtype=float))
    dirs = dirs / np.linalg.norm(dirs, axis=1, keepdims=True)

    out = np.zeros(len(dirs))
    for d, k_i in enumerate(dirs):
        lit = normals @ k_i < 0.0
        if not np.any(lit):
            continue
        w = -2.0 * k_vec * k_i
        integral = _triangle_integral(tris[lit], normals[lit], w)
        e1, e2 = _polarisation_basis(k_i)
        pols = {"average": (e1, e2), "h": (e1,), "v": (e2,)}[polarization]
        sigma = 0.0
        for e0 in pols:
            # J' = n x (k_i x e0); the factor 2 is the PO current 2 n x H.
            jp = np.cross(normals[lit], np.cross(k_i, e0))
            current = (jp * integral[:, None]).sum(axis=0)
            amp = current - np.dot(current, k_i) * k_i
            sigma += k_vec**2 / np.pi * float(np.real(np.vdot(amp, amp)))
        out[d] = sigma / len(pols)
    return out


def rcs_db(sigma_m2):
    return 10.0 * np.log10(np.maximum(sigma_m2, 1e-30))


def aspect_directions(azimuth_deg, elevation_deg=0.0) -> np.ndarray:
    """Incident directions for a target-facing sweep.

    Azimuth 0 is nose-on (from +x), 90 is from +y (left side); elevation
    positive means the radar is above the target.
    """
    az = np.deg2rad(np.asarray(azimuth_deg, dtype=float))
    el = np.deg2rad(np.asarray(elevation_deg, dtype=float))
    az, el = np.broadcast_arrays(az, el)
    # direction the wave travels: from the radar towards the target
    return -np.stack([np.cos(el) * np.cos(az), np.cos(el) * np.sin(az), np.sin(el)], axis=-1)
