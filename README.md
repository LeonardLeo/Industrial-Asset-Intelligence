# Industrial Asset Intelligence

A historical condition-monitoring workbench for inspecting vibration signals, testing alert policies and studying the reliability of forecasts. The application uses a deterministic generated rig for demonstration and supports local replay of the original IMS Test 2 experiment. It does not connect to equipment or diagnose faults.

![Condition replay with vibration history, spectrum and alert evidence](docs/screenshots/condition-replay.png)

## Run locally

Requires Python 3.11 (the version used for verification).

```sh
python -m pip install -r requirements.txt
python -m asset_intelligence.demo
python -m asset_intelligence.server
```

Open [http://127.0.0.1:8000](http://127.0.0.1:8000). Use the Condition Replay to select a channel, move through the timeline, inspect vibration and envelope power spectra, compare frequency bands and separate shared from channel-relative changes. Scores are withheld during reference fitting. The generated rig deliberately introduces degradation in one channel; it is not empirical evidence.

## Three workspaces

- **Condition Replay:** chronology, waveform display, Welch spectra, reference-calibrated alert evidence and synchronized channel comparison. [Mobile view](docs/screenshots/mobile.png).
- **Research Record:** verified aggregate experiments, limitations and downloadable results. [Desktop](docs/screenshots/research-record.png) · [mobile](docs/screenshots/research-mobile.png).
- **Policy Lab:** compare 24 fixed threshold/persistence configurations, hypothetical episode-based inspection costs and downloadable scenario assumptions. [Desktop](docs/screenshots/policy-lab.png) · [mobile](docs/screenshots/policy-mobile.png).

## Recorded IMS replay

Install the optional data dependencies (a system libarchive installation is required; Ubuntu CI provides it). Review the [NASA source terms and catalogue](https://data.nasa.gov/dataset/ims-bearings) before confirming local processing.

```sh
python -m pip install -r requirements-data.txt
python -m asset_intelligence.local_replay --confirm-source-terms
python -m asset_intelligence.server --local-ims runs/ims-replay
```

An existing official archive can be supplied with `--archive /path/to/IMS.zip`. Its SHA-256 must match the pinned source. Allow several GB of temporary disk space. The optional local cache contains derived envelopes, power spectra and signal features, not the raw source files. It is ignored by Git and must not be uploaded. Replay metadata and trace database fingerprints and the exact channel/timestamp inventory are checked at startup. Older caches without the trace database fingerprint require regeneration into a **new** destination using `--destination`; do not overwrite them. The server listens on loopback only.

## What the research found

The official archive contains 9,464 snapshots and 951,910,400 individual channel measurements. The predeclared primary intervals contain 7,588 snapshots across 16 run/channel series. Test 3 includes 1,876 further observations beyond the documented interval; these are not assumed invalid or labelled as physical failure times.

| Study | Main observation | Executed workflow |
|---|---|---|
| IMS Test 2 baseline | Channel 1 median RMS increased 4.88-fold | [48330491460](https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/48330491460) |
| Multi-run alert policies | Test 1 absolute alerts cover almost 95% of post-reference snapshots | [48334677519](https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/48334677519) |
| BuildML chronological forecasts | Neither learned family beats the best simple baseline on held-out MAE | [48335473847](https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/48335473847) |
| Time-delay topology ablation | Two small improvements over ridge, two deteriorations; no simple-baseline win | [48335958821](https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/48335958821) |
| Whole-run transfer | One of three rotations improves persistence MAE | [48339656645](https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/48339656645) |
| Forecast uncertainty | Rolling 90% intervals achieve only 77.8–80.9% empirical coverage | [48346515704](https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/48346515704) |
| Xplora temporal audit | All 16 grouped series match an independent gap and exact-time lag oracle | [48346927913](https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/48346927913) |
| Test 3 endpoint sensitivity | Channel 3 final median RMS changes from 1.01× to 6.08× reference when the full archive is included | [48348305280](https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/48348305280) |

The research record retains unsuccessful model comparisons. No learned model is deployed. The reference interval is assumed relatively stable, not independently labelled healthy. A persistent change is not an independently verified fault onset. An archived endpoint is not a measured physical remaining-life target. The primary and complete Test 3 intervals give substantially different results; both are shown rather than treating either as failure truth. Replay is retrospective: the browser receives the loaded series, and hides future points visually; it is not a blinded live experiment. The unfiltered Hilbert envelope PSD is exploratory, not a validated bearing defect-frequency diagnostic. The cost calculator does not model successful repair or avoided failures.

## Reproduce the studies

Install `requirements-data.txt` for the official archive and run `python -m asset_intelligence.ims` or `python -m asset_intelligence.multi_run`. Optional libraries are pinned to source revisions. For the BuildML study, prepare the local replay first.

| Study | Dependencies | Module |
|---|---|---|
| Chronological BuildML | requirements-ml.txt | asset_intelligence.ml_forecast |
| Topology ablation | requirements-tda.txt | asset_intelligence.topology_study |
| Whole-run transfer | requirements-data.txt + requirements-ml.txt | asset_intelligence.regime_study |
| Residual intervals | requirements-data.txt | asset_intelligence.uncertainty_study |
| Xplora audit | requirements-xplora.txt | asset_intelligence.xplora_audit |
| Endpoint sensitivity | requirements-data.txt | asset_intelligence.endpoint_study |

Execute each module with `python -m MODULE`. Outputs are aggregate JSON in the ignored `runs/` directory. The research modules acquire the pinned official archive into temporary storage; network access and local processing permission are required. No trained weights or source-derived per-observation results are redistributed.

## Verification and sources

```sh
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m asset_intelligence.demo
python -m playwright install chromium
python scripts/browser_check.py
```

[Capture provenance](docs/screenshots/manifest.json) · [Research plan](docs/RESEARCH_PLAN.md) · [Forecast protocol](docs/forecast-protocol.md) · [Topology](docs/topology-protocol.md) · [Regime](docs/regime-protocol.md) · [Uncertainty](docs/uncertainty-protocol.md) · [Xplora](docs/xplora-protocol.md) · [Endpoint sensitivity](docs/endpoint-protocol.md)

Source: [NASA PCoE Bearing Data Set](https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/), J. Lee, H. Qiu, G. Yu, J. Lin and Rexnord Technical Services (2007), IMS, University of Cincinnati. Nominal sampling rate 20 kHz; physical measurement units not confirmed. Source data and software licensing are separate.

## Licence

Original project software and documentation are available under [Apache-2.0](LICENSE). Third-party source data and dependencies retain their own terms. See [data and dependency boundaries](docs/DATA_AND_DEPENDENCIES.md) and [NOTICE](NOTICE).
