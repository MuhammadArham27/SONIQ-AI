"""Generate original instrumental demo loops, no third-party audio."""
import wave, math
from pathlib import Path
import numpy as np
TRACKS=[('Moonlit Signals','Soniq Studio','Ambient','Instrumental','relaxed','sleep',65),('Neon Circuit','Soniq Studio','Electronic','Instrumental','energetic','gym',132),('Paper Lanterns','Soniq Studio','Acoustic','Instrumental','happy','travel',104),('Quiet Orbit','Soniq Studio','Ambient','Instrumental','relaxed','study',78),('Blue Horizon','Soniq Studio','Lo-fi','Instrumental','sad','study',82),('Golden Hour','Soniq Studio','Pop','Instrumental','happy','travel',112),('Velvet Sky','Soniq Studio','Jazz','Instrumental','romantic','relax',90),('Midnight Run','Soniq Studio','Electronic','Instrumental','energetic','gym',144),('Rain on Glass','Soniq Studio','Lo-fi','Instrumental','relaxed','study',72),('First Light','Soniq Studio','Acoustic','Instrumental','happy','morning',98),('Faraway','Soniq Studio','Classical','Instrumental','sad','relax',70),('Afterglow','Soniq Studio','Jazz','Instrumental','romantic','evening',86),('Pixel Rush','Soniq Studio','Electronic','Instrumental','energetic','gaming',128),('Soft Landing','Soniq Studio','Ambient','Instrumental','relaxed','sleep',60),('Festival Lights','Soniq Studio','Pop','Instrumental','happy','party',120),('Cloud Atlas','Soniq Studio','Classical','Instrumental','relaxed','study',76)]
def generate(folder):
    folder=Path(folder); folder.mkdir(parents=True,exist_ok=True)
    for i,(_,_,_,_,mood,_,bpm) in enumerate(TRACKS,1):
        p=folder/f'{i}.wav'
        if p.exists():continue
        sr=22050; beat=60/bpm; n=int(sr*beat*24); t=np.arange(n)/sr; a=np.zeros(n); rng=np.random.default_rng(i); root=48+(i*5)%12; scale=[0,2,3,5,7,8,10] if mood=='sad' else [0,2,4,5,7,9,11]
        for k in range(24):
            start=int(k*beat*sr); end=min(n,start+int(beat*sr)); x=np.arange(end-start)/sr; f=440*2**((root+12+scale[(k*3+i+k//4)%7]-69)/12); env=np.minimum(x/.035,1)*np.exp(-x/(beat*.5)); a[start:end]+=.24*env*(np.sin(2*np.pi*f*x)+.2*np.sin(4*np.pi*f*x)); bass=440*2**((root+scale[(k//4)%7]-69)/12); a[start:end]+=.11*np.sin(2*np.pi*bass*x)*np.minimum(x/.03,1)*np.exp(-x/beat)
            if bpm>=100:a[start:end]+=.10*np.sin(2*np.pi*(65*x-18*x*x))*np.exp(-x*18)+.025*rng.normal(size=len(x))*np.exp(-x*35)
        a*=np.minimum(t/.15,1)*np.minimum((t[-1]-t)/.2,1); a=np.clip(a,-1,1)
        with wave.open(str(p),'wb') as w:w.setparams((1,2,sr,0,'NONE','not compressed'));w.writeframes((a*32767).astype('<i2').tobytes())
if __name__=='__main__':generate(Path(__file__).parent/'demo')
