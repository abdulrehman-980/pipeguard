"""Module 5 - Probabilistic (reliability-based) remaining life by Monte Carlo.

The deterministic module 4 answers "when does the safe pressure fall to MAOP?"
using a safety factor.  This module instead treats the uncertain inputs as
random variables and answers "what is the probability that the defect has
failed by year T?", the approach of reliability-based integrity management
(e.g. CSA Z662 Annex O; Caleyo et al. 2002; Zhou 2010).

Random variables (one sample = one possible "true" state of the defect):

* d0  - measured depth + ILI sizing error (normal; tool accuracy given as
        ± fraction of t at a confidence level, e.g. ±10 %t at 80 %)
* L0  - measured length + sizing error (normal)
* t   - wall thickness (normal, small COV)
* σy  - actual yield strength (normal, mean = bias × SMYS)
* σu  - actual tensile strength (normal, mean = bias × SMTS)
* r_d - depth growth rate (lognormal, mean and COV)
* P   - operating pressure (normal, mean and COV)
* X_m - model-error factor on burst pressure (normal, mean 1)

Limit states for each sample, solved exactly for the failure time:

* Burst : g1(T) = X_m · P_f(d(T), L(T)) − P          (Pf from the chosen method)
* Leak  : g2(T) = 0.8·t − d(T)                     (wall-penetration proxy)

PoF(T) = fraction of samples whose first failure time ≤ T.
Reliability index β = −Φ⁻¹(PoF).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, asdict

import numpy as np
import pandas as pd
from statistics import NormalDist

_ND = NormalDist()
METHODS = ("B31G original", "B31G modified", "DNV-RP-F101")


# ---------------------------------------------------------------------------
# Vectorised burst-pressure models (same equations as integrity.py)
# ---------------------------------------------------------------------------
def pf_vectorised(method: str, D, t, d, L, sy, su) -> np.ndarray:
    """Burst pressure (MPa) for arrays of inputs.  d is clipped to [0, 0.999 t].

    Flow stress uses the *actual* (sampled) strengths:
    B31G original 1.1·σy, modified σy + 68.95 MPa, both capped at σu;
    DNV-RP-F101 uses σu.
    """
    D, t, d, L, sy, su = (np.asarray(a, dtype=float) for a in (D, t, d, L, sy, su))
    d = np.clip(d, 0.0, 0.999 * t)
    dt = d / t
    z = L * L / (D * t)
    if method == "B31G original":
        sflow = np.minimum(1.1 * sy, su)
        M = np.sqrt(1.0 + 0.8 * z)
        short = sflow * (1 - 2.0 / 3.0 * dt) / (1 - 2.0 / 3.0 * dt / M)
        long_ = sflow * (1 - dt)
        sf = np.where(z <= 20.0, short, long_)
        return 2.0 * sf * t / D
    if method == "B31G modified":
        sflow = np.minimum(sy + 68.95, su)
        M = np.where(z <= 50.0, np.sqrt(np.maximum(1.0 + 0.6275 * z - 0.003375 * z * z, 1.0)),
                     0.032 * z + 3.3)
        sf = sflow * (1 - 0.85 * dt) / (1 - 0.85 * dt / M)
        return 2.0 * sf * t / D
    if method == "DNV-RP-F101":
        Q = np.sqrt(1 + 0.31 * (L / np.sqrt(D * t)) ** 2)
        return 2 * t * su / (D - t) * (1 - dt) / (1 - dt / Q)
    raise ValueError(f"unknown method {method!r}")


# ---------------------------------------------------------------------------
# Inputs
# ---------------------------------------------------------------------------
def sd_from_tolerance(tolerance: float, confidence: float = 0.80) -> float:
    """Standard deviation of a normal error from a ±tolerance at a two-sided
    confidence level (ILI tool specs are quoted this way, e.g. ±10 %t at 80 %)."""
    if not 0 < confidence < 1:
        raise ValueError("confidence must be between 0 and 1")
    if tolerance < 0:
        raise ValueError("tolerance must be non-negative")
    return tolerance / _ND.inv_cdf(0.5 + confidence / 2)


@dataclass
class MCInputs:
    method: str = "B31G modified"
    D: float = 508.0                 # mm (deterministic)
    t: float = 9.5                   # mm, nominal
    t_cov: float = 0.01
    d0: float = 3.0                  # mm, ILI-reported depth
    d0_sd: float = 0.74              # mm (±10 %t at 80 % for t = 9.5)
    L0: float = 150.0                # mm, ILI-reported length
    L0_sd: float = 15.6              # mm (±20 mm at 80 %)
    smys: float = 360.0
    smts: float = 460.0
    sy_bias: float = 1.10            # mean actual / specified
    sy_cov: float = 0.035
    su_bias: float = 1.09
    su_cov: float = 0.03
    rate_mean: float = 0.20          # mm/y
    rate_cov: float = 0.50
    length_rate: float = 0.0         # mm/y (deterministic)
    p_mean: float = 7.0              # MPa operating pressure
    p_cov: float = 0.03
    model_mean: float = 1.0
    model_cov: float = 0.0
    leak_depth_ratio: float = 0.8
    horizon_y: float = 50.0
    n: int = 20000
    seed: int | None = 12345

    def validate(self) -> None:
        if self.method not in METHODS:
            raise ValueError(f"unknown method {self.method!r}")
        for name in ("D", "t", "L0", "smys", "smts", "p_mean", "horizon_y", "model_mean"):
            v = getattr(self, name)
            if not (math.isfinite(v) and v > 0):
                raise ValueError(f"{name} must be positive")
        for name in ("t_cov", "d0_sd", "L0_sd", "sy_cov", "su_cov", "rate_cov", "p_cov",
                     "model_cov", "rate_mean", "length_rate", "d0"):
            v = getattr(self, name)
            if not (math.isfinite(v) and v >= 0):
                raise ValueError(f"{name} must be non-negative")
        if self.d0 >= self.t:
            raise ValueError("reported depth must be less than the wall thickness")
        if self.t >= self.D / 2:
            raise ValueError("wall thickness must be less than D/2")
        if not 0 < self.leak_depth_ratio <= 1:
            raise ValueError("leak depth ratio must be in (0, 1]")
        if self.n < 100:
            raise ValueError("use at least 100 samples")

    def as_dict(self) -> dict:
        return asdict(self)


def _lognormal(rng, mean, cov, n):
    if mean <= 0:
        return np.zeros(n)
    if cov <= 0:
        return np.full(n, mean)
    s2 = math.log(1 + cov * cov)
    return rng.lognormal(math.log(mean) - s2 / 2, math.sqrt(s2), n)


def sample_inputs(inp: MCInputs) -> pd.DataFrame:
    """Draw the random variables.  Physical bounds are enforced by clipping."""
    inp.validate()
    rng = np.random.default_rng(inp.seed)
    n = inp.n
    t = rng.normal(inp.t, inp.t * inp.t_cov, n).clip(0.5 * inp.t, None)
    d0 = rng.normal(inp.d0, inp.d0_sd, n).clip(0.0, None)
    d0 = np.minimum(d0, 0.999 * t)
    L0 = rng.normal(inp.L0, inp.L0_sd, n).clip(1.0, None)
    sy = rng.normal(inp.sy_bias * inp.smys, inp.sy_bias * inp.smys * inp.sy_cov, n).clip(1.0, None)
    su = rng.normal(inp.su_bias * inp.smts, inp.su_bias * inp.smts * inp.su_cov, n)
    su = np.maximum(su, sy)
    rate = _lognormal(rng, inp.rate_mean, inp.rate_cov, n)
    p = rng.normal(inp.p_mean, inp.p_mean * inp.p_cov, n).clip(0.0, None)
    xm = rng.normal(inp.model_mean, inp.model_mean * inp.model_cov, n).clip(0.05, None)
    return pd.DataFrame({"t": t, "d0": d0, "L0": L0, "sy": sy, "su": su,
                         "rate": rate, "p": p, "xm": xm})


# ---------------------------------------------------------------------------
# Simulation
# ---------------------------------------------------------------------------
@dataclass
class MCResult:
    inputs: MCInputs
    years: np.ndarray
    pof_burst: np.ndarray
    pof_leak: np.ndarray
    pof_total: np.ndarray
    t_burst: np.ndarray            # per-sample failure times (inf = survives horizon)
    t_leak: np.ndarray
    sensitivity: pd.Series         # Spearman ρ(input, failure time)
    pof_now: float
    notes: list[str] = field(default_factory=list)

    def time_to_target(self, target: float, which: str = "total") -> float:
        """First year at which PoF reaches ``target`` (inf if not within horizon)."""
        curve = {"total": self.pof_total, "burst": self.pof_burst, "leak": self.pof_leak}[which]
        idx = np.flatnonzero(curve >= target)
        if idx.size == 0:
            return math.inf
        i = idx[0]
        if i == 0:
            return 0.0
        # linear interpolation between grid points
        y0, y1 = curve[i - 1], curve[i]
        x0, x1 = self.years[i - 1], self.years[i]
        return float(x0 + (target - y0) * (x1 - x0) / (y1 - y0)) if y1 > y0 else float(x1)

    def beta(self, which: str = "total") -> np.ndarray:
        """Reliability index β = −Φ⁻¹(PoF); PoF = 0 maps to +inf."""
        curve = {"total": self.pof_total, "burst": self.pof_burst, "leak": self.pof_leak}[which]
        out = np.full(curve.shape, np.inf)
        m = (curve > 0) & (curve < 1)
        out[m] = [-_ND.inv_cdf(p) for p in curve[m]]
        out[curve >= 1] = -np.inf
        return out

    def std_error(self, which: str = "total") -> np.ndarray:
        """Binomial standard error of the PoF estimate."""
        curve = {"total": self.pof_total, "burst": self.pof_burst, "leak": self.pof_leak}[which]
        return np.sqrt(curve * (1 - curve) / self.inputs.n)

    def burst_share(self) -> float:
        """Fraction of failures (within the horizon) that are bursts rather than leaks."""
        tf = np.minimum(self.t_burst, self.t_leak)
        failed = np.isfinite(tf)
        if not failed.any():
            return float("nan")
        return float(np.mean(self.t_burst[failed] <= self.t_leak[failed]))

    def summary(self, target: float = 1e-3) -> dict:
        return {
            "method": self.inputs.method,
            "samples": self.inputs.n,
            "pof_now": self.pof_now,
            "pof_at_horizon": float(self.pof_total[-1]),
            "target_pof": target,
            "years_to_target": self.time_to_target(target),
            "median_failure_year": float(np.median(np.minimum(self.t_burst, self.t_leak))),
            "burst_share_of_failures": self.burst_share(),
            "sensitivity": self.sensitivity.round(3).to_dict(),
        }


def _burst_time(inp: MCInputs, s: pd.DataFrame, iters: int = 60) -> np.ndarray:
    """Exact per-sample burst time by vectorised bisection on [0, horizon]."""
    D, H = inp.D, inp.horizon_y
    t, d0, L0, sy, su, r, p, xm = (s[c].to_numpy() for c in ("t", "d0", "L0", "sy", "su", "rate", "p", "xm"))

    def g(T):
        d = d0 + r * T
        L = L0 + inp.length_rate * T
        return xm * pf_vectorised(inp.method, D, t, d, L, sy, su) - p

    g0, gH = g(np.zeros_like(t)), g(np.full_like(t, H))
    out = np.full(t.shape, np.inf)
    out[g0 <= 0] = 0.0
    mid_mask = (g0 > 0) & (gH <= 0)
    if mid_mask.any():
        lo = np.zeros(mid_mask.sum())
        hi = np.full(mid_mask.sum(), H)
        sub = s[mid_mask]
        tt, dd, LL, yy, uu, rr, pp, xx = (sub[c].to_numpy() for c in ("t", "d0", "L0", "sy", "su", "rate", "p", "xm"))
        for _ in range(iters):
            m = 0.5 * (lo + hi)
            gm = xx * pf_vectorised(inp.method, D, tt, dd + rr * m, LL + inp.length_rate * m, yy, uu) - pp
            ok = gm > 0
            lo = np.where(ok, m, lo)
            hi = np.where(ok, hi, m)
        out[mid_mask] = 0.5 * (lo + hi)
    return out


def _leak_time(inp: MCInputs, s: pd.DataFrame) -> np.ndarray:
    t, d0, r = s["t"].to_numpy(), s["d0"].to_numpy(), s["rate"].to_numpy()
    lim = inp.leak_depth_ratio * t
    with np.errstate(divide="ignore", invalid="ignore"):
        tl = np.where(r > 0, (lim - d0) / r, np.inf)
    tl = np.where(d0 >= lim, 0.0, tl)
    return np.where(tl > inp.horizon_y, np.inf, tl)


def run_monte_carlo(inp: MCInputs, n_years: int = 201) -> MCResult:
    """Run the simulation and build PoF-vs-time curves."""
    s = sample_inputs(inp)
    tb = _burst_time(inp, s)
    tl = _leak_time(inp, s)
    tf = np.minimum(tb, tl)
    years = np.linspace(0.0, inp.horizon_y, n_years)
    sb, sl, sf = np.sort(tb), np.sort(tl), np.sort(tf)
    n = inp.n
    pof_b = np.searchsorted(sb, years, side="right") / n
    pof_l = np.searchsorted(sl, years, side="right") / n
    pof_t = np.searchsorted(sf, years, side="right") / n

    # Sensitivity: Spearman rank correlation of each input with failure time
    # (survivors set to horizon). Negative ρ = larger value → earlier failure.
    capped = np.where(np.isfinite(tf), tf, inp.horizon_y)
    sens = {}
    labels = {"d0": "Initial depth d0", "rate": "Growth rate", "p": "Operating pressure",
              "sy": "Yield strength", "su": "Tensile strength", "L0": "Defect length L0",
              "t": "Wall thickness", "xm": "Model error"}
    rank_t = pd.Series(capped).rank().to_numpy()
    for col, lab in labels.items():
        x = s[col].to_numpy()
        if np.ptp(x) == 0 or np.ptp(rank_t) == 0:
            continue
        rx = pd.Series(x).rank().to_numpy()
        sens[lab] = float(np.corrcoef(rx, rank_t)[0, 1])
    sens = pd.Series(sens, dtype=float).sort_values(key=lambda v: -v.abs())

    notes = []
    resolution = 1.0 / n
    notes.append(f"Smallest resolvable PoF ≈ {resolution:.1e} (1/N). Targets below ~10/N = {10 * resolution:.1e} "
                 "are statistically unreliable; increase N.")
    if inp.model_cov == 0:
        notes.append("Model-error factor is deterministic (COV = 0); burst-model uncertainty is not included.")
    notes.append("Operating pressure is sampled once per realisation (time-independent).")
    return MCResult(inputs=inp, years=years, pof_burst=pof_b, pof_leak=pof_l, pof_total=pof_t,
                    t_burst=tb, t_leak=tl, sensitivity=sens, pof_now=float(np.mean(tf <= 0.0)),
                    notes=notes)
