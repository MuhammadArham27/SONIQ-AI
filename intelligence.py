"""Local audio descriptors and catalogue matching. No external audio is fetched."""
import numpy as np, wave, io, re
from collections import Counter

def decode(source):
    try:
        with wave.open(io.BytesIO(source) if isinstance(source,bytes) else str(source),'rb') as w:
            sr=w.getframerate(); channels=w.getnchannels(); width=w.getsampwidth(); x=w.readframes(min(w.getnframes(),sr*90))
        if width!=2: raise ValueError('Non-16-bit PCM')
        y=np.frombuffer(x,dtype='<i2').astype(float).reshape(-1,channels).mean(axis=1)/32768
    except Exception:
        import librosa
        y,sr=librosa.load(io.BytesIO(source) if isinstance(source,bytes) else str(source),sr=22050,mono=True,duration=90)
    if len(y)<sr//2:raise ValueError('Audio must be at least half a second')
    return y,sr

def features(source):
    y,sr=decode(source); y=np.interp(np.arange(int(len(y)*11025/sr))*sr/11025,np.arange(len(y)),y); sr=11025
    n=2048; hop=1024; frames=np.array([y[i:i+n] for i in range(0,len(y)-n+1,hop)])
    if not len(frames):raise ValueError('Audio too short')
    spec=np.abs(np.fft.rfft(frames*np.hanning(n),axis=1)); freq=np.fft.rfftfreq(n,1/sr); rms=np.sqrt(np.mean(frames**2,axis=1)); weights=spec.sum(axis=1)+1e-8
    # Normalized log-band spectrum sequence, used for bounded local clip matching.
    bounds=np.geomspace(65,5000,25); bands=np.stack([spec[:,(freq>=a)&(freq<b)].sum(axis=1) for a,b in zip(bounds,bounds[1:])],axis=1); bands=np.log1p(bands); bands/=np.linalg.norm(bands,axis=1,keepdims=True)+1e-8
    pitchbins=np.where((freq>=100)&(freq<=1500))[0]; pitch=freq[pitchbins[np.argmax(spec[:,pitchbins],axis=1)]]; midi=np.rint(69+12*np.log2(pitch/440)); notes=[]
    for p,level in zip(midi,rms):
        if level>.008 and (not notes or notes[-1]!=p):notes.append(float(p))
    # Onset autocorrelation provides approximate tempo, not a professional beat tracker.
    onset=np.maximum(0,np.diff(rms,prepend=rms[0])); ac=np.correlate(onset-onset.mean(),onset-onset.mean(),'full')[len(onset)-1:]; lo=max(1,int(60*sr/hop/200)); hi=min(len(ac),int(60*sr/hop/45)+1); bpm=60*sr/hop/(lo+int(np.argmax(ac[lo:hi]))) if hi>lo and np.max(ac[lo:hi])>0 else None
    return {'vector':[float(rms.mean()),float((spec@freq/weights).mean()/5500),float(np.mean(np.abs(np.diff(np.signbit(frames),axis=1)))),*bands.mean(axis=0).tolist()],'fingerprint':bands.round(4).tolist(),'notes':notes,'tempo':round(bpm,1) if bpm else None,'duration':round(len(y)/sr,2)}

def cosine(a,b):
    a,b=np.asarray(a),np.asarray(b);return float(np.dot(a,b)/(np.linalg.norm(a)*np.linalg.norm(b)+1e-9))

def clip_score(a,b):
    a,b=np.asarray(a),np.asarray(b)
    if len(a)>len(b):a,b=b,a
    if len(a)<5:return 0
    return float(max(np.mean(np.sum(a*b[i:i+len(a)],axis=1)) for i in range(len(b)-len(a)+1)))

def hum_score(a,b):
    a,b=np.diff(a),np.diff(b)
    if len(a)>len(b):a,b=b,a
    if len(a)<3:return 0
    return float(max(np.mean(np.exp(-np.abs(a-b[i:i+len(a)])/2)) for i in range(len(b)-len(a)+1)))

def text_similarity(a,b):
    a,b=Counter(re.findall(r'\w+',a.casefold())),Counter(re.findall(r'\w+',b.casefold()));keys=set(a)|set(b)
    return cosine([a[k] for k in keys],[b[k] for k in keys]) if keys else 0
