from datetime import datetime,timedelta
import pytest
from asset_intelligence.uncertainty import evaluate,quantile,pairs

def fixture(n=600):
    return [{"timestamp":(datetime(2004,1,1)+timedelta(minutes=10*i)).isoformat(),"rms":1.+.125*i} for i in range(n)]

def test_quantile_finite_sample():
    assert quantile(list(range(100)),.9)==90
    with pytest.raises(ValueError):quantile([0]*20,.999)

def test_constant_trend_coverage():
    r=evaluate(fixture())
    assert r["test_count"]==234 and r["calibration_count"]==234
    for level in r["levels"]:
        for k in ("fixed","rolling"):
            assert level[k]["overall"]["coverage"]==1.0
            assert sum(x["count"] for x in level[k]["chronological_thirds"])==234

def test_future_shock_cannot_change_earlier_coverage():
    a=fixture();b=[dict(x) for x in a]
    b[-30:]=[{**r,"rms":10.} for r in b[-30:]]
    x=evaluate(a);y=evaluate(b)
    for p,q in zip(x["levels"],y["levels"]):
        for k in ("fixed","rolling"):
            assert p[k]["chronological_thirds"][:2]==q[k]["chronological_thirds"][:2]

def test_missing_target():
    a=fixture()
    a[50]["timestamp"]=(datetime(2004,1,1)+timedelta(minutes=501)).isoformat()
    assert all(j>i for i,j,_,_ in pairs(a))
