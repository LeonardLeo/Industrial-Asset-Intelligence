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

## Real-data research

```sh
python -m pip install -r requirements-data.txt
python -m asset_intelligence.ims
```

The optional research run downloads the official IMS archive into temporary storage, analyses test 2, and exports aggregate results only. Allow several GB of temporary storage. Raw vibration files are not redistributed. Source: [NASA PCoE](https://www.nasa.gov/intelligent-systems-division/discovery-and-systems-health/pcoe/pcoe-data-set-repository/), Bearing Data Set, J. Lee, H. Qiu, G. Yu, J. Lin and Rexnord Technical Services (2007), IMS, University of Cincinnati.

This is experimental research software, not an equipment safety controller. A flagged change does not establish a defect, and a historical run endpoint is not an independently measured failure onset.

[Research plan and release gates](docs/RESEARCH_PLAN.md)
