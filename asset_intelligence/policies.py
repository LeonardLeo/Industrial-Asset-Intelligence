"""Explicit retrospective policy comparisons; no fault-onset truth available."""
from datetime import datetime
from bisect import bisect_left
import numpy as np
from .monitor import calibrate

FEATURES=("rms","kurtosis","band_2000_5000","band_5000_10000")

def scores(rows,reference=100,features=FEATURES):
    if len(rows)<=reference or reference<10:raise ValueError("Insufficient reference")
    values=np.asarray([[r[k] for k in features] for r in rows],float)
    if not np.isfinite(values).all():raise ValueError("Nonfinite features")
    center=np.median(values[:reference],axis=0)
    scale=np.maximum(1.4826*np.median(np.abs(values[:reference]-center),axis=0),np.maximum(abs(center)*.02,1e-6))
    return np.maximum(0,(values-center)/scale)

def episodes(times,states,gap_limit):
    result=[];start=None;previous=None
    for i,(t,state) in enumerate(zip(times,states)):
        if start is not None and (state!="alert" or (t-previous).total_seconds()>gap_limit):
            result.append((start,i-1));start=None
        if state=="alert" and start is None:start=i
        previous=t
    if start is not None:result.append((start,len(times)-1))
    return result

def apply(rows,score,reference,threshold,persistence):
    times=[datetime.fromisoformat(r["timestamp"]) for r in rows]
    if any(a>=b for a,b in zip(times,times[1:])):raise ValueError("Nonmonotonic time")
    gap=3*float(np.median([(b-a).total_seconds() for a,b in zip(times[:reference-1],times[1:reference])]))
    streak=0;states=[]
    for i,s in enumerate(score):
        if i and (times[i]-times[i-1]).total_seconds()>gap:streak=0
        if i<reference:streak=0;state="reference"
        else:
            streak=streak+1 if s>=threshold else 0
            state="alert" if streak>=persistence else "watch" if streak else "normal"
        states.append(state)
    ep=episodes(times,states,gap)
    first=ep[0][0] if ep else None
    return {"alert_snapshots":states.count("alert"),"episodes":len(ep),"first_alert":rows[first]["timestamp"] if first is not None else None,
            "hours_before_endpoint":(times[-1]-times[first]).total_seconds()/3600 if first is not None else None,
            "post_reference_alert_fraction":states.count("alert")/(len(rows)-reference),
            "max_episode_snapshots":max((b-a+1 for a,b in ep),default=0)}

def sensitivity(rows,reference=100):
    components=scores(rows,reference)
    candidates=[]
    for method,score in (("rms_only",components[:,0]),("four_feature_max",components.max(axis=1))):
        for threshold in (4,6,8,12):
            for persistence in (1,3,6):
                candidates.append({"method":method,"threshold":threshold,"persistence":persistence,**apply(rows,score,reference,threshold,persistence)})
    default=next(r for r in candidates if r["method"]=="four_feature_max" and r["threshold"]==6 and r["persistence"]==3)
    oracle=calibrate(rows,reference)
    assert default["alert_snapshots"]==sum(r["state"]=="alert" for r in oracle["rows"])
    return {"reference_count":reference,"default":default,"policies":candidates}

def elapsed_forecast(rows,hours=1.,tolerance_minutes=10,window=12):
    """Targets at or after elapsed horizon, within tolerance. No future features."""
    ts=[(datetime.fromisoformat(r["timestamp"])-datetime.fromisoformat(rows[0]["timestamp"])).total_seconds() for r in rows]
    if any(a>=b for a,b in zip(ts,ts[1:])):raise ValueError("Nonmonotonic time")
    x=np.array([r["rms"] for r in rows]);cut=int(.7*len(rows));errors={"persistence":[],"local_trend":[]};lead=[];skipped=0
    for i in range(window-1,len(rows)):
        wanted=ts[i]+hours*3600
        if wanted<ts[cut]:continue
        j=bisect_left(ts,wanted,i+1)
        if j==len(ts) or ts[j]-wanted>tolerance_minutes*60:skipped+=1;continue
        t=(np.array(ts[i-window+1:i+1])-ts[i])/3600
        v=x[i-window+1:i+1]; slope=np.dot(t-t.mean(),v-v.mean())/np.sum((t-t.mean())**2)
        pred=max(0,float(v.mean()+slope*(hours-t.mean())))
        errors["persistence"].append(float(x[i]-x[j]));errors["local_trend"].append(float(pred-x[j]));lead.append((ts[j]-ts[i])/60)
    def metrics(v):
        a=np.array(v)
        return {"mae":float(abs(a).mean()),"rmse":float(np.sqrt(np.mean(a*a)))} if len(a) else None
    return {"requested_hours":hours,"tolerance_minutes":tolerance_minutes,"test_origins":len(lead),"unmatched_origins":skipped,
            "actual_lead_minutes":{"min":min(lead),"median":float(np.median(lead)),"max":max(lead)} if lead else None,
            **{k:metrics(v) for k,v in errors.items()}}
