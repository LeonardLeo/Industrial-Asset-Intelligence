"""Chronological residual intervals for persistence forecasts.

Empirical coverage, not a distribution-free guarantee under temporal dependence.
"""
from bisect import bisect_left
from datetime import datetime
from math import ceil
import numpy as np

def quantile(residuals,level):
    if not 0<level<1:raise ValueError("Invalid target coverage")
    v=np.sort(np.asarray(residuals,float))
    if len(v)<20 or not np.isfinite(v).all() or (v<0).any():raise ValueError("Invalid calibration residuals")
    k=ceil((len(v)+1)*level)
    if k>len(v):raise ValueError("Insufficient residuals for requested coverage")
    return float(v[k-1])

def pairs(rows):
    t=np.array([(datetime.fromisoformat(r["timestamp"])-datetime.fromisoformat(rows[0]["timestamp"])).total_seconds() for r in rows])
    y=np.array([r["rms"] for r in rows],float)
    if not np.all(np.diff(t)>0) or not np.isfinite(y).all() or (y<0).any():raise ValueError("Invalid chronological signal")
    out=[]
    for i in range(len(y)):
        j=bisect_left(t,t[i]+3600,i+1)
        if j<len(y) and t[j]-t[i]-3600<=600:
            out.append((i,j,float(y[i]),float(y[j])))
    return out

def evaluate(rows,levels=(.8,.9,.95),window=100):
    n=len(rows);cut=int(.6*n);start=int(.2*n)
    if window<20 or n<150:raise ValueError("Insufficient observations")
    examples=pairs(rows)
    calibration=[p for p in examples if p[0]>=start and p[1]<cut]
    test=[p for p in examples if p[0]>=cut]
    if len(calibration)<window or len(test)<30:raise ValueError("Insufficient matched origins")
    # The final 40% of origins are held out. Rolling intervals update only after
    # the actual target observation arrives, never using an unresolved forecast.
    fixed_errors=[abs(y-p) for _,_,p,y in calibration]
    errors=fixed_errors.copy()
    fixed_quantiles={level:quantile(fixed_errors,level) for level in levels}
    matured=sorted(test,key=lambda e:e[1]);cursor=0
    out={level:{method:[] for method in ("fixed","rolling")} for level in levels}
    for i,j,p,y in test:
        while cursor<len(matured) and matured[cursor][1]<=i:
            _,_,pred,actual=matured[cursor]
            errors.append(abs(actual-pred));cursor+=1
        for level in levels:
            for method,q in (("fixed",fixed_quantiles[level]),("rolling",quantile(errors[-window:],level))):
                lo=max(0,p-q);hi=p+q
                out[level][method].append((i,j,abs(y-p)<=q,hi-lo))
    def summarise(v):
        return {"count":len(v),"coverage":float(np.mean([x[2] for x in v])),"mean_width":float(np.mean([x[3] for x in v]))} if v else None
    results=[]
    for level,methods in out.items():
        result={"nominal_coverage":level}
        for method,v in methods.items():
            # Equal-sized chronological origin groups expose deterioration late in the run.
            result[method]={"overall":summarise(v),"chronological_thirds":[summarise([v[i] for i in ids]) for ids in np.array_split(np.arange(len(v)),3)]}
        results.append(result)
    return {"calibration_count":len(calibration),"test_count":len(test),"calibration_origin_start":start,"test_origin_start":cut,"rolling_window":window,"levels":results,
            "scope":"Persistence centre, one-hour target within ten-minute tolerance. Fixed residual interval versus last 100 matured residuals. Test observations may update rolling calibration only when their target is available. Nonnegative lower bound. Coverage is empirical, not a guarantee."}
