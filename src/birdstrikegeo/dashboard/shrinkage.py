"""
birdstrikegeo.dashboard.shrinkage
----------------------------------
Empirical-Bayes beta-binomial shrinkage for per-species damage rates -
replaces the flat "insufficient evidence" cutoff (query.INSUFFICIENT_
EVIDENCE_THRESHOLD) with a model that borrows strength from the
national per-species damage rate and a single shared regional
adjustment, without ever inventing a count: every input is a real
(n_known_outcome, n_damaging) pair pulled from the same scoped rows
the rest of the dashboard already renders.

Model
-----
For species s, national (cohort-scoped, nationwide) counts give
    p_nat_s = d_nat_s / n_nat_s.

A single shared logit shift `delta` summarizes how the region's
damage rate differs from the national per-species rate. It is fit
ONCE from ALL in-scope regional reports pooled across species (never
per-species - there is rarely enough regional data for one species
alone to fit its own shift), by maximizing the log-likelihood of each
species' regional (n, d) count under
    logit(p_s) = logit(p_nat_s) + delta
i.e. a one-parameter logistic regression with a fixed per-species
offset. This is `fit_regional_adjustment`.

The adjusted national rate for species s,
    p_adj_s = sigmoid(logit(p_nat_s) + delta),
becomes the MEAN of a Beta(alpha_s, beta_s) prior with a shared
effective sample size `m` (the prior's total pseudo-count), i.e.
    alpha_s = p_adj_s * m,  beta_s = (1 - p_adj_s) * m.
`m` is a single value shared across every species, chosen once by
maximizing the beta-binomial marginal likelihood of the SAME regional
per-species counts (empirical Bayes on the prior's strength, not on
its mean - the mean is already pinned to the adjusted national rate).
This is `fit_prior_strength`.

The posterior for species s then folds in that species' own LOCAL
counts (n_local_s, d_local_s - whatever scope is actually being
displayed, an airport or a region):
    alpha_post_s = alpha_s + d_local_s
    beta_post_s  = beta_s + (n_local_s - d_local_s)
posterior mean, 95% equal-tailed credible interval, and
effective_n = m + n_local_s are all returned by `posterior_estimate`.

Known simplification: when the scope being displayed IS the same
region used to fit `delta`/`m` (the dashboard's default "Region"
selection), the regional counts that calibrate the prior's strength
are the same counts the posterior then updates from. This is a
standard empirical-Bayes shortcut, not a fully hierarchical/leave-
one-out fit - acceptable for a transparent, explainable dashboard
statistic, but worth naming here rather than passing off as exact.
"""

from __future__ import annotations

import math
import random
from collections import Counter

from scipy import optimize, stats

EPS = 1e-3  # looser than float precision would allow - scipy.stats.beta.ppf
# degenerates (returns the same underflowed value for both tails) at shape
# parameters much smaller than this, which would otherwise show up as a
# credible interval that doesn't even contain its own mean.
_Z_95 = 1.959963984540054  # two-sided 95% normal quantile

SUFFICIENT_CI_WIDTH_THRESHOLD = 0.30

EVIDENCE_STATE_SUFFICIENT = "sufficient"
EVIDENCE_STATE_WIDE = "wide"
EVIDENCE_STATE_NATIONAL_ONLY = "national_only"

EVIDENCE_STATE_LABELS = {
    EVIDENCE_STATE_SUFFICIENT: "SUFFICIENT",
    EVIDENCE_STATE_WIDE: "WIDE",
    EVIDENCE_STATE_NATIONAL_ONLY: "NATIONAL-ONLY",
}

MODEL_OUTPUT_TIER = "MODEL OUTPUT"

DEFAULT_PRIOR_STRENGTH_BOUNDS = (1.0, 5000.0)
DEFAULT_PRIOR_STRENGTH_FALLBACK = 10.0


def _clip_rate(p: float) -> float:
    return min(max(p, EPS), 1 - EPS)


def _logit(p: float) -> float:
    p = _clip_rate(p)
    return math.log(p / (1 - p))


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


def fit_regional_adjustment(
    regional_counts: dict[str, tuple[int, int]], national_rates: dict[str, float | None],
) -> dict:
    """
    regional_counts: taxon_key -> (n_known_outcome, n_damaging), pooled
    across every species in the regional scope. national_rates: taxon_key
    -> national damage rate in [0, 1] (or None if undefined nationally).

    Returns {"delta": float, "ci_low": float, "ci_high": float} - the
    single shared logit-shift MLE and its 95% Wald interval, computed
    from the analytic Fisher information of the pooled binomial
    log-likelihood. delta=0.0 with a zero-width interval if no species
    has both regional data and a defined national rate.
    """
    usable = [
        (n, d, national_rates[key])
        for key, (n, d) in regional_counts.items()
        if n > 0 and national_rates.get(key) is not None
    ]
    if not usable:
        return {"delta": 0.0, "ci_low": 0.0, "ci_high": 0.0}

    offsets = [_logit(p_nat) for _, _, p_nat in usable]

    def neg_loglik(delta: float) -> float:
        total = 0.0
        for (n, d, _), offset in zip(usable, offsets):
            p = _clip_rate(_sigmoid(offset + delta))
            total -= d * math.log(p) + (n - d) * math.log(1 - p)
        return total

    result = optimize.minimize_scalar(neg_loglik, bounds=(-10.0, 10.0), method="bounded")
    delta_hat = float(result.x)

    fisher_info = sum(
        n * _clip_rate(_sigmoid(offset + delta_hat)) * (1 - _clip_rate(_sigmoid(offset + delta_hat)))
        for (n, _, _), offset in zip(usable, offsets)
    )
    se = math.sqrt(1.0 / fisher_info) if fisher_info > 0 else 0.0

    return {"delta": delta_hat, "ci_low": delta_hat - _Z_95 * se, "ci_high": delta_hat + _Z_95 * se}


def fit_prior_strength(
    regional_counts: dict[str, tuple[int, int]], adjusted_rates: dict[str, float],
    bounds: tuple[float, float] = DEFAULT_PRIOR_STRENGTH_BOUNDS,
) -> float:
    """
    The shared Beta-prior effective sample size `m`, chosen to maximize
    the beta-binomial marginal likelihood of the regional per-species
    counts given each species' prior mean `adjusted_rates[key]`. Falls
    back to DEFAULT_PRIOR_STRENGTH_FALLBACK if no species has both
    regional data and an adjusted rate to fit against.
    """
    usable = [
        (n, d, adjusted_rates[key])
        for key, (n, d) in regional_counts.items()
        if n > 0 and key in adjusted_rates
    ]
    if not usable:
        return DEFAULT_PRIOR_STRENGTH_FALLBACK

    def neg_log_marginal(m: float) -> float:
        total = 0.0
        for n, d, p in usable:
            p = _clip_rate(p)
            alpha, beta = p * m, (1 - p) * m
            total -= stats.betabinom.logpmf(d, n, alpha, beta)
        return total

    result = optimize.minimize_scalar(neg_log_marginal, bounds=bounds, method="bounded")
    return float(result.x)


def posterior_estimate(n_local: int, d_local: int, p_adj: float, m: float) -> dict:
    """
    The beta-binomial posterior for one species given its own local
    (n_local, d_local) count folded into a Beta(p_adj * m, (1 - p_adj) * m)
    prior. Returns posterior mean, 95% equal-tailed credible interval,
    and effective_n = m + n_local.
    """
    p_adj = _clip_rate(p_adj)
    alpha, beta = p_adj * m, (1 - p_adj) * m
    alpha_post, beta_post = alpha + d_local, beta + (n_local - d_local)

    mean = alpha_post / (alpha_post + beta_post)
    ci_low = float(stats.beta.ppf(0.025, alpha_post, beta_post))
    ci_high = float(stats.beta.ppf(0.975, alpha_post, beta_post))
    # Defensive clamp: at extreme shape parameters scipy's beta.ppf can
    # underflow both tails to the same degenerate value, which would
    # otherwise put the mean outside its own "credible interval."
    ci_low, ci_high = min(ci_low, mean), max(ci_high, mean)

    return {
        "posterior_mean": mean, "posterior_ci_low": ci_low, "posterior_ci_high": ci_high,
        "effective_n": m + n_local,
    }


def evidence_state(n_local: int, ci_low: float, ci_high: float) -> str:
    """
    NATIONAL-ONLY when there is zero local evidence at all (the
    posterior is pure extrapolation from the national-adjusted prior,
    however narrow its interval happens to be); otherwise SUFFICIENT
    when the 95% credible interval is at most SUFFICIENT_CI_WIDTH_
    THRESHOLD wide, else WIDE.
    """
    if n_local <= 0:
        return EVIDENCE_STATE_NATIONAL_ONLY
    return EVIDENCE_STATE_SUFFICIENT if (ci_high - ci_low) <= SUFFICIENT_CI_WIDTH_THRESHOLD else EVIDENCE_STATE_WIDE


def build_shrinkage_rows(
    local_taxon_rows: list[dict], regional_taxon_rows: list[dict], national_taxon_rows: list[dict],
) -> list[dict]:
    """
    local_taxon_rows: query.query_taxon_rows() output for the scope
    being displayed (an airport or a region). regional_taxon_rows: same
    shape, for the broader regional pool used to fit `delta` and `m`.
    national_taxon_rows: same shape, nationwide - the source of each
    species' prior rate.

    Returns local_taxon_rows with each row carrying the new fields
    below, alongside (never replacing) its original raw-Wilson fields.
    A species absent from the national rows, or with zero known-outcome
    national reports, gets model fields of None - never a fabricated
    estimate - and callers fall back to the row's own raw stats.
    """
    national_rates = {
        r["taxon_key"]: (r["n_damaging"] / r["n_known_outcome"]) if r["n_known_outcome"] > 0 else None
        for r in national_taxon_rows
    }
    regional_counts = {r["taxon_key"]: (r["n_known_outcome"], r["n_damaging"]) for r in regional_taxon_rows}

    adjustment = fit_regional_adjustment(regional_counts, national_rates)
    delta = adjustment["delta"]

    adjusted_rates = {
        key: _sigmoid(_logit(p_nat) + delta) for key, p_nat in national_rates.items() if p_nat is not None
    }
    m = fit_prior_strength(regional_counts, adjusted_rates)

    out = []
    for row in local_taxon_rows:
        enriched = dict(row)
        p_adj = adjusted_rates.get(row["taxon_key"])
        if p_adj is None:
            enriched.update({
                "posterior_mean": None, "posterior_ci_low": None, "posterior_ci_high": None,
                "effective_n": None, "evidence_state": None,
                "regional_adjustment": adjustment, "prior_strength": m,
            })
        else:
            post = posterior_estimate(row["n_known_outcome"], row["n_damaging"], p_adj, m)
            enriched.update(post)
            enriched["evidence_state"] = evidence_state(
                row["n_known_outcome"], post["posterior_ci_low"], post["posterior_ci_high"],
            )
            enriched["national_rate"] = national_rates.get(row["taxon_key"])
            enriched["adjusted_national_rate"] = p_adj
            enriched["regional_adjustment"] = adjustment
            enriched["prior_strength"] = m
        out.append(enriched)
    return out


def regional_vs_national_test(n_regional: int, d_regional: int, n_national: int, d_national: int) -> dict | None:
    """
    Exact two-sided binomial test of whether the regional damage share
    differs from the national rate for the same cohort, treating the
    national rate as the fixed null proportion. Returns None when
    either side has zero known-outcome reports (there is nothing to
    compare). `regional`/`national` labels are generic here - callers
    use this for any local-scope-vs-national comparison.
    """
    if n_regional <= 0 or n_national <= 0:
        return None
    national_rate = d_national / n_national
    result = stats.binomtest(d_regional, n_regional, national_rate, alternative="two-sided")
    return {
        "n_regional": n_regional, "d_regional": d_regional, "regional_rate": d_regional / n_regional,
        "n_national": n_national, "d_national": d_national, "national_rate": national_rate,
        "p_value": float(result.pvalue),
    }


# ---------------------------------------------------------------------------
# Seasonal-cluster Monte Carlo helpers (used by dashboard.actions)
# ---------------------------------------------------------------------------
def best_two_month_window(counts: dict[int, int], total_n: int) -> tuple[int, int, float] | None:
    """
    Returns (start_month, window_n, expected_n) for whichever
    non-wrapping 2-consecutive-calendar-month window (Jan-Feb .. Nov-Dec)
    has the largest report count, or None if total_n == 0. expected_n is
    what that window would hold under a uniform 1/12-per-month null.
    """
    if total_n == 0:
        return None
    expected_n = total_n * 2 / 12
    best_month, best_n = 1, -1
    for month in range(1, 12):
        window_n = counts.get(month, 0) + counts.get(month + 1, 0)
        if window_n > best_n:
            best_month, best_n = month, window_n
    return best_month, best_n, expected_n


def seasonal_cluster_monte_carlo_p(total_n: int, observed_window_n: int, trials: int = 4000, seed: int = 0) -> float:
    """
    P(max over all 11 non-wrapping 2-month windows of a uniform random
    allocation of total_n reports across 12 months >= observed_window_n).
    A max-over-windows null, not a single-window null, so a window
    that only looks clustered because it was the best of 11 chances
    isn't treated as significant.
    """
    if total_n == 0:
        return 1.0
    rng = random.Random(seed)
    months = list(range(1, 13))
    exceed = 0
    for _ in range(trials):
        draw = Counter(rng.choices(months, k=total_n))
        sim_best = max(draw.get(m, 0) + draw.get(m + 1, 0) for m in range(1, 12))
        if sim_best >= observed_window_n:
            exceed += 1
    return exceed / trials
