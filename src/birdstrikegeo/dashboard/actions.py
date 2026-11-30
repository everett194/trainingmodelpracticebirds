"""
birdstrikegeo.dashboard.actions
-------------------------------------
Rule-based action panel: every item is generated from a check against
the actual filtered data (never boilerplate), names the finding that
triggered it, and - where the project brief asked for one - cites a
live-verified source from birdstrikegeo.dashboard.citations. An item
whose rule doesn't fire is simply absent, not shown empty.

Most Eastern Shore MD GA airports are not Part 139-certificated, so
every recommendation is voluntary best practice framing, never a
compliance requirement - see citations.py's module docstring.
"""

from __future__ import annotations

from collections import Counter

from birdstrikegeo.dashboard.citations import CATEGORY_ASSESSMENT, CATEGORY_MONITORING, CITATIONS
from birdstrikegeo.dashboard.shrinkage import best_two_month_window, seasonal_cluster_monte_carlo_p

UNKNOWN_SPECIES_SHARE_THRESHOLD = 0.25
SEASONAL_CLUSTER_ALPHA = 0.10
FLOCKING_BIRD_GROUPS = {"waterfowl", "vultures"}

_MONTH_NAMES = {
    1: "Jan", 2: "Feb", 3: "Mar", 4: "Apr", 5: "May", 6: "Jun",
    7: "Jul", 8: "Aug", 9: "Sep", 10: "Oct", 11: "Nov", 12: "Dec",
}


def _cite(*keys: str) -> list[dict]:
    return [CITATIONS[k] for k in keys]


def _seasonal_cluster_action(scoped_rows: list[dict]) -> dict | None:
    """
    Flags the single heaviest non-wrapping 2-consecutive-month window
    only if it's BOTH above the uniform-month expectation AND passes a
    Monte Carlo test (p < SEASONAL_CLUSTER_ALPHA) against a null that
    allocates the same total report count uniformly at random across
    12 months and takes the best of all 11 such windows each time -
    so a window isn't flagged just because it was the best of several
    chances to look clustered by pure chance. A flat raw-count rule
    (e.g. "any window with >= 3 reports") fires even when 3 reports are
    BELOW what 12-way uniform chance alone would already predict once
    the total report count is large (3 of 45 reports in a 2-month
    window is under the uniform expectation of 7.5, for example).
    """
    months_present = [r["incident_month"] for r in scoped_rows if r.get("incident_month")]
    if len(months_present) < 2:
        return None
    counts = Counter(months_present)
    total_n = len(months_present)

    window = best_two_month_window(counts, total_n)
    if window is None:
        return None
    month, window_n, expected_n = window
    if window_n <= expected_n:
        return None

    p_value = seasonal_cluster_monte_carlo_p(total_n, window_n)
    if p_value >= SEASONAL_CLUSTER_ALPHA:
        return None

    label = f"{_MONTH_NAMES[month]}-{_MONTH_NAMES[month + 1]}"
    return {
        "category": CATEGORY_MONITORING,
        "finding": f"{window_n} of {total_n} reports with a known month fall in the {label} window "
                   f"(vs. {expected_n:.1f} expected under a uniform month distribution; "
                   f"Monte Carlo p={p_value:.3f}).",
        "recommendation": f"Prioritize wildlife observations and runway/approach checks during {label}.",
        "citations": _cite("ac_150_5200_33c"),
    }


def _unknown_species_action(taxon_rows: list[dict]) -> dict | None:
    total = sum(r["n_reports"] for r in taxon_rows)
    if total == 0:
        return None
    n_unknown = sum(r["n_reports"] for r in taxon_rows if r["is_unknown"])
    share = n_unknown / total
    if share >= UNKNOWN_SPECIES_SHARE_THRESHOLD:
        return {
            "category": CATEGORY_MONITORING,
            "finding": f"{n_unknown} of {total} reports in scope ({share:.0%}) have no species identification.",
            "recommendation": "Improve strike-reporting detail at the time of the report, and send any "
                               "recovered remains to the Smithsonian Feather Identification Lab.",
            "citations": _cite("ac_150_5200_32c", "smithsonian_feather_lab"),
        }
    return None


def _flocking_bird_damage_action(taxon_rows: list[dict]) -> dict | None:
    flocking = [r for r in taxon_rows if r["group"] in FLOCKING_BIRD_GROUPS and r["n_damaging"] > 0]
    if not flocking:
        return None
    names = ", ".join(sorted({r["taxon"] for r in flocking}))
    total_damaging = sum(r["n_damaging"] for r in flocking)
    return {
        "category": CATEGORY_MONITORING,
        "finding": f"{total_damaging} damaging report(s) involve large flocking birds in scope: {names}.",
        "recommendation": "Review on- and near-field habitat attractants (standing water, mowing height, "
                           "food sources) that draw waterfowl or vultures.",
        "citations": _cite("ac_150_5200_33c"),
    }


def _assessment_action(taxon_rows: list[dict], scoped_rows: list[dict]) -> dict | None:
    total_damaging = sum(r["n_damaging"] for r in taxon_rows)
    years_with_reports = {r["incident_year"] for r in scoped_rows if r.get("incident_year") is not None}
    recurring = len(years_with_reports) >= 2 and len(scoped_rows) >= 2

    if total_damaging == 0 and not recurring:
        return None

    if total_damaging > 0:
        finding = f"{total_damaging} damaging report(s) in the current filter."
    else:
        finding = f"Reports recur across {len(years_with_reports)} different years in the current filter."

    return {
        "category": CATEGORY_ASSESSMENT,
        "finding": finding,
        "recommendation": "Consider requesting a USDA Wildlife Services site visit, or a formal Wildlife "
                           "Hazard Assessment, to evaluate on-field risk.",
        "citations": _cite("usda_aphis_wildlife_services", "ac_150_5200_38"),
    }


def _fbbo_only_action(fbbo_signals: list[dict] | None) -> dict | None:
    """
    fbbo_signals: optional pre-computed list of {"taxon": str, "month": str,
    "ratio": float} entries describing a Trektellen monthly peak (>= 2x
    that taxon's own monthly mean) for a taxon with few or no matching
    LOCAL strike reports in scope. Phrased as a monitoring observation
    about the station, never as an airport hazard finding - FBBO's
    counts describe bird activity at the banding station, not strikes
    or risk at any airport.
    """
    if not fbbo_signals:
        return None
    signal = fbbo_signals[0]
    return {
        "category": CATEGORY_MONITORING,
        "finding": f"FBBO monitoring shows a {signal['ratio']:.1f}x seasonal peak for {signal['taxon']} "
                   f"in {signal['month']}, with few matching local strike reports.",
        "recommendation": "Monitoring station shows a peak; check conditions at the airport during this window.",
        "citations": [],
    }


def generate_actions(
    taxon_rows: list[dict], scoped_rows: list[dict], fbbo_signals: list[dict] | None = None, max_items: int = 5,
) -> list[dict]:
    """
    taxon_rows: output of dashboard.query.query_taxon_rows for the
    current filter. scoped_rows: the raw rows underlying that same
    filter (for month/year-level checks the aggregated taxon_rows
    don't carry).
    """
    candidates = [
        _seasonal_cluster_action(scoped_rows),
        _unknown_species_action(taxon_rows),
        _flocking_bird_damage_action(taxon_rows),
        _assessment_action(taxon_rows, scoped_rows),
        _fbbo_only_action(fbbo_signals),
    ]
    return [a for a in candidates if a is not None][:max_items]
