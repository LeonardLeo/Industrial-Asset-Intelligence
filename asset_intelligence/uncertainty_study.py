import json
from tempfile import TemporaryDirectory
from pathlib import Path
from .ims import acquire,read_archive,ARCHIVE_SHA
from .uncertainty import evaluate

def main():
    with TemporaryDirectory() as tmp:
        root=Path(tmp);path=root/"ims.zip";source=acquire(path)
        rows,inventory=read_archive(path,root,run=2)
    stamps=sorted(rows)
    result={"source_sha256":ARCHIVE_SHA,"inventory":inventory,
            "channels":[{"channel":j+1,**evaluate([{"timestamp":t,**rows[t][j]} for t in stamps])} for j in range(4)],
            "scope":"Test 2 only. Three nominal coverage levels predeclared; fixed vs causal rolling residual intervals around persistence. Dependent time series, no formal coverage guarantee, no physical failure or RUL inference."}
    p=Path("runs/uncertainty-study.json");p.parent.mkdir(exist_ok=True);p.write_text(json.dumps(result,indent=2,allow_nan=False));print(json.dumps(result,indent=2))
if __name__=="__main__":main()
