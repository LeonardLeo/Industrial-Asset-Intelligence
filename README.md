# Industrial Asset Intelligence

Vibration measurements offer a way to investigate changes in rotating equipment before its final recorded failure. This project brings signal inspection, reference-calibrated condition monitoring and chronological forecasting into a historical research workbench.

## Run the generated demonstration

```sh
python -m pip install -r requirements.txt
python -m asset_intelligence.demo
python -m asset_intelligence.server
```

Open http://127.0.0.1:8000. Scrub the timeline, select channels, inspect waveforms and spectra, compare the reference-calibrated alert evidence and review retrospective forecasting errors.

The generated four-channel rig is synthetic. Its degradation is injected deliberately to verify the software, not to demonstrate field accuracy.

## Replay workspace

![Synthetic condition replay](docs/screenshots/condition-replay.png)

[Mobile capture](docs/screenshots/mobile.png) · [Capture provenance](docs/screenshots/manifest.json)

## Research record

The local application includes an [aggregate research page screenshot](docs/screenshots/research-record.png) containing the verified IMS Test 2 baseline (run 48330491460). The official archive hash is pinned to the verified source.

To prepare the separate local-only recorded replay, confirm the source terms first:

```sh
python -m pip install -r requirements-data.txt
python -m asset_intelligence.local_replay --confirm-source-terms
python -m asset_intelligence.server --local-ims runs/ims-replay
```

An existing copy of the official archive can be supplied with `--archive /path/to/IMS.zip`. Its digest must match. The ignored local replay directory contains derived signal envelopes, spectra and features, not raw vibration files. Do not commit or upload this directory. The browser is loopback-only and does not control equipment.

## Real-data research

```sh
python -m pip install -r requirements-data.txt
python -m asset_intelligence.ims
```

The optional research run downloads the official IMS archive into temporary storage, analyses test 2, and exports aggregate results only. Allow several GB of temporary storage. Raw vibration files are not redistributed. Source: [NASA PCoE](https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/), Bearing Data Set, J. Lee, H. Qiu, G. Yu, J. Lin and Rexnord Technical Services (2007), IMS, University of Cincinnati.

This is experimental research software, not an equipment safety controller. A flagged change does not establish a defect, and a historical run endpoint is not an independently measured failure onset.

[Research plan and release gates](docs/RESEARCH_PLAN.md)

## BuildML forecast benchmark

The optional benchmark uses local Test 2 features, with chronological 60/20/20 source intervals and complete history/target containment in each interval. A validation-only choice among fixed ridge and random-forest candidates is compared with persistence and local linear trend on identical targets. No future window, failure label or endpoint time is an input. Run after preparing the local replay:

```sh
python -m pip install -r requirements-ml.txt
python -m asset_intelligence.ml_forecast
```

Only aggregate errors and model names are exported; no weights or per-record predictions. See [forecast protocol](docs/forecast-protocol.md).

## Inspection policy lab

Open the Policy lab to compare 24 fixed threshold/persistence combinations on the loaded series, using explicit hypothetical inspection and downtime costs. The calculator charges one inspection per alert episode; it neither models successful repair nor claims avoided failures. All scenario parameters and results can be exported locally. The research record now includes the three-run investigation (9,464 decoded snapshots; 7,588 in primary intervals) and the executed BuildML benchmark. The default policy flagged approximately 94–95% of Test 1 post-reference observations. Persistence or local trend beat both learned feature families on held-out MAE in every Test 2 channel. These negative results are retained.

## Topology ablation

The executed time-delay topology study (458 selected snapshots; 262/75/96 matched examples per channel) used seven H0/H1 summaries and fixed ridge models. Topology improved two channels marginally and worsened two; neither learned family beat the best simple baseline on test MAE. See [protocol](docs/topology-protocol.md) and [run 48335958821](https://github.com/LeonardLeo/Industrial-Asset-Intelligence/actions/runs/48335958821). The optional topology dependencies are separate from the application.

## Regime analysis

The shared/relative RMS study and whole-run BuildML transfer study passed in run 48339656645. One of three transfer rotations improved persistence MAE; the other two worsened it. Absolute and relative alerts remain separate evidence sources; no model is deployed.

The envelope spectrum uses unfiltered Hilbert amplitude and Welch PSD through 2 kHz. It is an exploratory signal view, not a bearing defect-frequency classifier. Replay schema 2 requires regeneration of earlier synthetic or local caches into a new destination. Recorded caches must also contain the trace database SHA-256 fingerprint; older schema-2 caches without this fingerprint are intentionally rejected. Choose a new destination rather than overwriting existing data. Sampling is restricted to the documented nominal 20 kHz, so the four band fractions span the full Nyquist interval.

## Forecast uncertainty

The chronological residual study (run 48346515704) compares fixed and rolling intervals around persistence at nominal 80%, 90% and 95% coverage. At nominal 90%, rolling calibration improves achieved coverage on every channel but none attains 90%; mean widths increase. See [protocol](docs/uncertainty-protocol.md). These are observed historical coverage rates, not guaranteed uncertainty bounds or predictions of failure.
