import numpy as np
from asset_intelligence.topology_study import topology,PH,selected

def test_scale_invariance():
    t=np.arange(4096);x=np.sin(t*.13)+.15*np.cos(t*.31)
    a=topology(x);b=topology(3*x+2)
    assert list(a)==list(PH)
    assert np.allclose(list(a.values()),list(b.values()),atol=1e-5)
    assert a["h1_max"]>0

def test_constant():
    assert all(v==0 for v in topology(np.ones(4096)).values())

def test_selection_reproducible():
    a=selected("2004-02-12T10:32:39")
    assert a==selected("2004-02-12T10:32:39")
