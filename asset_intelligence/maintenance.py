"""Retrospective inspection workload model, not a counterfactual failure model."""
from math import isfinite
from .policies import sensitivity

METHODS=("rms_only","four_feature_max")
THRESHOLDS=(4,6,8,12)
PERSISTENCE=(1,3,6)

def workload(policy,inspection_cost,inspection_hours,downtime_rate):
    for value in (inspection_cost,inspection_hours,downtime_rate):
        if type(value) not in (float,int) or not isfinite(value) or value<0 or value>1000000:
            raise ValueError("Invalid scenario assumption")
    n=policy["episodes"]
    return {"inspections":n,"inspection_hours":n*inspection_hours,
            "direct_cost":n*inspection_cost,"downtime_cost":n*inspection_hours*downtime_rate,
            "total_cost":n*(inspection_cost+inspection_hours*downtime_rate)}

def compare(rows,reference,method,threshold,persistence,inspection_cost,inspection_hours,downtime_rate):
    if method not in METHODS or threshold not in THRESHOLDS or persistence not in PERSISTENCE:raise ValueError("Unsupported policy")
    policies=sensitivity(rows,reference)["policies"]
    output=[]
    for p in policies:
        output.append({**p,**workload(p,inspection_cost,inspection_hours,downtime_rate)})
    selected=next(p for p in output if (p["method"],p["threshold"],p["persistence"])==(method,threshold,persistence))
    default=next(p for p in output if (p["method"],p["threshold"],p["persistence"])==("four_feature_max",6,3))
    return {"selected":selected,"default":default,"policies":output,
            "assumptions":{"inspection_cost":inspection_cost,"inspection_hours":inspection_hours,"downtime_rate":downtime_rate},
            "scope":"One hypothetical inspection per distinct alert episode, with additive inspection and downtime charges. No change to the historical signal, no failure avoidance, no intervention efficacy or actual cost evidence. Hours before endpoint is retrospective; not warning time before known damage."}
