from datetime import datetime,timedelta
import numpy as np
import pytest
from asset_intelligence.policies import sensitivity,elapsed_forecast,episodes,apply

def fixture(n=180):
    return [{"timestamp":(datetime(2004,1,1)+timedelta(minutes=10*i)).isoformat(),
             "rms":1.+i*.01,"kurtosis":3.,"band_2000_5000":.2,"band_5000_10000":.2} for i in range(n)]

def test_sensitivity_grid():
    r=sensitivity(fixture(),40)
    assert len(r["policies"])==24
    assert r["default"]["method"]=="four_feature_max"
    assert r["default"]["threshold"]==6

def test_episode_gap():
    t=[datetime(2004,1,1)+timedelta(minutes=i) for i in (0,1,100,101,102)]
    assert episodes(t,["alert","alert","alert","alert","normal"],60*3)==[(0,1),(2,3)]

def test_elapsed_linear():
    r=elapsed_forecast(fixture())
    assert r["test_origins"]>0
    assert r["local_trend"]["mae"]<1e-10
    assert r["persistence"]["mae"]==pytest.approx(.06)
    assert r["actual_lead_minutes"]=={"min":60,"median":60.,"max":60}

def test_missing_targets_not_fabricated():
    r=fixture()
    r=[{**x,"timestamp":(datetime(2004,1,1)+timedelta(hours=3*i)).isoformat()} for i,x in enumerate(r)]
    out=elapsed_forecast(r)
    assert out["test_origins"]==0 and out["persistence"] is None
