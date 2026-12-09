import pandas as pd
from asset_intelligence.xplora_audit import verify,FIELDS

def test_overlapping_series_and_gaps():
    records=[]
    for group in ("A","B"):
        for i in (0,1,2,6,7,8):
            records.append({"timestamp":pd.Timestamp("2004-01-01")+pd.Timedelta(minutes=10*i),"series":group,**{k:float(i+1) for k in FIELDS}})
    out=verify(pd.DataFrame(records))
    assert out["groups_analysed"]==2
    assert all(g["long_gaps"]==1 and g["independent_oracle_match"] for g in out["groups"])
    assert all({x["lag"]:x["paired_rows"] for x in g["rms_lags"]}=={1:4,6:3} for g in out["groups"])
