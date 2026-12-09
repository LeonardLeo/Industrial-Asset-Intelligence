"""Local trace-cache integrity checks. Not a cryptographic authentication system."""
from contextlib import closing
import hashlib
import json
import math
import sqlite3

MAX_TRACE_BYTES=512*1024
MAX_CACHE_BYTES=512*1024*1024

def fingerprint(path):
    h=hashlib.sha256();size=0
    with path.open("rb") as stream:
        while chunk:=stream.read(1024*1024):
            size+=len(chunk)
            if size>MAX_CACHE_BYTES:raise ValueError("Trace cache exceeds size limit")
            h.update(chunk)
    return h.hexdigest()

def open_readonly(path):
    return sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)

def validate_inventory(path,assets):
    expected={(r["timestamp"],j) for j,a in enumerate(assets) for r in a["monitor"]["rows"]}
    if len(expected)!=sum(len(a["monitor"]["rows"]) for a in assets):raise ValueError("Duplicate replay metadata keys")
    with closing(open_readonly(path)) as db:
        actual=set(db.execute("SELECT stamp,channel FROM traces LIMIT ?",(len(expected)+1,)))
        if actual!=expected:raise ValueError("Trace cache key inventory mismatch")

def read_trace(path,stamp,channel):
    with closing(open_readonly(path)) as db:
        row=db.execute("SELECT CASE WHEN length(payload)<=? THEN payload ELSE NULL END FROM traces WHERE stamp=? AND channel=?",(MAX_TRACE_BYTES,stamp,channel)).fetchone()
    if row is None or row[0] is None:raise ValueError("Missing or oversized trace payload")
    obj=json.loads(row[0])
    if not isinstance(obj,dict):raise ValueError("Invalid trace payload")
    for key,count in (("trace",256),("spectrum",1025),("envelope_spectrum",205)):
        v=obj.get(key)
        if not isinstance(v,list) or len(v)!=count:raise ValueError("Invalid trace shape")
        if any(not isinstance(p,list) or len(p)!=2 or any(type(x) not in (int,float) or not math.isfinite(x) for x in p) for p in v):raise ValueError("Invalid trace value")
    if any(a>b for a,b in obj["trace"]):raise ValueError("Inverted envelope bounds")
    for key in ("spectrum","envelope_spectrum"):
        if any(f<0 or p<0 for f,p in obj[key]) or any(a[0]>=b[0] for a,b in zip(obj[key],obj[key][1:])):raise ValueError("Invalid PSD values")
    return obj
