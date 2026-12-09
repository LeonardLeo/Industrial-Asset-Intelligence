import json
from asset_intelligence.demo import build
from asset_intelligence.server import create_app
import pytest

def test_replay_boundaries(tmp_path):
    p=tmp_path/"demo.json";p.write_text(json.dumps(build()))
    c=create_app(p).test_client()
    assert c.get("/").status_code==200
    a=c.get("/api/replay").json
    assert len(a["assets"])==4 and "traces" not in a["assets"][0]
    assert len(c.get("/api/trace/CH-01/0").json["trace"])==256
    assert c.get("/api/trace/CH-01/999").status_code==404
    assert c.get("/api/replay",headers={"Host":"evil.test"}).status_code==403
    assert c.post("/api/replay").status_code==405
    p.write_text('{"mode":"real"}')
    with pytest.raises(ValueError):create_app(p)
