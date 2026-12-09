"""Deterministic simulated vibration for software verification, not empirical results."""
from datetime import datetime,timedelta,timezone
import json
from pathlib import Path
import numpy as np
from .signals import analyse
from .monitor import calibrate,forecast

FS=20000
def build():
    rng=np.random.default_rng(20261209)
    t=np.arange(4096)/FS
    assets=[]
    for channel in range(1,5):
        rows=[];traces={}
        for i in range(180):
            # One injected degradation trajectory; three comparison channels.
            severity=max(0,(i-90)/90) if channel==1 else 0
            x=.18*np.sin(2*np.pi*500*t)+.045*rng.normal(size=len(t))
            x+=severity*.45*np.sin(2*np.pi*3500*t)*(1+.6*np.sin(2*np.pi*90*t))
            features=analyse(x,FS,True)
            traces[str(i)]={"trace":features.pop("trace"),"spectrum":features.pop("spectrum"),"envelope_spectrum":features.pop("envelope_spectrum")}
            stamp=(datetime(2026,1,1,tzinfo=timezone.utc)+timedelta(minutes=10*i)).isoformat()
            rows.append({"timestamp":stamp,**features})
        monitor=calibrate(rows,40)
        assets.append({"id":f"CH-{channel:02}","label":f"Channel {channel}","monitor":monitor,"forecast":forecast(rows),"traces":traces})
    return {"schema":2,"mode":"synthetic","title":"Simulated bearing rig","sample_rate_hz":FS,"sample_count":4096,
            "units":"arbitrary amplitude","description":"Generated signal with injected degradation in channel 1; not real machine measurements.",
            "assets":assets}

def main():
    p=Path("runs/demo.json");p.parent.mkdir(exist_ok=True)
    data=build();p.write_text(json.dumps(data,allow_nan=False,separators=(",",":")))
    print(json.dumps({"mode":data["mode"],"channels":len(data["assets"]),"snapshots":len(data["assets"][0]["monitor"]["rows"]),
        "alert_counts":{a["id"]:sum(r["state"]=="alert" for r in a["monitor"]["rows"]) for a in data["assets"]}}))
if __name__=="__main__":main()
