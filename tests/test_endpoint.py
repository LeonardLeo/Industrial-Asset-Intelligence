from datetime import datetime,timedelta
import pytest
from asset_intelligence.endpoint_study import compare,DOCUMENTED_END

def test_interval_sensitivity_and_prefix():
    start=datetime.fromisoformat(DOCUMENTED_END)-timedelta(minutes=10*4447)
    rows={}
    for i in range(6324):
        rows[(start+timedelta(minutes=10*i)).isoformat()]=[{"rms":1. if j!=2 or i<4500 else 3.,"kurtosis":3.,"band_2000_5000":.2,"band_5000_10000":.2} for j in range(4)]
    d=compare(rows)
    assert d["additional_snapshots"]==1876
    assert d["intervals"][0]["channels"][2]["absolute_four_feature"]["first_alert"] is None
    assert d["intervals"][1]["channels"][2]["absolute_four_feature"]["first_alert"] is not None
    assert d["intervals"][0]["channels"][2]["final_reference_ratio"]==1.
    assert d["intervals"][1]["channels"][2]["final_reference_ratio"]==3.

def test_missing_inventory():
    with pytest.raises(ValueError):compare({})
