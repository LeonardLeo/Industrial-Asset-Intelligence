"""Loopback-only historical replay. No upload endpoints or machine control."""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path
from flask import Flask,abort,jsonify,request
from .ims import ARCHIVE_SHA
from .maintenance import compare
from .regime import decompose

MAX_METADATA=64*1024*1024

def create_app(path=Path("runs/demo.json"),allow_local_ims=False):
    path=Path(path)
    with path.open("rb") as stream:raw=stream.read(MAX_METADATA+1)
    if len(raw)>MAX_METADATA:raise ValueError("Replay metadata exceeds limit")
    data=json.loads(raw)
    if not isinstance(data,dict):raise ValueError("Invalid replay document")
    if data.get("schema")!=2:raise ValueError("Regenerate the replay with the current software (schema 2)")
    real=data.get("mode")=="ims_local"
    if data.get("mode")!="synthetic" and not (real and allow_local_ims):raise ValueError("Only generated demonstration or explicitly authorised local IMS replay is supported")
    db_path=None
    if real:
        if len(raw)>16*1024*1024:raise ValueError("Real replay metadata exceeds limit")
        if data.get("source",{}).get("sha256")!=ARCHIVE_SHA:raise ValueError("Unexpected source archive")
        expected=(path.parent/"replay.sha256").read_text().strip()
        if hashlib.sha256(raw).hexdigest()!=expected:raise ValueError("Replay metadata integrity mismatch")
        db_path=path.parent/"traces.sqlite"
        if not db_path.is_file() or db_path.is_symlink():raise ValueError("Local trace cache missing or symlinked")
        if len(data["assets"])!=4 or any(len(a["monitor"]["rows"])!=984 for a in data["assets"]):raise ValueError("Unexpected IMS replay inventory")
        with sqlite3.connect(db_path.resolve().as_uri()+"?mode=ro",uri=True) as db:
            if db.execute("SELECT count(*) FROM traces").fetchone()[0]!=3936:raise ValueError("Unexpected trace inventory")
    aligned=[a["monitor"]["rows"] for a in data["assets"]]
    if not aligned or any(len(a)!=len(aligned[0]) for a in aligned):raise ValueError("Unaligned channel inventory")
    if any(any(x["timestamp"]!=y["timestamp"] for x,y in zip(aligned[0],a)) for a in aligned[1:]):raise ValueError("Unaligned timestamps")
    ref=data["assets"][0]["monitor"]["reference_count"]
    regime=decompose(list(zip(*aligned)),ref)
    app=Flask(__name__,static_folder="web",static_url_path="/static")
    @app.before_request
    def guard():
        if request.host.split(":")[0] not in {"localhost","127.0.0.1"}:abort(403)
    @app.after_request
    def security(response):
        response.headers["Content-Security-Policy"]="default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'"
        response.headers["X-Content-Type-Options"]="nosniff"
        response.headers["Cache-Control"]="no-store"
        return response
    @app.get("/")
    def index():return app.send_static_file("index.html")
    @app.get("/research")
    def research():return app.send_static_file("research.html")
    @app.get("/policy")
    def policy_page():return app.send_static_file("policy.html")
    @app.get("/api/policy/<asset>")
    def policy(asset):
        row=next((a for a in data["assets"] if a["id"]==asset),None)
        if row is None:abort(404)
        try:
            result=compare(row["monitor"]["rows"],row["monitor"]["reference_count"],request.args.get("method","four_feature_max"),int(request.args.get("threshold",6)),int(request.args.get("persistence",3)),float(request.args.get("inspection_cost",150)),float(request.args.get("inspection_hours",1)),float(request.args.get("downtime_rate",200)))
        except (ValueError,TypeError,OverflowError):abort(400)
        return jsonify({"mode":data["mode"],"asset":asset,**result})
    @app.get("/api/regime/<int:index>")
    def regime_at(index):
        if not 0<=index<len(aligned[0]):abort(404)
        if index<ref:return jsonify({"state":"reference","index":index,"shared":None,"relative":None})
        return jsonify({"state":"calibrated","index":index,"shared":float(regime["shared_score"][index]),"relative":[float(x) for x in regime["relative_score"][index]]})
    @app.get("/api/replay")
    def replay():return jsonify({**data,"assets":[{k:v for k,v in a.items() if k!="traces"} for a in data["assets"]]})
    @app.get("/api/trace/<asset>/<int:index>")
    def trace(asset,index):
        found=next(((j,a) for j,a in enumerate(data["assets"]) if a["id"]==asset),None)
        if found is None:abort(404)
        j,row=found
        if not 0<=index<len(row["monitor"]["rows"]):abort(404)
        if real:
            with sqlite3.connect(db_path.resolve().as_uri()+"?mode=ro",uri=True) as db:
                result=db.execute("SELECT payload FROM traces WHERE stamp=? AND channel=?",(row["monitor"]["rows"][index]["timestamp"],j)).fetchone()
            if result is None:abort(404)
            return jsonify(json.loads(result[0]))
        return jsonify(row["traces"][str(index)])
    return app

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--local-ims",type=Path,help="Explicitly enable a locally prepared IMS replay directory")
    args=p.parse_args()
    path=args.local_ims/"replay.json" if args.local_ims else Path("runs/demo.json")
    create_app(path,allow_local_ims=args.local_ims is not None).run(host="127.0.0.1",port=8000,debug=False)
