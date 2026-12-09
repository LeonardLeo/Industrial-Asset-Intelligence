"""Prepare a local-only, source-locked IMS Test 2 historical replay.

No raw signals or derived per-snapshot rows are uploaded. SQLite holds only
display envelopes and power spectral density; the original archive is temporary.
"""
import argparse
import hashlib
import json
import sqlite3
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory,mkdtemp
from contextlib import closing
from .ims import acquire,read_archive,ARCHIVE_SHA,MAX_ARCHIVE,FS,study
from .monitor import calibrate,forecast
from .policies import elapsed_forecast
from .cache import fingerprint

def verify_archive(path):
    h=hashlib.sha256();size=0
    with path.open("rb") as stream:
        while chunk:=stream.read(1024*1024):
            size+=len(chunk)
            if size>MAX_ARCHIVE:raise ValueError("Archive exceeds limit")
            h.update(chunk)
    if h.hexdigest()!=ARCHIVE_SHA:raise ValueError("Unexpected archive digest")
    return {"sha256":ARCHIVE_SHA,"bytes":size,"url":"https://data.nasa.gov/docs/legacy/IMS.zip"}

def prepare(destination,archive=None):
    dest=Path(destination).resolve()
    project=Path(__file__).resolve().parents[1]
    # Only the project's explicitly ignored runs directory (or an external directory).
    if dest.is_relative_to(project) and not dest.is_relative_to(project/"runs"):raise ValueError("Use runs/ or a directory outside the repository")
    if dest.exists():raise ValueError("Destination already exists; choose a new replay directory")
    dest.parent.mkdir(parents=True,exist_ok=True)
    temp=Path(mkdtemp(prefix=".ims-replay-",dir=dest.parent))
    try:
        with TemporaryDirectory() as work:
            root=Path(work)
            if archive is None:
                path=root/"ims.zip";source=acquire(path)
            else:
                path=Path(archive);source=verify_archive(path)
            with closing(sqlite3.connect(temp/"traces.sqlite")) as db, db:
                db.execute("CREATE TABLE traces (stamp TEXT NOT NULL, channel INTEGER NOT NULL, payload TEXT NOT NULL, PRIMARY KEY(stamp,channel)) WITHOUT ROWID")
                def sink(stamp,channel,trace,spectrum,envelope_spectrum):
                    payload=json.dumps({"trace":[[float(f"{v:.7g}") for v in p] for p in trace],
                                        "spectrum":[[float(f"{v:.7g}") for v in p] for p in spectrum],
                                        "envelope_spectrum":[[float(f"{v:.7g}") for v in p] for p in envelope_spectrum]},allow_nan=False,separators=(",",":"))
                    db.execute("INSERT INTO traces VALUES (?,?,?)",(stamp,channel,payload))
                rows,inventory=read_archive(path,root,run=2,trace_sink=sink)
                count=db.execute("SELECT count(*) FROM traces").fetchone()[0]
                if count!=984*4:raise ValueError("Incomplete trace cache")
            stamps=sorted(rows);assets=[]
            for j in range(4):
                series=[{"timestamp":t,**rows[t][j]} for t in stamps]
                assets.append({"id":f"CH-{j+1:02}","label":f"Channel {j+1}","monitor":calibrate(series,100),
                               "forecast":forecast(series),"elapsed_forecast":elapsed_forecast(series)})
            data={"schema":2,"mode":"ims_local","title":"IMS Test 2 · historical bearing rig","source":source,
                  "sample_rate_hz":FS,"sample_count":20480,"units":"recorded amplitude (unit not confirmed)",
                  "description":"Public IMS experimental vibration data, processed locally. Nominal sampling rate; actual timestamp gaps retained.",
                  "assets":assets,"trace_count":count,"trace_sha256":fingerprint(temp/"traces.sqlite")}
            encoded=json.dumps(data,allow_nan=False,separators=(",",":")).encode()
            (temp/"replay.json").write_bytes(encoded)
            (temp/"replay.sha256").write_text(hashlib.sha256(encoded).hexdigest()+"\n")
            summary=study(source,rows,inventory)
            (temp/"summary.json").write_text(json.dumps(summary,allow_nan=False,indent=2))
        if dest.exists():raise ValueError("Destination appeared during preparation")
        temp.rename(dest)
    finally:
        if temp.exists():shutil.rmtree(temp)
    return {"mode":"ims_local","snapshots":len(stamps),"channels":4,"cached_traces":count,
            "archive_sha256":source["sha256"],"first":stamps[0],"last":stamps[-1]}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--confirm-source-terms",action="store_true",required=True,help="Confirm local processing is permitted under source terms")
    p.add_argument("--archive",type=Path,help="Optional already-downloaded, digest-verified IMS.zip")
    p.add_argument("--destination",type=Path,default=Path("runs/ims-replay"))
    a=p.parse_args()
    print(json.dumps(prepare(a.destination,a.archive),indent=2))
if __name__=="__main__":main()
