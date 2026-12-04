# Vendored from github.com/devsoniclk/qkd-link (MIT), same author.
"""Asymptotic decoy-state BB84 key rate (GLLP formula with ideal decoy estimation,
H.-K. Lo, X. Ma, K. Chen, PRL 94, 230504, 2005):

    R = q * { -Q_mu * f * H2(E_mu) + Q_1 * [1 - H2(e_1)] }

with channel transmittance eta = eta_det * 10^(-(alpha*L + extra_loss_db)/10).
This is an upper-bound style planning model: infinite key length, ideal decoys,
no finite-size or device-imperfection penalties. Real links deliver less.
"""
from __future__ import annotations
import math
from dataclasses import dataclass, replace
from typing import List, Tuple


def h2(x: float) -> float:
    if x <= 0 or x >= 1:
        return 0.0
    return -x * math.log2(x) - (1 - x) * math.log2(1 - x)


@dataclass(frozen=True)
class Link:
    alpha_db_per_km: float = 0.2     # standard SMF-28 at 1550 nm
    extra_loss_db: float = 0.0       # connectors, splices, switches
    eta_det: float = 0.1             # detector efficiency (incl. receiver optics)
    dark_prob: float = 1e-6          # Y0, background count probability per pulse
    misalignment: float = 0.01       # e_d, optical error rate
    ec_efficiency: float = 1.16      # f, error-correction inefficiency
    sifting: float = 0.5             # q, BB84 basis sifting (0.5 standard; ~1 efficient BB84)
    rep_rate_hz: float = 1e9         # source repetition rate
    mu: float = 0.5                  # signal mean photon number

    def validate(self):
        if not 0 < self.eta_det <= 1 or not 0 <= self.misalignment < 0.5 or not 0 < self.sifting <= 1:
            raise ValueError("eta_det in (0,1], misalignment in [0,0.5), sifting in (0,1]")
        if self.mu <= 0 or self.alpha_db_per_km < 0 or self.dark_prob < 0 or self.ec_efficiency < 1:
            raise ValueError("mu>0, alpha>=0, dark_prob>=0, ec_efficiency>=1")


def transmittance(link: Link, km: float) -> float:
    return link.eta_det * 10 ** (-(link.alpha_db_per_km * km + link.extra_loss_db) / 10)


def rate_per_pulse(link: Link, km: float) -> float:
    link.validate()
    if km < 0:
        raise ValueError("distance must be >= 0")
    eta, mu, y0, ed = transmittance(link, km), link.mu, link.dark_prob, link.misalignment
    e0 = 0.5
    q_mu = y0 + 1 - math.exp(-eta * mu)
    e_mu = (e0 * y0 + ed * (1 - math.exp(-eta * mu))) / q_mu
    y1 = y0 + eta
    e1 = (e0 * y0 + ed * eta) / y1
    q1 = y1 * mu * math.exp(-mu)
    r = link.sifting * (-q_mu * link.ec_efficiency * h2(e_mu) + q1 * (1 - h2(e1)))
    return max(0.0, r)


def key_rate_bps(link: Link, km: float) -> float:
    return rate_per_pulse(link, km) * link.rep_rate_hz


def optimise_mu(link: Link, km: float) -> Tuple[float, float]:
    best = (link.mu, rate_per_pulse(link, km))
    for i in range(1, 100):
        mu = i / 100
        r = rate_per_pulse(replace(link, mu=mu), km)
        if r > best[1]:
            best = (mu, r)
    return best


def max_distance(link: Link, optimise: bool = True, step: float = 0.5, limit: float = 1000.0) -> float:
    """Largest distance (km) with a positive key rate, to within `step`."""
    d = 0.0
    while d <= limit:
        r = optimise_mu(link, d)[1] if optimise else rate_per_pulse(link, d)
        if r <= 0:
            return max(0.0, d - step)
        d += step
    return limit


def sweep(link: Link, distances: List[float], optimise: bool = True):
    rows = []
    for km in distances:
        if optimise:
            mu, r = optimise_mu(link, km)
        else:
            mu, r = link.mu, rate_per_pulse(link, km)
        rows.append({"km": km, "mu": mu, "loss_db": link.alpha_db_per_km * km + link.extra_loss_db,
                     "rate_per_pulse": r, "key_bps": r * link.rep_rate_hz})
    return rows
