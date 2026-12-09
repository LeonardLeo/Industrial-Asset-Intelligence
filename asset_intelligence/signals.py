"""Physical signal summaries; no fault type or engineering safety inference."""
import numpy as np
from scipy.signal import welch, hilbert

BANDS=((0,500),(500,2000),(2000,5000),(5000,10000))
FEATURES=("rms","std","peak","crest","kurtosis","dominant_hz","spectral_centroid_hz","envelope_rms",*(f"band_{lo}_{hi}" for lo,hi in BANDS))

def analyse(x,fs=20000,include_trace=False):
    x=np.asarray(x,dtype=np.float64)
    if x.ndim!=1 or not 1024<=len(x)<=65536 or not np.isfinite(x).all() or fs!=20000 or not np.isfinite(fs):
        raise ValueError("Expected a finite, bounded one-dimensional signal and supported sampling frequency")
    if np.max(np.abs(x))>1e8:raise ValueError("Signal magnitude exceeds numerical bound")
    centered=x-x.mean()
    rms=float(np.sqrt(np.mean(x*x)))
    std=float(np.sqrt(np.mean(centered**2)))
    peak=float(np.max(np.abs(centered)))
    freq,psd=welch(centered,fs=fs,nperseg=2048 if len(x)>=2048 else 1024,detrend=False)
    total=float(np.sum(psd))
    envelope=np.abs(hilbert(centered))
    result={"rms":rms,"std":std,"peak":peak,"crest":peak/std if std else 0.,
            "kurtosis":float(np.mean((centered/std)**4)) if std else 0.,
            "dominant_hz":float(freq[1+np.argmax(psd[1:])]) if total else 0.,
            "spectral_centroid_hz":float(np.dot(freq,psd)/total) if total else 0.,
            "envelope_rms":float(np.std(envelope))}
    for lo,hi in BANDS:
        mask=(freq>=lo)&((freq<=hi) if hi==10000 else (freq<hi))
        result[f"band_{lo}_{hi}"]=float(psd[mask].sum()/total) if total else 0.
    if include_trace:
        # Min/max envelope preserves narrow impulses rather than stride sampling.
        blocks=np.array_split(x, min(256,len(x)))
        result["trace"]=[[float(v.min()),float(v.max())] for v in blocks]
        result["spectrum"]=[[float(f),float(p)] for f,p in zip(freq,psd)]
        ef,ep=welch(envelope-envelope.mean(),fs=fs,nperseg=2048,detrend=False)
        result["envelope_spectrum"]=[[float(f),float(p)] for f,p in zip(ef,ep) if f<=2000]
    return result
