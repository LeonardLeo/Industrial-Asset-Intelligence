import json
from pathlib import Path
from asset_intelligence.ims import ARCHIVE_SHA
def test_frozen_baseline():
    d=json.loads((Path(__file__).parents[1]/"asset_intelligence/web/research-results.json").read_text())
    a=d["aggregate"]
    assert a["source"]["sha256"]==ARCHIVE_SHA
    assert a["inventory"]["test2_snapshots"]==984
    assert [x["alert_snapshots"] for x in a["assets"]]==[440,95,77,200]
    assert len(d["source_commit"])==40
