"""Voice, engines, tyres, hits, music -> mix.wav"""
import sys,subprocess,numpy as np,soundfile as sf
from scipy.ndimage import maximum_filter1d,uniform_filter1d
sys.path.insert(0,'/home/user/pixel.art.mechanics');from pkc_audio import sfx
SR=48000;D=10.;n=int(D*SR);tr=np.zeros(n+SR*4);bed=np.zeros_like(tr);rng=np.random.default_rng(5)
def put(t,x,to=None,fade=.02):
    to=tr if to is None else to;x=np.array(x,float);k=min(len(x),int(fade*SR));x[-k:]*=np.linspace(1,0,k);i=int(max(0,t)*SR);x=x[:len(to)-i];to[i:i+len(x)]+=x
def nz(d,lo,hi,db,env):x=sfx.band(rng.standard_normal(int(d*SR)),lo,hi);return sfx.norm(x*env(np.linspace(0,1,len(x))),db)
for a,b,f in ((0,2.7,[(0,225),(2.7,272)]),(2.7,4.45,[(0,230),(.25,270),(1.75,305)]),(4.45,6.15,[(0,255),(.8,225),(1.7,262)]),(6.15,8.1,[(0,230),(.25,270),(1.95,308)]),(8.1,10,[(0,200),(1.9,225)])):
    put(a,sfx.norm(sfx.engine(f,b-a,db=-10)+.5*sfx.engine([(q,v*1.31) for q,v in f],b-a,db=-10),-14),bed,.05)
put(0,sfx.impact(1.0,db=-6))
for c in (2.7,4.45,6.15,8.1):put(c-.12,sfx.whoosh(.32,True,-9));put(c,sfx.impact(.7,f0=95,f1=40,db=-7))
for a,d,db in((.2,.8,-22),(3.2,1.1,-18),(4.9,.9,-21),(6.7,1.2,-17),(8.5,.9,-22)):put(a,sfx.screech(d,db),fade=.1)
for a in (2.95,6.35):put(a,nz(1.3,90,1400,-13,lambda u:np.minimum(1,u*12)*(1-u)**.5))
put(7.55,sfx.impact(.6,f0=150,f1=50,db=-4));put(7.55,sfx.shimmer(.5,-12))
for k,a in enumerate((8.72,9.0,9.28)):put(a,sfx.pop(-9))
put(0,nz(D,900,11000,-27,lambda u:1+0*u),bed,.05)
v,_=sf.read('voice.wav');v=np.tanh(v[:n]/np.abs(v).max()*1.7)/1.05
raw=subprocess.run(['ffmpeg','-v','error','-ss','60','-t',str(D),'-i','/mnt/project-files/formation-lap/source/apex_corner_sprint.mp3','-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True).stdout;m=np.frombuffer(raw,np.float32).reshape(-1,2)[:n];m=m/np.abs(m).max()
du=np.clip(uniform_filter1d(maximum_filter1d(np.abs(v),4800),4800)/.25,0,1)
x=v[:,None]*.95+(tr[:n]*.48*(1-.4*du)+bed[:n]*.40*(1-.5*du))[:,None]+m*(.36*(1-.5*du))[:,None];k=int(.03*SR);x[-k:]*=np.linspace(1,0,k)[:,None]
sf.write('pre.wav',x/max(1,np.abs(x).max()/.98),SR);subprocess.run(['ffmpeg','-v','error','-y','-i','pre.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000','mix.wav'],check=True)
