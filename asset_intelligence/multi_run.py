"""Source-locked descriptive cross-run research, with archive inventory reconciliation."""
import json
from datetime import datetime
from tempfile import TemporaryDirectory
from pathlib import Path
import numpy as np
from .ims import acquire,read_archive,RUN_CHANNELS
from .policies import sensitivity,elapsed_forecast

def analyse_run(rows,inventory,run):
    stamps=sorted(rows)
    # Dataset documentation's test-3 interval differs from some archives.
    # Preserve full observed inventory, and compare only the declared date interval.
    declared_end="2004-04-04T19:01:57"
    used=[t for t in stamps if t<=declared_end] if run==3 else stamps
    if run==3 and len(used)<4000:raise ValueError("Unexpected declared interval inventory")
    gaps=np.diff([(datetime.fromisoformat(t)-datetime.fromisoformat(used[0])).total_seconds() for t in used])
    assets=[]
    for j in range(RUN_CHANNELS[run]):
        series=[{"timestamp":t,**rows[t][j]} for t in used]
        assets.append({"channel":j+1,"reference_median_rms":float(np.median([r["rms"] for r in series[:100]])),
                       "final_median_rms":float(np.median([r["rms"] for r in series[-20:]])),
                       "sensitivity":sensitivity(series),"elapsed_forecast":elapsed_forecast(series)})
    return {"run":run,"inventory":inventory,"observed_count":len(stamps),"observed_first":stamps[0],"observed_last":stamps[-1],
            "analysis_count":len(used),"analysis_first":used[0],"analysis_last":used[-1],
            "excluded_after_documented_endpoint":len(stamps)-len(used),
            "gap_minutes":{"median":float(np.median(gaps)/60),"max":float(gaps.max()/60),"over_30_minutes":int((gaps>1800).sum())},
            "channels":assets}

def main():
    with TemporaryDirectory() as tmp:
        root=Path(tmp);path=root/"ims.zip";source=acquire(path)
        out=[]
        for run in (1,2,3):
            rows,inventory=read_archive(path,root,run=run)
            result=analyse_run(rows,inventory,run)
            out.append(result)
            print(json.dumps({"run":run,"observed":result["observed_count"],"analysis":result["analysis_count"],"first":result["observed_first"],"last":result["observed_last"]}),flush=True)
            del rows
    data={"source":source,"runs":out,"scope":"Descriptive within-run calibration, no independently labelled fault onset. Test 3 explicitly limits analysis to documented endpoint; full archive inventory retained. Policy grid not tuned against endpoints. Elapsed forecasts use only origin features; target matched within fixed tolerance. No population generalisation."}
    p=Path("runs/multi-run.json");p.parent.mkdir(exist_ok=True);p.write_text(json.dumps(data,indent=2,allow_nan=False))
    print(json.dumps({"source":source,"scope":data["scope"],"runs":[{**{k:v for k,v in r.items() if k!="channels"},"channels":[{**{k:v for k,v in c.items() if k!="sensitivity"},"default":c["sensitivity"]["default"]} for c in r["channels"]]} for r in out]},indent=2),flush=True)
if __name__=="__main__":main()
