import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from birdstrikegeo.dashboard.shrinkage import (  # noqa: E402
    EVIDENCE_STATE_NATIONAL_ONLY,
    EVIDENCE_STATE_SUFFICIENT,
    EVIDENCE_STATE_WIDE,
    best_two_month_window,
    build_shrinkage_rows,
    evidence_state,
    fit_prior_strength,
    fit_regional_adjustment,
    posterior_estimate,
    regional_vs_national_test,
    seasonal_cluster_monte_carlo_p,
)


def _taxon_row(key, n_known, n_damaging, n_reports=None):
    return {
        "taxon": key, "taxon_key": key, "group": "waterfowl", "group_label": "Geese, ducks & swans",
        "is_mammal": False, "is_unknown": False, "banding_detectable": False,
        "n_reports": n_reports if n_reports is not None else n_known,
        "n_known_outcome": n_known, "n_damaging": n_damaging,
        "n_unknown_outcome": 0, "damage_share": (n_damaging / n_known) if n_known else None,
        "damage_ci_low": None, "damage_ci_high": None, "small_sample": n_known < 20,
        "insufficient_evidence": n_known < 10,
    }


# ---------------------------------------------------------------------------
# fit_regional_adjustment
# ---------------------------------------------------------------------------
def test_regional_adjustment_is_near_zero_when_regional_matches_national():
    # Regional counts generated at exactly each species' national rate -
    # the fitted shift should land very close to 0.
    regional_counts = {"Canada goose": (200, 60), "Turkey vulture": (200, 40)}
    national_rates = {"Canada goose": 0.30, "Turkey vulture": 0.20}
    result = fit_regional_adjustment(regional_counts, national_rates)
    assert abs(result["delta"]) < 0.05
    assert result["ci_low"] <= result["delta"] <= result["ci_high"]


def test_regional_adjustment_ci_has_positive_width_with_real_data():
    regional_counts = {"Canada goose": (45, 21), "Turkey vulture": (30, 5)}
    national_rates = {"Canada goose": 0.233, "Turkey vulture": 0.233}
    result = fit_regional_adjustment(regional_counts, national_rates)
    assert result["ci_high"] > result["ci_low"]
    assert result["ci_low"] <= result["delta"] <= result["ci_high"]


def test_regional_adjustment_defaults_to_zero_with_no_usable_species():
    result = fit_regional_adjustment({"Mystery bird": (5, 1)}, {"Canada goose": 0.3})
    assert result == {"delta": 0.0, "ci_low": 0.0, "ci_high": 0.0}


# ---------------------------------------------------------------------------
# posterior_estimate: the required shrinkage invariants
# ---------------------------------------------------------------------------
def test_posterior_reproduces_national_rate_when_local_n_is_zero():
    # delta=0 (regional == national by construction elsewhere), so the
    # adjusted rate IS the raw national rate: at local n=0 the posterior
    # mean must equal it exactly, regardless of prior strength.
    p_adj = 0.233
    for m in (5.0, 50.0, 500.0):
        post = posterior_estimate(n_local=0, d_local=0, p_adj=p_adj, m=m)
        assert abs(post["posterior_mean"] - p_adj) < 1e-9
        assert post["effective_n"] == m


def test_posterior_moves_toward_local_rate_as_local_n_grows():
    p_adj = 0.233
    p_local_true = 0.80
    m = 20.0
    means = []
    for n_local in (0, 5, 50, 500, 5000):
        d_local = round(n_local * p_local_true)
        post = posterior_estimate(n_local, d_local, p_adj, m)
        means.append(post["posterior_mean"])

    # Monotonically approaching the true local rate, and ending up close to it.
    for earlier, later in zip(means, means[1:]):
        assert later >= earlier - 1e-9
    assert abs(means[-1] - p_local_true) < 0.02
    assert abs(means[0] - p_adj) < 1e-9


def test_posterior_credible_interval_is_ordered_and_contains_mean():
    post = posterior_estimate(n_local=8, d_local=3, p_adj=0.233, m=15.0)
    assert post["posterior_ci_low"] <= post["posterior_mean"] <= post["posterior_ci_high"]


# ---------------------------------------------------------------------------
# fit_prior_strength
# ---------------------------------------------------------------------------
def test_prior_strength_is_positive_and_falls_back_when_nothing_usable():
    m = fit_prior_strength({"Canada goose": (45, 21)}, {"Canada goose": 0.233})
    assert m > 0
    fallback_m = fit_prior_strength({}, {})
    assert fallback_m > 0


# ---------------------------------------------------------------------------
# evidence_state
# ---------------------------------------------------------------------------
def test_evidence_state_national_only_when_local_n_is_zero():
    assert evidence_state(0, 0.1, 0.4) == EVIDENCE_STATE_NATIONAL_ONLY


def test_evidence_state_sufficient_when_interval_is_narrow():
    assert evidence_state(100, 0.20, 0.40) == EVIDENCE_STATE_SUFFICIENT


def test_evidence_state_wide_when_interval_exceeds_threshold():
    assert evidence_state(3, 0.05, 0.60) == EVIDENCE_STATE_WIDE


# ---------------------------------------------------------------------------
# build_shrinkage_rows (end to end over taxon_rows-shaped input)
# ---------------------------------------------------------------------------
def test_build_shrinkage_rows_enriches_every_local_row():
    local = [_taxon_row("Canada goose", 3, 1), _taxon_row("Turkey vulture", 2, 0)]
    regional = [_taxon_row("Canada goose", 45, 21), _taxon_row("Turkey vulture", 30, 5)]
    national = [_taxon_row("Canada goose", 784, 183), _taxon_row("Turkey vulture", 469, 109)]

    rows = build_shrinkage_rows(local, regional, national)
    assert len(rows) == 2
    for row in rows:
        assert row["posterior_mean"] is not None
        assert 0.0 <= row["posterior_mean"] <= 1.0
        assert row["evidence_state"] in (EVIDENCE_STATE_SUFFICIENT, EVIDENCE_STATE_WIDE, EVIDENCE_STATE_NATIONAL_ONLY)
        # Original raw fields are preserved, not overwritten.
        assert "n_known_outcome" in row and "n_damaging" in row


def test_build_shrinkage_rows_leaves_model_fields_none_for_species_absent_nationally():
    local = [_taxon_row("Totally unseen species", 2, 1)]
    regional = [_taxon_row("Totally unseen species", 2, 1)]
    national = [_taxon_row("Canada goose", 784, 183)]

    rows = build_shrinkage_rows(local, regional, national)
    assert rows[0]["posterior_mean"] is None
    assert rows[0]["evidence_state"] is None
    # Raw fields are still there for the template to fall back to.
    assert rows[0]["n_known_outcome"] == 2


# ---------------------------------------------------------------------------
# regional_vs_national_test
# ---------------------------------------------------------------------------
def test_regional_vs_national_test_matches_known_example():
    result = regional_vs_national_test(n_regional=45, d_regional=21, n_national=29522, d_national=6883)
    assert result is not None
    assert abs(result["regional_rate"] - 21 / 45) < 1e-9
    assert abs(result["national_rate"] - 6883 / 29522) < 1e-6
    assert result["p_value"] < 0.01  # the spec's own figure: p ~= 0.0006


def test_regional_vs_national_test_returns_none_with_no_known_outcomes():
    assert regional_vs_national_test(0, 0, 29522, 6883) is None
    assert regional_vs_national_test(45, 21, 0, 0) is None


# ---------------------------------------------------------------------------
# Seasonal-cluster Monte Carlo helpers
# ---------------------------------------------------------------------------
def test_best_two_month_window_finds_the_heaviest_window():
    counts = {9: 2, 10: 1, 1: 1}
    month, window_n, expected_n = best_two_month_window(counts, total_n=4)
    assert (month, window_n) == (9, 3)
    assert abs(expected_n - 4 * 2 / 12) < 1e-9


def test_all_reports_in_one_window_is_significant():
    # Every report (not just most) falling in the best of 11 possible
    # 2-month windows is a real cluster, even at thin n.
    p = seasonal_cluster_monte_carlo_p(total_n=4, observed_window_n=4)
    assert p < 0.10


def test_bare_majority_in_the_best_of_eleven_windows_is_not_significant():
    # 3 of 4 reports landing in whichever window happens to be best, out
    # of 11 overlapping windows, is not actually surprising by chance -
    # the old flat ">= 3 reports" rule treated this as a finding; the
    # Monte Carlo test correctly does not.
    p = seasonal_cluster_monte_carlo_p(total_n=4, observed_window_n=3)
    assert p >= 0.10


def test_three_of_forty_five_reports_in_a_window_is_not_significant():
    # The spec's own counter-example: 3 reports out of 45 in a 2-month
    # window is BELOW the uniform expectation (45 * 2/12 = 7.5), so it
    # must never even reach the Monte Carlo test, let alone pass it.
    month, window_n, expected_n = best_two_month_window({1: 2, 2: 1}, total_n=45)
    assert window_n < expected_n
