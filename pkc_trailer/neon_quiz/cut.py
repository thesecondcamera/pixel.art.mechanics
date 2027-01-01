"""Voice on the clock -> voice.wav, clock.json"""
import json,subprocess,numpy as np,soundfile as sf
D='/home/user/pixel.art.mechanics/cache/vo_gemini/Orus/fl_neon_s_bend/';SR=48000;tr=np.zeros(SR*10);C={}
for k,t,m in(('q1',.04,1.55),('q2',1.58,1.0),('a',2.80,1.35),('b',4.55,1.4),('c',6.22,1.65),('d',8.25,1.45)):
    x,sr=sf.read(D+k+'.wav');i=np.flatnonzero(np.abs(x)>.012*np.abs(x).max()/.5);x=x[max(0,i[0]-240):i[-1]+600];x=x*.16/np.sqrt(np.mean(x**2));sf.write('/tmp/x.wav',x,sr)
    q=max(1.04,len(x)/sr/m);subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/x.wav','-af',f'atempo={q:.3f}','-ar',str(SR),'/tmp/y.wav'],check=True);y,_=sf.read('/tmp/y.wav');j=int(t*SR);tr[j:j+len(y)]+=y;C[k]=[t,round(t+len(y)/SR,2)];print(k,C[k],round(q,2))
sf.write('voice.wav',tr,SR);json.dump(C,open('clock.json','w'))
