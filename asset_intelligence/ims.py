"""Acquire the official IMS archive and analyse test 2 without bulk extraction.

No source signals are published. Nested archives are copied to bounded temporary
files only; member paths are never used as destination paths.
"""
import hashlib
import json
import re
import time
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import Request,urlopen
import numpy as np
from .signals import analyse
from .monitor import calibrate,forecast

URL="https://phm-datasets.s3.amazonaws.com/NASA/4.+Bearings.zip"
SOURCES=(URL,"https://data.nasa.gov/docs/legacy/IMS.zip")
MAX_ARCHIVE=3*1024**3
MAX_EXPANDED=12*1024**3
MAX_MEMBER=8*1024**2
TIMESTAMP=re.compile(r"^\d{4}\.\d{2}\.\d{2}\.\d{2}\.\d{2}\.\d{2}$")
NESTED=(".zip",".rar",".7z",".tar",".gz")
FS=20000
ARCHIVE_SHA="6cb42c263b0281c725abf99f4b9fcf49915c949f31dbd2333877dc2e06ce9ec2"
RUN_CHANNELS={1:8,2:4,3:4}
RUN_NAMES={1:r"1st[_ -]?test|test[_ -]?1",2:r"2nd[_ -]?test|test[_ -]?2",3:r"3rd[_ -]?test|4th[_ -]?test|test[_ -]?3"}

def parse_snapshot(raw,channels=4):
    if channels not in (4,8):raise ValueError("Unsupported channel count")
    if len(raw)>MAX_MEMBER:raise ValueError("Snapshot exceeds limit")
    text=raw.decode("ascii")
    lines=text.splitlines()
    if len(lines)!=20480:raise ValueError("Unexpected sample count")
    if any(len(line.split())!=channels for line in lines):raise ValueError("Unexpected channel count")
    a=np.loadtxt(lines,dtype=np.float64)
    if a.shape!=(20480,channels) or not np.isfinite(a).all():raise ValueError("Invalid snapshot")
    return a

def acquire(path):
    failures=[]
    if path.exists():raise ValueError("Download destination already exists")
    for url in (SOURCES[0],SOURCES[1],SOURCES[1],SOURCES[1]):
        h=hashlib.sha256();size=0
        try:
            with urlopen(Request(url,headers={"User-Agent":"Industrial Asset Intelligence research"}),timeout=60) as r, path.open("xb") as dest:
                while chunk:=r.read(1024*1024):
                    size+=len(chunk)
                    if size>MAX_ARCHIVE:raise ValueError("Archive exceeds download budget")
                    h.update(chunk);dest.write(chunk)
            with path.open("rb") as src:
                if src.read(4)!=b"PK\x03\x04":raise ValueError("Response is not ZIP")
            if h.hexdigest()!=ARCHIVE_SHA:raise ValueError("Archive digest differs from verified source")
            return {"url":url,"bytes":size,"sha256":h.hexdigest(),"previous_attempts":failures}
        except (OSError,ValueError) as e:
            failures.append({"url":url,"error":type(e).__name__,"http_status":getattr(e,"code",None)})
            path.unlink(missing_ok=True)
            if url==SOURCES[1]:time.sleep(2)
    raise RuntimeError("No official archive acquired: "+json.dumps(failures))

def is_test2(path):
    return bool(re.search(r"(?:^|[/\\])(?:2nd[_ -]?test|test[_ -]?2)(?:[/\\.]|$)",path,re.I))

def run_matches(path,run):
    return bool(re.search(r"(?:^|/)(?:"+RUN_NAMES[run]+r")(?:[/.]|$)",path,re.I))

def read_archive(path,workspace,run=2,trace_sink=None,snapshot_sink=None):
    channels=RUN_CHANNELS[run]
    import libarchive
    rows={};inventory={"members":0,"expanded_declared_bytes":0,"nested_archives":0,"test2_snapshots":0,"sidecars":0,"nested_formats":[]}
    def walk(archive,ancestry="",depth=0):
        if depth>3:raise ValueError("Archive depth exceeded")
        with libarchive.file_reader(str(archive)) as entries:
            for entry in entries:
                inventory["members"]+=1
                if inventory["members"]>30000:raise ValueError("Member budget exceeded")
                if not entry.isfile:continue
                name=entry.pathname.replace("\\","/")
                context=ancestry+"/"+name
                if "__MACOSX" in name.split("/") or name.rsplit("/",1)[-1].startswith("._"):
                    inventory["sidecars"]+=1;continue
                size=entry.size
                if size is None or size<0:raise ValueError("Unknown member size")
                inventory["expanded_declared_bytes"]+=size
                if inventory["expanded_declared_bytes"]>MAX_EXPANDED:raise ValueError("Expansion budget exceeded")
                basename=name.rsplit("/",1)[-1]
                if name.lower().endswith(NESTED):
                    # Skip other named runs; descend generic containers.
                    if any(run_matches(context,k) for k in RUN_NAMES if k!=run):continue
                    inventory["nested_archives"]+=1
                    target=workspace/f"nested-{inventory['nested_archives']}"
                    n=0
                    with target.open("xb") as dest:
                        for block in entry.get_blocks():
                            n+=len(block)
                            if n>MAX_ARCHIVE:raise ValueError("Nested archive exceeds budget")
                            dest.write(block)
                    with target.open("rb") as stream:magic=stream.read(8)
                    fmt="zip" if magic.startswith(b"PK") else "7z" if magic.startswith(b"7z\xbc\xaf\x27\x1c") else "rar" if magic.startswith(b"Rar!\x1a\x07") else "gzip" if magic.startswith(b"\x1f\x8b") else "other"
                    inventory["nested_formats"].append({"format":fmt,"bytes":n})
                    print(json.dumps({"nested_member":basename,"format":fmt,"bytes":n}),flush=True)
                    try:walk(target,context,depth+1)
                    finally:target.unlink(missing_ok=True)
                elif run_matches(context,run) and TIMESTAMP.fullmatch(basename):
                    if size>MAX_MEMBER:raise ValueError("Snapshot exceeds limit")
                    raw=bytearray()
                    for block in entry.get_blocks():
                        raw.extend(block)
                        if len(raw)>MAX_MEMBER:raise ValueError("Snapshot exceeds read limit")
                    stamp=datetime.strptime(basename,"%Y.%m.%d.%H.%M.%S").isoformat()
                    if stamp in rows:raise ValueError("Duplicate snapshot timestamp")
                    a=parse_snapshot(bytes(raw),channels)
                    if snapshot_sink is not None:snapshot_sink(stamp,a)
                    features=[]
                    for j in range(channels):
                        item=analyse(a[:,j],FS,include_trace=trace_sink is not None)
                        if trace_sink is not None:trace_sink(stamp,j,item.pop("trace"),item.pop("spectrum"),item.pop("envelope_spectrum"))
                        features.append(item)
                    rows[stamp]=features
                    inventory["test2_snapshots"]+=1
    walk(path)
    expected={1:2156,2:984}
    if run in expected and len(rows)!=expected[run]:raise ValueError(f"Run {run}: expected {expected[run]} snapshots, found {len(rows)}")
    if run==3 and len(rows)!=6324:raise ValueError(f"Run 3 archive inventory outside documented investigation bounds: {len(rows)}")
    inventory["run"]=run
    inventory["snapshots"]=len(rows)
    inventory.pop("test2_snapshots")
    if run==2:inventory["test2_snapshots"]=len(rows)
    return rows,inventory

def study(source,rows,inventory):
    assets=[]
    timestamps=sorted(rows)
    for j in range(4):
        series=[{"timestamp":t,**rows[t][j]} for t in timestamps]
        monitor=calibrate(series,100)
        alerts=[r for r in monitor["rows"] if r["state"]=="alert"]
        assets.append({"channel":j+1,"first_alert":alerts[0]["timestamp"] if alerts else None,
                       "alert_snapshots":len(alerts),"forecast":forecast(series),
                       "initial_median_rms":float(np.median([r["rms"] for r in series[:100]])),
                       "final_median_rms":float(np.median([r["rms"] for r in series[-20:]]))})
    return {"source":source,"inventory":inventory,"run":"IMS test 2","sample_rate_hz_nominal":FS,
            "samples_per_snapshot":20480,"channels":4,"first_timestamp":timestamps[0],"last_timestamp":timestamps[-1],
            "reference_count":100,"threshold":6,"persistence":3,"assets":assets,
            "scope":"Reference interval assumed relatively healthy, not independently labelled. Alerts are screening observations. Final snapshot is not an exact failure time. Forecast horizon is six snapshots, not fixed elapsed time. Single-run descriptive baseline; no cross-machine generalisation."}

def main():
    with TemporaryDirectory() as tmp:
        root=Path(tmp);path=root/"ims.zip";source=acquire(path);print(json.dumps({"acquired":source}),flush=True);rows,inventory=read_archive(path,root)
        result=study(source,rows,inventory)
    out=Path("runs/ims-summary.json");out.parent.mkdir(exist_ok=True);out.write_text(json.dumps(result,indent=2,allow_nan=False));print(json.dumps(result,indent=2))
if __name__=="__main__":main()
