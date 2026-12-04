# The 5 hardest questions, answered honestly

Prepared for the MD1 habitat-analysis demo. Each answer says what we
actually know, what we don't, and where to look it up yourself.

## 1. "How accurate is your model?"

**42.5% overall pixel agreement** between Method A (official 2013-2014
Chesapeake land-use classification) and Method B (our own model, run
on 2023 imagery) over the MD1 area — computed by
`src/habitat/compare.py`, shown live in the "Model accuracy vs
official" panel. Method B's *own* validation accuracy, on pixels from
its training area (8km away, never MD1 itself), was 69.1% — the drop
to 42.5% on genuinely unseen terrain is the real, honest number, not
the flattering one. We show both, and the page says outright that
"Method B diverges substantially from Method A on this held-out area —
treat Method B as exploratory, not authoritative."

Also worth saying unprompted: Method B is a **Random Forest**, not the
U-Net originally scoped — a deliberate call made early in a prior
session given everything else in scope that night, not a failed
training run. See `train_model.py`'s own module docstring.

## 2. "Why is your training data 10 years old?"

Because the only GA-usable official land-cover product at 1m
resolution for this area (Chesapeake Conservancy) was classified from
2013-2014 imagery — that's the best **official, authoritative**
label source that exists, and it's exactly what Method A uses "as
official" on purpose. Our own imagery (NAIP, 2023-07-11) is current;
the label *underneath* the official comparison is not. The UI says
this explicitly, in the accuracy panel, every time the page loads —
we didn't bury it in a footnote. Cropland/pasture boundaries are the
most likely place a decade makes a real difference; forest and water
are much more stable over that time span.

## 3. "Why does your map show so much wetland?"

Because MD1 genuinely sits in Chesapeake Bay tidal-marsh country, a
few miles from Millington Wildlife Management Area — this isn't a
modeling artifact. We cross-checked it against USFWS's own National
Wetlands Inventory (fetched live tonight, 489 polygons within the 5km
AOI after clipping) and MD iMAP's protected-lands layer, not just the
Chesapeake land-use product alone — two independent official sources
agree, not one potentially-noisy one.

## 4. "How fresh is this, really — can I trust 'live'?"

Nothing on this page is live-sensor data. It's a **historical,
precomputed analysis**: satellite imagery from a fixed date
(2023-07-11), official labels from 2013-2014, a model trained once
tonight, and a banding dataset (FBBO) covering 2017-2026 but only
during the months that station actually operates (March-May,
August-November — six months a year have **zero** FBBO data, not
zero birds). Every date is stated next to every number on the page,
specifically so "how fresh" has a real, checkable answer rather than
an implied "right now."

## 5. "Could this run live off your tower cameras?"

Not as built tonight — and we want to be direct about exactly why,
since this is the question your own product answers for a living.
Today's pipeline is a one-time satellite/aerial analysis (NAIP +
Chesapeake labels + a model trained once), refreshed on whatever
cadence new imagery becomes available (NAIP cycles roughly every 2-3
years per state). It predicts *where* habitat concentrates, not what a
camera sees in the next five minutes. The honest connection to your
product is the one in `docs/ONE_PAGER.md`'s "next step": this
analysis tells you *where* to point sensors and *when* to expect
activity; your cameras and radio transcription would be the first real
ground-truth feed this project has ever had to check those predictions
against. That's a real integration, not a feature we're claiming to
already have.
