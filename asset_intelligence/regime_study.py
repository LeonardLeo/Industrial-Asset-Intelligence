"""Run-level transfer investigation and common-mode decomposition on pinned IMS archive."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from datetime import datetime
from bisect import bisect_left
import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.ensemble import RandomForestRegressor
from .ims import acquire,read_archive,ARCHIVE_SHA
from .regime import analyse_regime
from .ml_forecast import fit,evaluate,metrics

FEATURES=("log_current","log_lag1","log_lag3","log_lag6","log_mean12","log_std12","relative_log","kurtosis","crest","band_2000_5000","band_5000_10000")
REFERENCE=100

def examples(stamps,rows,run):
    ts=np.array([(datetime.fromisoformat(t)-datetime.fromisoformat(stamps[0])).total_seconds() for t in stamps])
    x=np.array([[v["rms"] for v in rows[t]] for t in stamps])
    ref=np.maximum(np.median(x[:REFERENCE],axis=0),1e-9)
    z=np.log(np.maximum(x,1e-9)/ref)
    out=[]
    for i in range(REFERENCE+11,len(stamps)):
        j=bisect_left(ts,ts[i]+3600,i+1)
        if j==len(ts) or ts[j]-ts[i]-3600>600:continue
        # Do not bridge long history gaps: each of the preceding 11 intervals <=30 minutes.
        if np.max(np.diff(ts[i-11:i+1]))>1800:continue
        for k,v in enumerate(rows[stamps[i]]):
            a=z[i-11:i+1,k]
            peers=np.delete(z[i],k)
            out.append({"run":run,"channel":k+1,"origin":i,"target_index":j,
                "log_current":float(a[-1]),"log_lag1":float(a[-2]),"log_lag3":float(a[-4]),"log_lag6":float(a[-7]),
                "log_mean12":float(a.mean()),"log_std12":float(a.std()),"relative_log":float(a[-1]-np.median(peers)),
                **{name:v[name] for name in FEATURES[-4:]},"target":float(z[j,k]),"persistence":float(z[i,k])})
    return out

def transfer(frame):
    results=[]
    for train,val,test in ((1,2,3),(2,3,1),(3,1,2)):
        part={k:np.flatnonzero(frame.run.to_numpy()==r).tolist() for k,r in zip(("train","validation","test"),(train,val,test))}
        assert all(part.values())
        candidates={"ridge":Ridge(alpha=10.),"forest":RandomForestRegressor(n_estimators=80,max_depth=6,min_samples_leaf=20,n_jobs=1,random_state=42)}
        fitted={k:fit(frame,part,FEATURES,v) for k,v in candidates.items()}
        validation={k:evaluate(v,"validation") for k,v in fitted.items()}
        selected=min(validation,key=lambda k:(validation[k]["mae"],k))
        v=frame.iloc[part["validation"]];t=frame.iloc[part["test"]]
        results.append({"train_run":train,"validation_run":val,"test_run":test,"counts":{k:len(v) for k,v in part.items()},
            "validation":validation,"selected":selected,"validation_persistence":metrics(v.target,v.persistence),
            "test_model":evaluate(fitted[selected],"test"),"test_persistence":metrics(t.target,t.persistence)})
    return results

def main():
    all_examples=[];regime=[];inventory=[]
    with TemporaryDirectory() as tmp:
        root=Path(tmp);p=root/"ims.zip";source=acquire(p)
        for run in (1,2,3):
            rows,inv=read_archive(p,root,run=run)
            stamps=[t for t in sorted(rows) if run!=3 or t<="2004-04-04T19:01:57"]
            if len(stamps)!={1:2156,2:984,3:4448}[run]:raise ValueError("Research interval changed")
            regime.append({"run":run,**analyse_regime(stamps,rows)})
            all_examples.extend(examples(stamps,rows,run))
            inventory.append({"run":run,"decoded":len(rows),"analysed":len(stamps)})
            print(json.dumps({"run":run,"analysed":len(stamps),"examples_so_far":len(all_examples)}),flush=True)
    frame=pd.DataFrame(all_examples)
    result={"archive_sha256":ARCHIVE_SHA,"inventory":inventory,"regime":regime,"transfer":transfer(frame),
            "features":list(FEATURES),"scope":"Three rotations with entire experiment held out; training/validation/test use different runs. Target log RMS relative to initial 100 local observations; not RUL. Local reference assumed available before forecasts. Common and relative monitoring are separate descriptive views; no ground-truth diagnosis, no external rig generalisation."}
    p=Path("runs/regime-study.json");p.parent.mkdir(exist_ok=True);p.write_text(json.dumps(result,indent=2,allow_nan=False));print(json.dumps(result,indent=2))
if __name__=="__main__":main()
