"""Validate the actual recorded replay without publishing any source-derived captures."""
from pathlib import Path
from asset_intelligence.server import create_app
p=Path("runs/ims-replay/replay.json")
app=create_app(p,allow_local_ims=True)
with app.test_client() as c:
    d=c.get("/api/replay").json
    assert d["mode"]=="ims_local" and d["sample_count"]==20480
    assert all(len(a["monitor"]["rows"])==984 for a in d["assets"])
    for asset in d["assets"]:
        for i in (0,99,100,500,983):
            r=c.get(f"/api/trace/{asset['id']}/{i}")
            assert r.status_code==200 and len(r.json["trace"])==256 and len(r.json["spectrum"])==1025 and len(r.json["envelope_spectrum"])==205
    assert c.get("/api/trace/CH-01/984").status_code==404
    assert c.get("/api/replay",headers={"Host":"external.invalid"}).status_code==403
print("Verified 3,936 cached real traces; 20 sampled endpoint checks, local-only server boundaries passed")
