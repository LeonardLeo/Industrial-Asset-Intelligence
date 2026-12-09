"""Purged chronological BuildML regression benchmark on real recorded RMS."""
import json
from pathlib import Path
from datetime import datetime
from bisect import bisect_left
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from buildml import Session
from .ims import ARCHIVE_SHA

WINDOW=12
HOURS=1
TOLERANCE=10*60
EXTRA=("crest","kurtosis","spectral_centroid_hz","envelope_rms","band_2000_5000","band_5000_10000")
LAGS=tuple(f"lag_{i}" for i in range(WINDOW))
SEED=42

def design(rows):
    """Disjoint raw-time support between splits; overlapping examples within each split."""
    ts=np.array([(datetime.fromisoformat(r["timestamp"])-datetime.fromisoformat(rows[0]["timestamp"])).total_seconds() for r in rows])
    if not np.all(np.diff(ts)>0):raise ValueError("Nonmonotonic timestamps")
    y=np.array([r["rms"] for r in rows]);n=len(y)
    boundaries=(0,int(.6*n),int(.8*n),n)
    records=[];part={k:[] for k in ("train","validation","test")};counts={}
    for key,lo,hi in zip(part,boundaries,boundaries[1:]):
        discarded=0
        for i in range(lo+WINDOW-1,hi):
            wanted=ts[i]+HOURS*3600
            j=bisect_left(ts,wanted,i+1,hi)
            if j==hi or ts[j]-wanted>TOLERANCE:discarded+=1;continue
            history=y[i-WINDOW+1:i+1];t=(ts[i-WINDOW+1:i+1]-ts[i])/3600
            slope=np.dot(t-t.mean(),history-history.mean())/np.sum((t-t.mean())**2)
            trend=max(0,float(history.mean()+slope*(HOURS-t.mean())))
            rec={**{name:float(v) for name,v in zip(LAGS,history)},**{name:float(rows[i][name]) for name in EXTRA},
                 "history_slope":float(slope),"history_duration_hours":float(-t[0]),"target":float(y[j]),
                 "persistence":float(y[i]),"trend":trend,"origin":i,"target_index":j,"start":i-WINDOW+1}
            part[key].append(len(records));records.append(rec)
        counts[key]={"source_interval":[lo,hi],"examples":len(part[key]),"unmatched_or_boundary":discarded}
    if min(map(len,part.values()))<30:raise ValueError("Insufficient examples per partition")
    frame=pd.DataFrame(records)
    for key,lo,hi in zip(part,boundaries,boundaries[1:]):
        assert (frame.iloc[part[key]]["start"]>=lo).all() and (frame.iloc[part[key]]["target_index"]<hi).all()
    return frame,part,counts

def metrics(y,p):
    e=np.asarray(p)-np.asarray(y)
    return {"mae":float(np.abs(e).mean()),"rmse":float(np.sqrt(np.mean(e**2)))}

def fit(frame,part,columns,estimator):
    d=frame[list(columns)+["target"]].copy()
    session=Session.ingest(d).set_roles({**{k:"feature" for k in columns},"target":"target"})
    session.inject_split(train_indices=part["train"],validation_indices=part["validation"],test_indices=part["test"])
    session.scale(method="standard")
    session.fit(estimator,task="regression")
    return session

def evaluate(session,key):
    r=session.evaluate(partition=key).metrics
    return {k:float(r[k]) for k in ("mae","rmse","r2") if k in r}

def study_channel(rows):
    frame,part,counts=design(rows)
    result={"partitions":counts,"baselines":{},"models":{}}
    for key in ("validation","test"):
        d=frame.iloc[part[key]]
        result["baselines"][key]={k:metrics(d.target,d[k]) for k in ("persistence","trend")}
    for family,columns in (("lag_only",LAGS+("history_slope","history_duration_hours")),("lag_plus_signal",LAGS+("history_slope","history_duration_hours")+EXTRA)):
        candidates={"ridge_1":Ridge(alpha=1.),"ridge_10":Ridge(alpha=10.),"forest":RandomForestRegressor(n_estimators=120,max_depth=5,min_samples_leaf=8,n_jobs=1,random_state=SEED)}
        fits={k:fit(frame,part,columns,v) for k,v in candidates.items()}
        val={k:evaluate(s,"validation") for k,s in fits.items()}
        winner=min(val,key=lambda k:(val[k]["mae"],k))
        result["models"][family]={"features":list(columns),"validation":val,"selected":winner,"test":evaluate(fits[winner],"test")}
    return result

def main():
    d=json.loads(Path("runs/ims-replay/replay.json").read_text())
    if d["mode"]!="ims_local" or d["source"]["sha256"]!=ARCHIVE_SHA:raise ValueError("Source mismatch")
    out={"archive_sha256":ARCHIVE_SHA,"window":WINDOW,"horizon_hours":HOURS,"target_tolerance_minutes":TOLERANCE/60,
         "channels":[{"id":a["id"],**study_channel(a["monitor"]["rows"])} for a in d["assets"]],
         "scope":"Same-run per-channel RMS regression; chronological disjoint source intervals. Within-partition examples overlap. Target is observed RMS, not failure or remaining life. Validation-only choice per model family; fixed families both reported on test. No cross-machine generalisation."}
    p=Path("runs/buildml-forecast.json");p.write_text(json.dumps(out,indent=2,allow_nan=False));print(json.dumps(out,indent=2))
if __name__=="__main__":main()
