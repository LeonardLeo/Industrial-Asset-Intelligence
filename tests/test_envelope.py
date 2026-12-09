import numpy as np
import pytest
from asset_intelligence.signals import analyse

def test_amplitude_modulation():
    t=np.arange(20480)/20000
    x=(1+.5*np.sin(2*np.pi*125*t))*np.sin(2*np.pi*3500*t)
    r=analyse(x,include_trace=True)
    f,p=np.asarray(r["envelope_spectrum"]).T
    assert f[np.argmax(p[1:])+1]==pytest.approx(125,abs=10)
    assert len(f)==205
    assert sum(r[k] for k in ("band_0_500","band_500_2000","band_2000_5000","band_5000_10000"))==pytest.approx(1.)

def test_nominal_rate_contract():
    with pytest.raises(ValueError):analyse(np.ones(4096),40000)
