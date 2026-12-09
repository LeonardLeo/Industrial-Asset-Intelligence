"""Fixed time-delay Vietoris–Rips features from real waveform shape.

The study compares conventional and augmented regression on identical examples.
The topology calculation is independent of BuildML's tabular feature geometry.
"""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
from ripser import ripser
from sklearn.linear_model import Ridge
from .ims import acquire,read_archive,ARCHIVE_SHA
from .ml_forecast import design,fit,evaluate,metrics,LAGS,EXTRA

DIM=3
DELAY=10
POINTS=128
PH=("h0_mean","h0_max","h1_max","h1_second","h1_third","h1_total","h1_count_above_point1")

def topology(x):
    x=np.asarray(x,dtype=float)
    if x.ndim!=1 or len(x)<1024 or not np.isfinite(x).all():raise ValueError("Invalid waveform")
    std=float(x.std())
    if std<1e-12:return dict.fromkeys(PH,0.)
    x=(x-x.mean())/std
    indices=np.linspace(0,len(x)-(DIM-1)*DELAY-1,POINTS,dtype=int)
    points=np.column_stack([x[indices+j*DELAY] for j in range(DIM)])
    dgms=ripser(points,maxdim=1)["dgms"]
    lives=[]
    for d in dgms:
        finite=d[np.isfinite(d).all(axis=1)]
        lives.append(np.sort(finite[:,1]-finite[:,0])[::-1])
    h0,h1=lives
    top=np.pad(h1[:3],(0,max(0,3-len(h1))))
    return dict(zip(PH,[float(h0.mean()) if len(h0) else 0.,float(h0.max()) if len(h0) else 0.,
                        *map(float,top),float(h1.sum()),float((h1>.1).sum())]))

def selected(stamp):
    # Deterministic time-key subsampling independent of amplitude or target.
    return int.from_bytes(hashlib.sha256(stamp.encode()).digest()[:4],"big")%2==0

def compare(rows,topologies):
    frame,part,counts=design(rows)
    indices={k:[i for i in ids if rows[int(frame.iloc[i]["origin"])]["timestamp"] in topologies] for k,ids in part.items()}
    if min(map(len,indices.values()))<30:raise ValueError("Insufficient common sampled origins")
    keep=[i for ids in indices.values() for i in ids]; remap={i:j for j,i in enumerate(keep)}
    subset=frame.iloc[keep].copy().reset_index(drop=True)
    split={k:[remap[i] for i in ids] for k,ids in indices.items()}
    for key in PH:subset[key]=[topologies[rows[int(i)]["timestamp"]][key] for i in subset["origin"]]
    conventional=LAGS+("history_slope","history_duration_hours")+EXTRA
    results={"examples":{k:len(v) for k,v in split.items()},"feature_sets":{},"baselines":{}}
    for k in ("validation","test"):
        d=subset.iloc[split[k]]
        results["baselines"][k]={name:metrics(d.target,d[name]) for name in ("persistence","trend")}
    for label,columns in (("conventional",conventional),("conventional_plus_topology",conventional+PH)):
        session=fit(subset,split,columns,Ridge(alpha=10.))
        results["feature_sets"][label]={"validation":evaluate(session,"validation"),"test":evaluate(session,"test")}
    return results

def main():
    all_topo=[{} for _ in range(4)]
    def sink(stamp,a):
        if selected(stamp):
            for j in range(4):all_topo[j][stamp]=topology(a[:,j])
    with TemporaryDirectory() as tmp:
        root=Path(tmp);path=root/"ims.zip";source=acquire(path)
        rows,inventory=read_archive(path,root,run=2,snapshot_sink=sink)
    stamps=sorted(rows)
    out={"source_sha256":ARCHIVE_SHA,"inventory":inventory,"selected_snapshots":len(all_topo[0]),"embedding_dimension":DIM,
         "delay_samples":DELAY,"points_per_cloud":POINTS,"topology_features":list(PH),
         "channels":[{"channel":j+1,**compare([{"timestamp":t,**rows[t][j]} for t in stamps],all_topo[j])} for j in range(4)],
         "scope":"Fixed within-waveform standardised time-delay clouds, H0/H1 Vietoris–Rips summaries; deterministic timestamp hash subsample. Same purged chronological one-hour targets, fixed Ridge alpha 10, train-only scaling in BuildML. Single run, dependent examples; no clinical or physical fault identification, no RUL claim. No raw waveforms, topology rows or weights exported."}
    p=Path("runs/topology-study.json");p.parent.mkdir(exist_ok=True);p.write_text(json.dumps(out,indent=2,allow_nan=False));print(json.dumps(out,indent=2))
if __name__=="__main__":main()
