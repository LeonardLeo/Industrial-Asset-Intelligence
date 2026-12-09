import json
import pytest
from asset_intelligence.demo import build
from asset_intelligence.server import create_app

def test_regime_endpoint(tmp_path):
    p=tmp_path/"demo.json";p.write_text(json.dumps(build(),separators=(",",":")))
    c=create_app(p).test_client()
    before=c.get("/api/regime/39").json
    assert before=={"state":"reference","index":39,"shared":None,"relative":None}
    after=c.get("/api/regime/179").json
    assert after["state"]=="calibrated" and len(after["relative"])==4
    assert after["relative"][0]>max(after["relative"][1:])
    assert c.get("/api/regime/180").status_code==404

def test_unaligned_channel_rejected(tmp_path):
    d=build();d["assets"][1]["monitor"]["rows"][0]["timestamp"]="2000-01-01T00:00:00+00:00"
    p=tmp_path/"demo.json";p.write_text(json.dumps(d,separators=(",",":")))
    with pytest.raises(ValueError,match="Unaligned timestamps"):create_app(p)
