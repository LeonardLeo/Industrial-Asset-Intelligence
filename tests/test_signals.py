import numpy as np
import pytest
from asset_intelligence.signals import analyse
from asset_intelligence.monitor import calibrate,forecast
from asset_intelligence.ims import parse_snapshot
from datetime import datetime,timedelta

def test_known_frequency_and_power():
    t=np.arange(20480)/20000
    x=2*np.sin(2*np.pi*1250*t)
    r=analyse(x)
    assert r["rms"]==pytest.approx(2/np.sqrt(2),rel=.001)
    assert r["dominant_hz"]==pytest.approx(1250,abs=10)
    assert r["kurtosis"]==pytest.approx(1.5,rel=.001)
    assert r["band_500_2000"]>.99

def test_impulse_preserved():
    x=np.zeros(4096);x[111]=10
    r=analyse(x,include_trace=True)
    assert max(v[1] for v in r["trace"])==10
    assert r["kurtosis"]>1000

@pytest.mark.parametrize("x",[np.zeros(20),np.full(2048,np.nan),np.ones((2048,2)),np.full(2048,1e20)])
def test_invalid(x):
    with pytest.raises(ValueError):analyse(x)

def test_constant():
    r=analyse(np.zeros(2048))
    assert r["rms"]==0 and r["crest"]==0 and r["dominant_hz"]==0

def test_parse():
    a=parse_snapshot(b"1 2 3 4\n"*20480)
    assert a.shape==(20480,4)
    assert list(a[0])==[1,2,3,4]
    with pytest.raises(ValueError):parse_snapshot(b"1 2 3\n"*20480)
    with pytest.raises(ValueError):parse_snapshot(b"nan 2 3 4\n"*20480)

def rows(n=100):
    return [{"timestamp":(datetime(2004,1,1)+timedelta(minutes=10*i)).isoformat(),
             "rms":1+i*.01,"kurtosis":3,"band_2000_5000":.1,"band_5000_10000":.1} for i in range(n)]

def test_causal_calibration():
    a=rows()
    b=[dict(x) for x in a];b[-1]["rms"]=1000
    assert calibrate(a,20)["rows"][:-1]==calibrate(b,20)["rows"][:-1]

def test_persistence():
    a=rows(40)
    for r in a:r["rms"]=1
    for r in a[25:]:r["rms"]=2
    out=calibrate(a,20)["rows"]
    assert [r["state"] for r in out[24:29]]==["normal","watch","watch","alert","alert"]

def test_forecast_linear():
    r=forecast(rows())
    assert r["local_trend"]["mae"]<1e-10
    assert r["persistence"]["mae"]==pytest.approx(.06)
    assert r["first_target_index"]>=70

def test_bad_order():
    with pytest.raises(ValueError):calibrate(rows()[::-1],20)
