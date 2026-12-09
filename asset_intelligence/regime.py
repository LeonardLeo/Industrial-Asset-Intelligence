"""Separate common movement from channel-relative deviations, without suppressing absolute alerts."""
from datetime import datetime
import numpy as np
from .policies import apply,scores

def decompose(rows,reference=100):
    """Each timestamp must include every channel. No future data after reference fit."""
    if len(rows)<reference+1 or reference<10:raise ValueError("Insufficient reference")
    data=np.array([[v["rms"] for v in row] for row in rows],dtype=float)
    if data.ndim!=2 or data.shape[1]<3 or not np.isfinite(data).all() or (data<0).any():raise ValueError("Invalid synchronized channels")
    baseline=np.maximum(np.median(data[:reference],axis=0),1e-9)
    log=np.log(np.maximum(data,1e-9)/baseline)
    shared=np.median(log,axis=1)
    # Leave the evaluated channel out of its comparator.
    peer=np.column_stack([np.median(np.delete(log,j,axis=1),axis=1) for j in range(data.shape[1])])
    relative=log-peer
    def robust(a):
        med=np.median(a[:reference],axis=0)
        mad=1.4826*np.median(np.abs(a[:reference]-med),axis=0)
        return np.maximum(0,(a-med)/np.maximum(mad,.02))
    return {"shared_score":robust(shared),"relative_score":robust(relative),"log_rms_ratio":log,"shared_log_ratio":shared}

def analyse_regime(stamps,rows,reference=100):
    aligned=[rows[t] for t in stamps]
    d=decompose(aligned,reference)
    time=[{"timestamp":t} for t in stamps]
    shared=apply(time,d["shared_score"],reference,6,3)
    channels=[]
    for j in range(len(aligned[0])):
        series=[{"timestamp":t,**rows[t][j]} for t in stamps]
        absolute=apply(series,scores(series,reference).max(axis=1),reference,6,3)
        relative=apply(time,d["relative_score"][:,j],reference,6,3)
        channels.append({"channel":j+1,"absolute_four_feature":absolute,"relative_rms":relative})
    return {"shared_rms":shared,"channels":channels,
            "scope":"Shared RMS movement and leave-one-channel-out relative RMS screening. Different feature scopes, not a replacement for the absolute policy. Synchronized channels may share transmitted vibration and operating shifts; no fault labels."}
