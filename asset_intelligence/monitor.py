"""Causal reference fit, persistent alerts, and chronological forecasting."""
from datetime import datetime
import numpy as np

def calibrate(rows,reference_count=100,threshold=6.,persistence=3):
    if type(reference_count) is not int or reference_count<10 or len(rows)<=reference_count:
        raise ValueError("Insufficient independent reference observations")
    if type(persistence) is not int or not 1<=persistence<=20 or not 0<threshold<=100:
        raise ValueError("Invalid alert policy")
    times=[datetime.fromisoformat(r["timestamp"]) for r in rows]
    if any(a>=b for a,b in zip(times,times[1:])):raise ValueError("Timestamps must strictly increase")
    values=np.array([[r["rms"],r["kurtosis"],r["band_2000_5000"],r["band_5000_10000"]] for r in rows],float)
    if not np.isfinite(values).all():raise ValueError("Invalid feature values")
    ref=values[:reference_count]
    center=np.median(ref,axis=0)
    mad=1.4826*np.median(np.abs(ref-center),axis=0)
    # Floors prevent a constant reference feature dominating arbitrary tiny changes.
    scale=np.maximum(mad,np.maximum(np.abs(center)*.02,1e-6))
    scores=np.maximum(0.,(values-center)/scale).max(axis=1)
    out=[];streak=0
    gaps=[(b-a).total_seconds() for a,b in zip(times[:reference_count-1],times[1:reference_count])]
    gap_limit=3*float(np.median(gaps))
    for i,(r,score) in enumerate(zip(rows,scores)):
        if i and (times[i]-times[i-1]).total_seconds()>gap_limit:streak=0
        if i<reference_count:status="reference";streak=0
        else:
            streak=streak+1 if score>=threshold else 0
            status="alert" if streak>=persistence else "watch" if streak else "normal"
        out.append({**r,"score":float(score),"state":status})
    return {"reference_count":reference_count,"threshold":threshold,"persistence":persistence,
            "reference_median":center.tolist(),"reference_scale":scale.tolist(),"gap_reset_seconds":gap_limit,"rows":out}

def forecast(rows,horizon=6,window=12):
    if type(horizon) is not int or type(window) is not int or horizon<1 or window<3 or len(rows)<window+horizon+20:
        raise ValueError("Insufficient forecasting observations")
    values=np.array([r["rms"] for r in rows],float)
    # The final 30% target positions are held out. Each prediction only sees past values.
    split=int(len(values)*.7)
    start=max(window-1,split-horizon)
    actual=[];persist=[];trend=[]
    x=np.arange(window,dtype=float)
    for i in range(start,len(values)-horizon):
        y=values[i-window+1:i+1]
        slope=np.dot(x-x.mean(),y-y.mean())/np.sum((x-x.mean())**2)
        actual.append(values[i+horizon]);persist.append(values[i])
        trend.append(max(0.,float(y.mean()+slope*(window-1+horizon-x.mean()))))
    a=np.array(actual)
    def metrics(p):
        e=np.asarray(p)-a
        return {"mae":float(np.abs(e).mean()),"rmse":float(np.sqrt(np.mean(e*e)))}
    return {"horizon_snapshots":horizon,"window":window,"test_targets":len(a),"first_target_index":start+horizon,
            "persistence":metrics(persist),"local_trend":metrics(trend)}
