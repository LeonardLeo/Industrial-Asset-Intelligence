import json
from pathlib import Path
from asset_intelligence.ims import ARCHIVE_SHA
def test_frozen_baseline():
    d=json.loads((Path(__file__).parents[1]/"asset_intelligence/web/research-results.json").read_text())
    a=d["aggregate"]
    assert a["source"]["sha256"]==ARCHIVE_SHA
    assert a["inventory"]["test2_snapshots"]==984
    assert [x["alert_snapshots"] for x in a["assets"]]==[440,95,77,200]
    assert len(d["source_commit"])==40

def test_multi_run_and_matched_research():
    d=json.loads((Path(__file__).parents[1]/"asset_intelligence/web/research-results.json").read_text())
    runs=d["multi_run"]["aggregate"]["runs"]
    assert sum(r["observed_count"] for r in runs)==9464
    assert sum(r["analysis_count"] for r in runs)==7588
    assert sum(r["observed_count"]*len(r["channels"])*20480 for r in runs)==951910400
    assert runs[2]["excluded_after_documented_endpoint"]==1876
    for ch in d["buildml"]["aggregate"]["channels"]:
        assert [ch["partitions"][k]["examples"] for k in ("train","validation","test")]==[573,180,180]
        baseline=min(v["mae"] for v in ch["baselines"]["test"].values())
        assert all(v["test"]["mae"]>baseline for v in ch["models"].values())
    for ch in d["topology"]["aggregate"]["channels"]:
        assert ch["examples"]=={"train":262,"validation":75,"test":96}
        assert min(v["test"]["mae"] for v in ch["feature_sets"].values())>min(v["mae"] for v in ch["baselines"]["test"].values())

def test_regime_reconciliation():
    d=json.loads((Path(__file__).parents[1]/"asset_intelligence/web/research-results.json").read_text())
    r=d["regime"]["aggregate"]
    assert len(r["transfer"])==3
    assert [x["test_run"] for x in r["transfer"]]==[3,1,2]
    assert sum(x["test_model"]["mae"]<x["test_persistence"]["mae"] for x in r["transfer"])==1
    assert sum(len(x["channels"]) for x in r["regime"])==16

def test_uncertainty_snapshot():
    d=json.loads((Path(__file__).parents[1]/"asset_intelligence/web/research-results.json").read_text())
    for ch in d["uncertainty"]["aggregate"]["channels"]:
        assert ch["calibration_count"]==ch["test_count"]==388
        q=next(x for x in ch["levels"] if x["nominal_coverage"]==.9)
        assert q["fixed"]["overall"]["coverage"]<q["rolling"]["overall"]["coverage"]<.9
        assert q["rolling"]["overall"]["mean_width"]>q["fixed"]["overall"]["mean_width"]

def test_xplora_snapshot():
    d=json.loads((Path(__file__).parents[1]/"asset_intelligence/web/research-results.json").read_text())
    a=d["xplora"]["aggregate"]
    assert a["source_sha256"]==ARCHIVE_SHA and a["groups_analysed"]==16 and a["rows"]==38976
    assert sum(g["rows"] for g in a["groups"])==a["rows"]
    assert all(g["independent_oracle_match"] for g in a["groups"])
    for run,counts in ((1,(24,188,2106,1979)),(2,(0,0,983,978)),(3,(3,5,4441,4421))):
        for g in (x for x in a["groups"] if x["series"].startswith(f"T{run}-")):
            assert (g["long_gaps"],g["off_grid_gaps"],*[x["paired_rows"] for x in g["rms_lags"]])==counts
