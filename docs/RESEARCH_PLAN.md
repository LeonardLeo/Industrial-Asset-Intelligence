# Research plan and acceptance

Baseline IA-2026-12-09-v1. Maintain a draft branch, genuine minimum 18/20, three separate reviews (analytical, engineering, visual/documentation) and owner acceptance before merge. No generic dashboard duplication or unverified claims.

1. Signal engine and independent numerical tests; documented official archive provenance and strict expected inventory.
2. Distinct industrial replay workspace: channel selection, chronological scrubber, amplitude envelope, PSD, reference trend, alert evidence, scenario simulation. Demonstration clearly labelled; real aggregate research separated.
3. Real IMS validation: initial reference interval fixed at first 100 snapshots; compare per-channel change scores, alert counts and timings. Do not claim nonfailed channels are known healthy. Use nominal 20 kHz from documentation, 20,480 samples (1.024 s at nominal rate), actual timestamp gaps. Test 2 expected 984 files, four channels; source hash recorded at acquisition. Exact fault onset unlabelled.
4. Independent run and bearing-separated evaluation, causal forecasting, uncertainty and RUL proxy relative to experiment endpoint (only where justified). BuildML and Xplora integration only after API verification, TDA ablation against same conventional baselines. No split by overlapping windows or random rows.
5. Explicit hypothetical maintenance cost scenarios, reproducible results, browser screenshot evidence, accessibility checks and release docs.

Alert reference uses median/MAD and fixed positive floors; threshold 6, persistence 3, gaps >3x reference median reset streak. Initial interval is assumed reference, not independently certified healthy. Forecast local linear trend versus last observation at six-snapshot horizon; final 30% target positions, prediction origins strictly earlier. Irregular gaps prevent a fixed elapsed-time interpretation. No retrospective failure label in prediction inputs.

Sources: NASA official catalogue https://data.nasa.gov/dataset/ims-bearings and PCoE https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/ . Official archive https://phm-datasets.s3.amazonaws.com/NASA/4.+Bearings.zip . Catalogue references US government works but contributor data originates with IMS; do not infer redistribution rights. No raw source files in GitHub. Software licence pending owner approval.

Score categories /4 each: analytical depth, engineering, practical usefulness, visual design, documentation. Only executed evidence receives credit.

## Initial development evidence

Run 48329354354 passed 12 signal/monitor tests. The deterministic 180-snapshot four-channel fixture produced 84 alerts on the injected degradation channel and zero on the three comparison channels. This is not a detection-rate estimate. The initial official data run 48329354364 failed with HTTP 403 from NASA's listed S3 URL. A second catalogue-listed route (https://data.nasa.gov/docs/legacy/IMS.zip) is now tried only on acquisition failure. No empirical signal findings have been asserted. The replay UI is implemented separately from the acquisition path.

The first browser assertion failed because CSS uppercased the state label (run 48329771057); case-normalised assertions and stale trace clearing were added. Capture run 48330055341 passed 13 tests and browser interaction checks at 320/390/768/1440px; desktop and mobile screenshots were visually inspected. Mobile SVG tick labels were undersized, so the plots now use actual container widths and redraw after viewport changes. The legacy official archive was acquired in run 48330054834, but nested archive decoding failed. Sidecar filtering and nested format diagnostics are now added; the exact cause remains unverified. Current score 10.5/20 (analytical 2.0, engineering 2.75, usefulness 2.0, visuals 2.0, docs 1.75). No real-data or ML/TDA success claimed; no merge.

## Phase 2 protocol extension

The official legacy archive passed run 48330491460 (1,061,902,801 bytes, SHA-256 6cb42c263b0281c725abf99f4b9fcf49915c949f31dbd2333877dc2e06ce9ec2). All 984 Test 2 snapshots decoded; 80,609,280 values. The source digest is now mandatory. Test 1 (eight channels) and Test 3 (four channels, also archive alias 4th_test) are analysed separately. Test 3 actual inventory may differ from the documentation; record full observed inventory and explicitly limit the comparison to the declared endpoint 2004-04-04 19:01:57, with excluded count. No inferred healthy labels or exact fault onset. Policy sensitivity grid: two methods × four thresholds × three persistence values, per channel, no retrospective optimum selection. Elapsed forecasts target one hour after origin, first observed target within ten minutes after requested time; forecasts are made for the fixed requested hour, not using the future observed target timestamp. Full-run forecast results hidden until replay endpoint. Local IMS display cache is optional, source-locked, ignored and never uploaded.

## Phase 5 release gates

Retain the separate Test 3 full-archive sensitivity study; no physical RUL target is established. Replay now exposes synchronized shared and relative RMS scores after the reference interval. Local cache validation checks the database SHA-256 and exact timestamp/channel key inventory rather than row count alone. These are consistency safeguards, not signatures or access-control guarantees. The first 40/100 observations remain reference fitting, not online alerts. Release review must check source provenance, exact numerical aggregates, data boundaries and mobile rendering separately.

Xplora real-data workflow 48346927913 passed on the pinned library revision. All 16 groups, 38,976 rows and exact 10/60-minute RMS pair counts reconciled with the independent timestamp oracle. Test 1 has 24 long and 188 off-grid gaps per channel; Test 2 has none; Test 3 has three long and five off-grid gaps per channel in the primary interval.
