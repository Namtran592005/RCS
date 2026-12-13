"""2-D FDTD solver (TMz) with a CPML absorbing boundary and a plane-wave
total-field/scattered-field (TF/SF) source.

The solver is intentionally compact and readable rather than fast.  It is
meant for relative comparisons -- shaping, thin coatings, material loss --
and it is validated against the exact cylinder series in :mod:`radarlab.rcs2d`.

Coordinates: ``x = i*dx``, ``y = j*dx``.  Fields are TMz (``Ez``, ``Hx``,
``Hy``).  Materials are non-magnetic with a scalar relative permittivity and
an effective conductivity evaluated at the simulation frequency.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.special import hankel2

from .materials import C0, EPS0, ETA0, MU0, Medium


def cpml_coefficients(n: int, npml: int, dx: float, dt: float, m: float = 3.0,
                      kappa_max: float = 5.0, alpha_max: float = 0.02):
    """Return ``(b, c, kappa)`` CPML arrays of length ``n``."""
    sigma_max = 0.8 * (m + 1) / (ETA0 * dx)
    u = np.zeros(n)
    depth = np.arange(npml, 0, -1, dtype=float) / npml
    if 2 * npml > n:
        raise ValueError("PML thicker than half the grid")
    u[:npml] = depth
    u[n - npml:] = depth[::-1]

    sigma = sigma_max * u**m
    kappa = 1.0 + (kappa_max - 1.0) * u**m
    alpha = alpha_max * (1.0 - u)
    b = np.exp(-(sigma / kappa + alpha) * dt / EPS0)
    denom = sigma * kappa + kappa**2 * alpha
    c = np.zeros_like(sigma)
    np.divide(sigma * (b - 1.0), denom, out=c, where=denom != 0)
    return b, c, kappa


def gaussian_pulse(t: float, f0: float, tau: float | None = None, t0: float | None = None) -> float:
    """Gaussian-modulated cosine, centred on ``f0``."""
    tau = 2.0 / f0 if tau is None else tau
    t0 = 4.0 / f0 if t0 is None else t0
    s = (t - t0) / tau
    return float(np.exp(-s * s) * np.cos(2.0 * np.pi * f0 * (t - t0)))


class _Incident1D:
    """Auxiliary 1-D grid carrying the incident plane wave along x."""

    def __init__(self, nx: int, dx: float, dt: float, bx, cx, kx, source_index: int):
        self.nx, self.dx, self.dt = nx, dx, dt
        self.ez = np.zeros(nx)
        self.hy = np.zeros(nx - 1)
        self.psi_ez = np.zeros(nx)
        self.psi_hy = np.zeros(nx - 1)
        self.bx, self.cx, self.kx = bx, cx, kx
        self.bx_h = 0.5 * (bx[:-1] + bx[1:])
        self.cx_h = 0.5 * (cx[:-1] + cx[1:])
        self.kx_h = 0.5 * (kx[:-1] + kx[1:])
        self.source_index = source_index

    def update_h(self):
        deriv = (self.ez[1:] - self.ez[:-1]) / self.dx
        self.psi_hy = self.bx_h * self.psi_hy + self.cx_h * deriv
        self.hy += self.dt / MU0 * (deriv / self.kx_h + self.psi_hy)

    def update_e(self, source: float):
        deriv = (self.hy[1:] - self.hy[:-1]) / self.dx
        self.psi_ez[1:-1] = (
            self.bx[1:-1] * self.psi_ez[1:-1] + self.cx[1:-1] * deriv
        )
        self.ez[1:-1] += self.dt / EPS0 * (
            deriv / self.kx[1:-1] + self.psi_ez[1:-1]
        )
        self.ez[self.source_index] += source


@dataclass
class FDTDResult:
    freq_hz: float
    angles_rad: np.ndarray
    scattering_width_m: np.ndarray
    probe_radius_m: float
    incident_spectrum: complex
    snapshots: list[np.ndarray] | None = None

    def scattering_width_db(self, ref_m: float = 1.0):
        return 10.0 * np.log10(np.maximum(self.scattering_width_m, 1e-30) / ref_m)


class FDTD2D:
    """TMz FDTD grid with CPML and a TF/SF plane wave travelling along +x."""

    def __init__(self, nx: int, ny: int, dx: float, npml: int = 12, cfl: float = 0.9):
        if nx < 4 * npml or ny < 4 * npml:
            raise ValueError("grid too small for the requested PML")
        self.nx, self.ny, self.dx = nx, ny, dx
        self.dy = dx
        self.dt = cfl / (C0 * np.sqrt(1.0 / dx**2 + 1.0 / self.dy**2))
        self.npml = npml

        self.ez = np.zeros((nx, ny))
        self.hx = np.zeros((nx, ny - 1))
        self.hy = np.zeros((nx - 1, ny))
        self.psi_hxy = np.zeros((nx, ny - 1))
        self.psi_hyx = np.zeros((nx - 1, ny))
        self.psi_ezx = np.zeros((nx, ny))
        self.psi_ezy = np.zeros((nx, ny))

        self.eps_r = np.ones((nx, ny))
        self.sigma = np.zeros((nx, ny))
        self.pec = np.zeros((nx, ny), dtype=bool)
        self.ca = np.ones((nx, ny))
        self.cb = np.zeros((nx, ny))
        self._update_coefficients()

        self.bx, self.cx, self.kx = cpml_coefficients(nx, npml, dx, self.dt)
        self.by, self.cy, self.ky = cpml_coefficients(ny, npml, dx, self.dt)
        self.bx_h = 0.5 * (self.bx[:-1] + self.bx[1:])
        self.cx_h = 0.5 * (self.cx[:-1] + self.cx[1:])
        self.kx_h = 0.5 * (self.kx[:-1] + self.kx[1:])
        self.by_h = 0.5 * (self.by[:-1] + self.by[1:])
        self.cy_h = 0.5 * (self.cy[:-1] + self.cy[1:])
        self.ky_h = 0.5 * (self.ky[:-1] + self.ky[1:])

        self.inc: _Incident1D | None = None
        self.tfsf: tuple[int, int, int, int] | None = None
        self._probe = None
        self._freq = None

    # ------------------------------------------------------------- geometry
    @property
    def shape(self):
        return self.nx, self.ny

    def _grid_xy(self):
        x = np.arange(self.nx) * self.dx
        y = np.arange(self.ny) * self.dy
        return np.meshgrid(x, y, indexing="ij")

    def add_medium(self, mask, medium: Medium | None = None, freq_hz: float = 10e9,
                   temp_c: float = 20.0, eps_r: float | None = None,
                   sigma: float | None = None, pec: bool = False,
                   pec_if_skin_depth_below_cells: float = 0.5):
        """Assign a material to every cell where ``mask`` is true.

        A conductor whose skin depth is much smaller than a cell is turned
        into a PEC automatically (pass ``pec_if_skin_depth_below_cells=None``
        to disable that).
        """
        mask = np.asarray(mask, dtype=bool)
        if pec:
            self.pec |= mask
            return self
        if medium is not None:
            eps = medium.eps_r(freq_hz, temp_c)
            eps_real = float(np.real(eps))
            sigma_eff = float(-np.imag(eps) * 2.0 * np.pi * freq_hz * EPS0)
            if (
                pec_if_skin_depth_below_cells is not None
                and sigma_eff > 0
                and np.sqrt(2.0 / (2.0 * np.pi * freq_hz * MU0 * sigma_eff))
                < pec_if_skin_depth_below_cells * self.dx
            ):
                self.pec |= mask
                return self
        else:
            eps_real = 1.0 if eps_r is None else float(eps_r)
            sigma_eff = 0.0 if sigma is None else float(sigma)
        self.eps_r[mask] = max(eps_real, 1e-6)
        self.sigma[mask] = sigma_eff
        self._update_coefficients()
        return self

    def add_circle(self, cx_m: float, cy_m: float, radius_m: float, **kwargs):
        x, y = self._grid_xy()
        return self.add_medium((x - cx_m) ** 2 + (y - cy_m) ** 2 <= radius_m**2, **kwargs)

    def add_rect(self, x0_m: float, y0_m: float, x1_m: float, y1_m: float, **kwargs):
        x, y = self._grid_xy()
        mask = (x >= x0_m) & (x <= x1_m) & (y >= y0_m) & (y <= y1_m)
        return self.add_medium(mask, **kwargs)

    def add_polygon(self, vertices_m, **kwargs):
        """Even-odd fill of a polygon given as ``[(x, y), ...]``."""
        verts = np.asarray(vertices_m, dtype=float)
        x, y = self._grid_xy()
        inside = np.zeros(x.shape, dtype=bool)
        j = len(verts) - 1
        for i in range(len(verts)):
            xi, yi = verts[i]
            xj, yj = verts[j]
            crosses = ((yi > y) != (yj > y)) & (
                x < (xj - xi) * (y - yi) / (yj - yi + 1e-30) + xi
            )
            inside ^= crosses
            j = i
        return self.add_medium(inside, **kwargs)

    def _update_coefficients(self):
        loss = self.sigma * self.dt / (2.0 * EPS0 * self.eps_r)
        self.ca = (1.0 - loss) / (1.0 + loss)
        self.cb = (self.dt / EPS0) / (self.eps_r * (1.0 + loss))

    # ----------------------------------------------------------------- source
    def setup_plane_wave(self, margin: int = 8):
        """Create the 1-D incident grid and the TF/SF box."""
        m = self.npml + margin
        i0, i1 = m, self.nx - m - 1
        j0, j1 = m, self.ny - m - 1
        if not (i0 < i1 and j0 < j1):
            raise ValueError("not enough room for the TF/SF box")
        source_index = i0 - 6
        self.inc = _Incident1D(
            self.nx, self.dx, self.dt, self.bx, self.cx, self.kx, source_index
        )
        self.tfsf = (i0, i1, j0, j1)
        return self

    # ------------------------------------------------------------------- run
    def run(
        self,
        nsteps: int,
        f0: float,
        probe_center_m: tuple[float, float],
        probe_radius_m: float,
        n_probe: int = 180,
        snapshot_every: int | None = None,
    ):
        """Time-step the grid and return the bistatic scattering width at ``f0``.

        The probe circle must lie inside the TF/SF box and enclose the target.
        """
        if self.inc is None or self.tfsf is None:
            self.setup_plane_wave()
        i0, i1, j0, j1 = self.tfsf
        inc = self.inc
        assert inc is not None

        cx, cy = probe_center_m
        theta = np.arange(n_probe) * 2.0 * np.pi / n_probe
        px = cx + probe_radius_m * np.cos(theta)
        py = cy + probe_radius_m * np.sin(theta)
        ix = np.clip((px / self.dx).astype(int), 0, self.nx - 2)
        iy = np.clip((py / self.dy).astype(int), 0, self.ny - 2)
        fx = px / self.dx - ix
        fy = py / self.dy - iy

        omega = 2.0 * np.pi * f0
        probe_hat = np.zeros(n_probe, dtype=complex)
        einc_hat = 0.0 + 0.0j
        i_ref = (i0 + i1) // 2

        snapshots = []
        for step in range(nsteps):
            t = step * self.dt

            # --- magnetic field update
            curl_x = (self.ez[:, 1:] - self.ez[:, :-1]) / self.dy
            self.psi_hxy = self.by_h[None, :] * self.psi_hxy + self.cy_h[None, :] * curl_x
            self.hx -= self.dt / MU0 * (curl_x / self.ky_h[None, :] + self.psi_hxy)

            curl_y = (self.ez[1:, :] - self.ez[:-1, :]) / self.dx
            self.psi_hyx = self.bx_h[:, None] * self.psi_hyx + self.cx_h[:, None] * curl_y
            self.hy += self.dt / MU0 * (curl_y / self.kx_h[:, None] + self.psi_hyx)

            # --- TF/SF H corrections (uses incident Ez at time t)
            self.hy[i0 - 1, :] -= self.dt / (MU0 * self.dx) * inc.ez[i0]
            self.hy[i1, :] += self.dt / (MU0 * self.dx) * inc.ez[i1]

            inc.update_h()

            # --- electric field update
            raw_x = np.zeros_like(self.ez)
            raw_x[1:-1] = (self.hy[1:] - self.hy[:-1]) / self.dx
            raw_y = np.zeros_like(self.ez)
            raw_y[:, 1:-1] = (self.hx[:, 1:] - self.hx[:, :-1]) / self.dy

            self.psi_ezx[1:-1] = (
                self.bx[1:-1, None] * self.psi_ezx[1:-1]
                + self.cx[1:-1, None] * raw_x[1:-1]
            )
            self.psi_ezy[:, 1:-1] = (
                self.by[None, 1:-1] * self.psi_ezy[:, 1:-1]
                + self.cy[None, 1:-1] * raw_y[:, 1:-1]
            )
            curl = (
                raw_x / self.kx[:, None]
                + self.psi_ezx
                - raw_y / self.ky[None, :]
                - self.psi_ezy
            )
            self.ez[1:-1, 1:-1] = (
                self.ca[1:-1, 1:-1] * self.ez[1:-1, 1:-1]
                + self.cb[1:-1, 1:-1] * curl[1:-1, 1:-1]
            )
            self.ez[self.pec] = 0.0

            # --- TF/SF E corrections (uses incident Hy at time t+dt/2)
            self.ez[i0, :] -= self.dt / (EPS0 * self.dx) * inc.hy[i0 - 1]
            self.ez[i1, :] += self.dt / (EPS0 * self.dx) * inc.hy[i1]

            inc.update_e(gaussian_pulse(t + self.dt, f0))

            # --- frequency-domain accumulation at the probe circle
            phase = np.exp(-1j * omega * (step + 1) * self.dt) * self.dt
            ez_b = (
                self.ez[ix, iy] * (1 - fx) * (1 - fy)
                + self.ez[ix + 1, iy] * fx * (1 - fy)
                + self.ez[ix, iy + 1] * (1 - fx) * fy
                + self.ez[ix + 1, iy + 1] * fx * fy
            )
            einc_b = inc.ez[ix] * (1 - fx) + inc.ez[ix + 1] * fx
            probe_hat += (ez_b - einc_b) * phase
            einc_hat += inc.ez[i_ref] * phase

            if snapshot_every and step % snapshot_every == 0:
                snapshots.append(self.ez.copy())

        k = omega / C0
        coeffs = np.fft.fft(probe_hat) / n_probe
        orders = np.arange(n_probe)
        orders[orders > n_probe // 2] -= n_probe
        hankel = hankel2(orders, k * probe_radius_m)
        usable = np.abs(orders) <= int(k * probe_radius_m + 10)
        spectral = np.zeros_like(coeffs)
        spectral[usable] = (
            coeffs[usable] / hankel[usable] * np.exp(0.5j * np.pi * orders[usable])
        )

        phi = np.linspace(-np.pi, np.pi, 721)
        far = np.exp(1j * np.outer(phi, orders)) @ spectral
        width = 4.0 / k * np.abs(far) ** 2 / max(abs(einc_hat) ** 2, 1e-30)

        result = FDTDResult(f0, phi, width, probe_radius_m, einc_hat, snapshots or None)
        return result
