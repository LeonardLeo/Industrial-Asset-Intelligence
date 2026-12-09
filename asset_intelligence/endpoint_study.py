"""Test 3 archive endpoint sensitivity, not physical remaining useful life."""
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime
import json
import numpy as np
from .ims import acquire,read_archive,ARCHIVE_SHA
from .regime import analyse_regime
from .policies import sensitivity

DOCUMENTED_END="2004-04-04T19:01:57"

def compare(rows):
    all_stamps=sorted(rows)
    declared=[t for t in all_stamps if t<=DOCUMENTED_END]
    if len(all_stamps)!=6324 or len(declared)!=4448:raise ValueError("Unexpected Test 3 inventory")
    if declared[-1]!=DOCUMENTED_END:raise ValueError("Documented cutoff missing")
    ref=100
    data=[]
    for name,stamps in (("documented_interval",declared),("full_archive",all_stamps)):
        result=analyse_regime(stamps,rows,ref)
        channels=[]
        for j,c in enumerate(result["channels"]):
            series=[{"timestamp":t,**rows[t][j]} for t in stamps]
            initial=float(np.median([r["rms"] for r in series[:ref]]))
            final=float(np.median([r["rms"] for r in series[-20:]]))
            channels.append({**c,"reference_median_rms":initial,"final_median_rms":final,"final_reference_ratio":final/initial,
                             "rms_only_default":next(p for p in sensitivity(series,ref)["policies"] if p["method"]=="rms_only" and p["threshold"]==6 and p["persistence"]==3)})
        data.append({"interval":name,"snapshots":len(stamps),"first":stamps[0],"last":stamps[-1],"shared_rms":result["shared_rms"],"channels":channels})
    # The same fixed-reference causal policy must not revise earlier first alerts.
    for a,b in zip(data[0]["channels"],data[1]["channels"]):
        for key in ("absolute_four_feature","relative_rms","rms_only_default"):
            if a[key]["first_alert"] is not None:assert a[key]["first_alert"]==b[key]["first_alert"]
            assert a[key]["alert_snapshots"]<=b[key]["alert_snapshots"]
    return {"intervals":data,"additional_snapshots":len(all_stamps)-len(declared),
            "additional_calendar_hours":(datetime.fromisoformat(all_stamps[-1])-datetime.fromisoformat(declared[-1])).total_seconds()/3600,
            "scope":"Both intervals use identical initial reference and fixed alert rules. Endpoint proximity is retrospective and changes when the endpoint definition changes. Neither endpoint is independently verified physical failure time. No RUL fitting, no fault-onset or operational recommendation."}

def main():
    with TemporaryDirectory() as tmp:
        root=Path(tmp);path=root/"ims.zip";acquire(path)
        rows,inventory=read_archive(path,root,run=3)
    out={"archive_sha256":ARCHIVE_SHA,"inventory":inventory,**compare(rows)}
    p=Path("runs/endpoint-study.json");p.parent.mkdir(exist_ok=True);p.write_text(json.dumps(out,indent=2,allow_nan=False));print(json.dumps(out,indent=2))
if __name__=="__main__":main()
