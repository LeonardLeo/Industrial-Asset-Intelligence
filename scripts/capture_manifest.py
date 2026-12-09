import hashlib,json,os,shutil,struct
from pathlib import Path
dest=Path("docs/screenshots");dest.mkdir(parents=True,exist_ok=True)
captures=[]
for name in ("condition-replay.png","mobile.png","research-record.png","research-mobile.png","policy-lab.png","policy-mobile.png"):
    src=Path("runs/screenshots")/name
    data=src.read_bytes()
    assert data[:8]==b"\x89PNG\r\n\x1a\n"
    w,h=struct.unpack(">II",data[16:24])
    shutil.copyfile(src,dest/name)
    captures.append({"path":name,"sha256":hashlib.sha256(data).hexdigest(),"width":w,"height":h})
(dest/"manifest.json").write_text(json.dumps({"source_commit":os.environ["GITHUB_SHA"],"workflow_run":os.environ["GITHUB_RUN_ID"],"mode":"synthetic","captures":captures},indent=2)+"\n")
