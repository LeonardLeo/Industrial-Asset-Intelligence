import json
from asset_intelligence.server import create_app
from asset_intelligence.demo import build

def test_policy_api(tmp_path):
    p=tmp_path/"demo.json";p.write_text(json.dumps(build(),separators=(",",":")))
    c=create_app(p).test_client()
    d=c.get("/api/policy/CH-01").json
    assert len(d["policies"])==24
    assert d["mode"]=="synthetic"
    assert c.get("/api/policy/CH-01?threshold=99").status_code==400
    assert c.get("/api/policy/CH-01?inspection_cost=nan").status_code==400
    assert c.get("/api/policy/unknown").status_code==404
