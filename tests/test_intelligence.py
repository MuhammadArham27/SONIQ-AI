import io,wave,numpy as np,pytest
from intelligence import decode,features,clip_score,hum_score,cosine,text_similarity

def wav(y,sr=22050,channels=1,width=2):
    f=io.BytesIO()
    with wave.open(f,'wb') as w:w.setparams((channels,width,sr,0,'NONE',''));w.writeframes(y.tobytes())
    return f.getvalue()

def test_decode_and_features(seeded_tracks):
    y,sr=decode(seeded_tracks/'1.wav');assert sr==22050;assert len(y)>sr
    stereo=np.stack([y,y],axis=1);z,_=decode(wav((stereo*32767).astype('<i2'),channels=2));assert np.max(abs(z-y))<.001
    with pytest.raises(ValueError):decode(wav(np.zeros(2000,dtype='<i2')))
    f=features(seeded_tracks/'1.wav');assert {'vector','fingerprint','notes','tempo','duration'}==set(f);assert np.isfinite(f['vector']).all();assert f['duration']<=90
    assert cosine([0,0],[1,2])==0;assert text_similarity('','')==0;assert text_similarity('rain rain','rain')==pytest.approx(1)

def test_tempo_and_match_measurements(seeded_tracks,capfd):
    from seed import TRACKS
    fs=[features(seeded_tracks/f'{i}.wav') for i in range(1,17)];tempo=[];clean=noisy=hum=0;clean_margins=[]
    for i,f in enumerate(fs):
        y,sr=decode(seeded_tracks/f'{i+1}.wav');clip=y[sr*2:sr*6];cf=features(wav((clip*32767).astype('<i2')));scores=[clip_score(cf['fingerprint'],x['fingerprint']) for x in fs];clean+=int(np.argmax(scores)==i);clean_margins.append(scores[i]-max(s for j,s in enumerate(scores) if j!=i));rng=np.random.default_rng(i);noise=rng.normal(size=len(clip));noise*=np.sqrt(np.mean(clip**2)/np.mean(noise**2))/10 # 20 dB SNR
        noisyf=features(wav((np.clip(clip+noise,-1,1)*32767).astype('<i2')));noisy+=int(np.argmax([clip_score(noisyf['fingerprint'],x['fingerprint']) for x in fs])==i)
        notes=np.array(f['notes']);trans=notes+5;hum+=int(np.argmax([hum_score(trans,x['notes']) for x in fs])==i)
        if TRACKS[i][-1] in (60,90,132):tempo.append((TRACKS[i][-1],f['tempo']))
    print(f'BENCHMARK clean top1={clean}/16; 20dB top1={noisy}/16; transposed note top1={hum}/16; min clean margin={min(clean_margins):.4f}; tempos={tempo}')
    # Report benchmark separately even when strict expected performance fails. Half/double ambiguity is not waived.
    from pathlib import Path
    Path(__file__).resolve().parents[1].joinpath('docs','AUDIO_BENCHMARK.txt').write_text(f'Clean top1 {clean}/16\n20 dB SNR top1 {noisy}/16\nTransposed note sequence top1 {hum}/16 (not recorded humming or tempo-shifted audio)\nMinimum clean margin {min(clean_margins):.4f}\nExpected/measured BPM {tempo}\nTolerance: 15 BPM, coarse onset window and synthetic tempo.\n')
    assert clean==16 and all(b is not None and abs(a-b)<=15 for a,b in tempo)

def test_duration_cap_and_unsupported_pcm(monkeypatch):
    import sys
    raw=wav(np.zeros(91*8000,dtype='<i2'),sr=8000);y,sr=decode(raw);assert len(y)==90*sr
    monkeypatch.setitem(sys.modules,'librosa',None)
    with pytest.raises((ImportError,ValueError)):decode(wav(np.zeros(22050,dtype='u1'),width=1))
