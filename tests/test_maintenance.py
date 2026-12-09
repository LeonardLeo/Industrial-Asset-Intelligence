import pytest
from datetime import datetime,timedelta
from asset_intelligence.maintenance import workload,compare

def rows():
    return [{"timestamp":(datetime(2004,1,1)+timedelta(minutes=10*i)).isoformat(),"rms":1 if i<20 else 3,
             "kurtosis":3.,"band_2000_5000":.2,"band_5000_10000":.2} for i in range(40)]

def test_workload_uses_episodes_not_snapshots():
    assert workload({"episodes":3,"alert_snapshots":300},150,2,100)=={"inspections":3,"inspection_hours":6,"direct_cost":450,"downtime_cost":600,"total_cost":1050}

def test_grid_and_default():
    d=compare(rows(),20,"rms_only",8,3,150,1,200)
    assert len(d["policies"])==24
    assert d["selected"]["episodes"]==1
    assert d["selected"]["alert_snapshots"]==18
    assert d["selected"]["total_cost"]==350

@pytest.mark.parametrize("cost",[-1,float("nan"),float("inf"),1000001,True])
def test_invalid_cost(cost):
    with pytest.raises(ValueError):workload({"episodes":1},cost,1,1)

def test_zero_cost():
    assert workload({"episodes":3},0,0,0)["total_cost"]==0
