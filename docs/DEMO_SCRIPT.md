# 3-minute click-through: `/habitat?airport=MD1`

Written for tonight's page exactly as it looks — don't restyle or
reflow anything before using this.

## 0:00 – Load & scan (10s)

Open `/habitat?airport=MD1`. Let the scan-reveal animation play once
(or click Skip if time is tight) — it's a deliberate reveal of Method
B's classification sweeping across the AOI, not a loading spinner.

**Say:** "This is Massey Aerodrome — MD1 — a non-towered GA field in
Kent County, Maryland. Everything on this page is a real, dated,
cited data source — nothing here is a mockup."

## 0:10 – Orient on the map (20s)

Point out the runway (02/20), the 1/3/5km rings, and the two habitat
layers already on by default — Method A (official) and Method B
(model), both dissolved/colored by the legend on the right.

**Say:** "Two independent methods, same area: official classified
land-cover data, and our own model trained on raw satellite imagery."

## 0:30 – Model accuracy (30s)

Scroll to "Model accuracy vs official" in the right panel.

**Say:** "42.5% agreement on the airport's own area — and we show that
number, not a flattering one from somewhere else. Our model's
validation accuracy on its *own* training data, 8km away, was 69%. The
drop is real and we're not hiding it. Below that: our labels are from
2013-2014, our imagery is from 2023 — a 10-year gap, stated right on
the page every time it loads."

## 1:00 – Swipe compare (20s)

Check "Swipe: A (left) vs B (right)" and drag the divider across the
AOI once.

**Say:** "You can drag this yourself — see exactly where the two
methods agree and where they don't, pixel for pixel."

## 1:20 – Top-10 ranked zones (20s)

Scroll to "Top 10 ranked zones," click #1.

**Say:** "Zones are ranked by a transparent rule — distance to the
runway and whether they sit in an approach corridor — never a hidden
score. Click any zone and the map flies to it."

## 1:40 – Likely birds (40s) — the centerpiece for tonight

With zone #1 still selected, open the month selector, step through a
couple of months.

**Say:** "For the selected zone and month, here's which species from
our cited species table are both habitat-matched and plausibly
present, each with a hazard bar." Scroll to "Top hazards at MD1."
**Say:** "Across the whole airport, our single highest-ranked hazard
is Canada goose, in this same cropland zone — driven almost entirely
by body mass, per the FAA's own published relationship. And here's the
catch we want you to hear from us first: that top-ranked species also
has the *weakest* evidence behind it — our banding station physically
cannot catch a goose in a mist net, in any month. The model is honest
about not knowing what it doesn't know."

## 2:20 – Data sources panel (15s)

**Say:** "Every layer on this page traces back to a real, dated,
linked source — USFWS wetlands, MD iMAP protected lands, Microsoft's
Planetary Computer for the imagery itself."

## 2:35 – The ask (25s)

**Say:** "What this page can't do yet is tell you if any of this
matches what actually happens at MD1 day to day — there's no
ground-truth feed behind it. That's exactly the gap your digital-tower
sensors are positioned to close. One season of camera and radio data
at a field like this, checked against these predictions, and we'd know
for the first time whether this approach actually works — not just
whether it's internally consistent."

## If asked "what's NOT on this page tonight"

Be ready to say, plainly: the species-ecology and monthly-presence
data don't yet include eBird (no API key this session — FBBO banding
data only); the "Invisible Strikes" GA-vs-towered reporting-gap
analysis exists only as a cited hypothesis + method tonight, not a
computed number, because the FAA's live strike database was down when
we checked (`docs/INVISIBLE_STRIKES.md`); and the hazard scores are a
transparent ranking convention for this demo, not this project's own
Bayesian strike model (which needs a local database that wasn't
reachable this session).
