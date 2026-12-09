"""Cross-check grouped chronology using the pinned Xplora Automated EDA API.

No HTML, raw features, timestamp arrays or full EDA report are published.
"""
from datetime import timedelta
from tempfile import TemporaryDirectory
from pathlib import Path
import json
import pandas as pd
from xplora_eda import analyse
from .ims import acquire,read_archive,ARCHIVE_SHA

FIELDS=("rms","kurtosis","crest","band_2000_5000","band_5000_10000")

def verify(frame):
    frame=frame.copy()
    frame["timestamp"]=pd.to_datetime(frame["timestamp"])
    report=analyse(frame,time_column="timestamp",group_column="series",frequency="10min",
                   max_lags=1,seasonal_lags=(6,),max_time_groups=20,include_values=True).to_dict()
    temporal=report["temporal"]
    if temporal["groups_analysed"]!=frame.series.nunique() or temporal["rows_analysed"]!=len(frame):
        raise ValueError("Incomplete grouped coverage")
    result=[]
    for group in temporal["groups"]:
        name=group["group_value"];d=group["diagnostics"]
        own=frame[frame.series==name].sort_values("timestamp")
        stamps=list(own.timestamp);unique=set(stamps)
        expected={k:sum(t-timedelta(minutes=10*k) in unique for t in stamps) for k in (1,6)}
        gaps=[b-a for a,b in zip(stamps,stamps[1:])]
        assert d["duplicate_timestamp_rows"]==0 and d["missing_timestamps"]==0
        assert d["distinct_timestamps"]==len(stamps)
        assert d["intervals_longer_than_frequency"]==sum(x>timedelta(minutes=10) for x in gaps)
        assert d["intervals_off_grid"]==sum(x%timedelta(minutes=10)!=timedelta(0) for x in gaps)
        rms=[x for x in d["lag_associations"] if x["column"]=="rms"]
        assert {x["lag"]:x["paired_rows"] for x in rms}==expected
        result.append({"series":name,"rows":len(stamps),"long_gaps":d["intervals_longer_than_frequency"],
                       "off_grid_gaps":d["intervals_off_grid"],"rms_lags":rms,"independent_oracle_match":True})
    return {"groups":result,"groups_analysed":len(result),"rows":len(frame),"fields":list(FIELDS)}

def main():
    records=[]
    with TemporaryDirectory() as tmp:
        root=Path(tmp);path=root/"ims.zip";acquire(path)
        for run in (1,2,3):
            rows,_=read_archive(path,root,run=run)
            stamps=[t for t in sorted(rows) if run!=3 or t<="2004-04-04T19:01:57"]
            if len(stamps)!={1:2156,2:984,3:4448}[run]:raise ValueError("Unexpected primary interval")
            for t in stamps:
                for j,v in enumerate(rows[t]):
                    records.append({"timestamp":t,"series":f"T{run}-CH{j+1:02}",**{k:v[k] for k in FIELDS}})
            print(json.dumps({"run":run,"snapshot_count":len(stamps)}),flush=True)
    result={"source_sha256":ARCHIVE_SHA,"xplora_commit":"b716de9aa46e0787d477ac6cf7f2fd8e4dadb201",**verify(pd.DataFrame(records)),
            "scope":"Descriptive data readiness audit across independent run/channel timestamp groups. Exact 10/60 minute RMS lag counts and gap metrics checked against a separate timestamp-set oracle. Correlations are descriptive, not forecasts. No full EDA report, source-derived rows or raw signals exported."}
    p=Path("runs/xplora-audit.json");p.parent.mkdir(exist_ok=True);p.write_text(json.dumps(result,indent=2,allow_nan=False));print(json.dumps(result,indent=2))
if __name__=="__main__":main()
