import numpy as np
import pytest
from asset_intelligence.regime import decompose

def fixture(kind):
    a=np.ones((50,4))
    if kind=="common":a[20:]*=4
    if kind=="individual":a[20:,0]*=4
    return [[{"rms":float(v)} for v in row] for row in a]

def test_shared_change():
    d=decompose(fixture("common"),20)
    assert np.all(d["shared_score"][20:]>6)
    assert np.all(d["relative_score"][20:]==0)

def test_single_channel_change():
    d=decompose(fixture("individual"),20)
    assert np.all(d["relative_score"][20:,0]>6)
    assert np.all(d["shared_score"][20:]==0)
    assert np.all(d["relative_score"][20:,1:]==0)

def test_prefix_invariant_after_reference():
    a=fixture("individual");b=[list(r) for r in a]
    b[-1]=[{"rms":90}]*4
    assert np.array_equal(decompose(a,20)["relative_score"][:-1],decompose(b,20)["relative_score"][:-1])

def test_no_silent_bad_input():
    a=fixture("common");a[-1][0]={"rms":float("nan")}
    with pytest.raises(ValueError):decompose(a,20)
