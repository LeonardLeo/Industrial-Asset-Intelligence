import sqlite3,json
import pytest
from asset_intelligence.cache import fingerprint,validate_inventory,read_trace,MAX_TRACE_BYTES

def fixture(tmp_path):
    p=tmp_path/"traces.sqlite"
    v={"trace":[[-1,1]]*256,"spectrum":[[i,0.1] for i in range(1025)],"envelope_spectrum":[[i,0.1] for i in range(205)]}
    with sqlite3.connect(p) as db:
        db.execute("CREATE TABLE traces(stamp TEXT,channel INTEGER,payload TEXT,PRIMARY KEY(stamp,channel))")
        db.execute("INSERT INTO traces VALUES (?,?,?)",("a",0,json.dumps(v)))
        db.execute("INSERT INTO traces VALUES (?,?,?)",("b",0,json.dumps(v)))
    return p,[{"monitor":{"rows":[{"timestamp":"a"},{"timestamp":"b"}]}}]

def test_same_count_wrong_key(tmp_path):
    p,a=fixture(tmp_path);validate_inventory(p,a);h=fingerprint(p)
    with sqlite3.connect(p) as db:db.execute("UPDATE traces SET stamp='c' WHERE stamp='b'")
    assert fingerprint(p)!=h
    with pytest.raises(ValueError,match="key inventory"):validate_inventory(p,a)

def test_trace_payload(tmp_path):
    p,a=fixture(tmp_path)
    assert len(read_trace(p,"a",0)["spectrum"])==1025
    with sqlite3.connect(p) as db:db.execute("UPDATE traces SET payload=? WHERE stamp='a'",("x"*(MAX_TRACE_BYTES+1),))
    with pytest.raises(ValueError,match="oversized"):read_trace(p,"a",0)
    with pytest.raises(ValueError,match="Missing"):read_trace(p,"missing",0)

def test_nonfinite_and_wrong_shape(tmp_path):
    p,a=fixture(tmp_path)
    with sqlite3.connect(p) as db:db.execute("UPDATE traces SET payload='{}'")
    with pytest.raises(ValueError,match="shape"):read_trace(p,"a",0)
