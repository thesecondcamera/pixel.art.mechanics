"""python audio.py a|b|c -> mix.wav in the film's folder: voice, engines, hits, music"""
import sys,os,subprocess,numpy as np,soundfile as sf
from scipy.ndimage import maximum_filter1d,uniform_filter1d
from reels import R,V
sys.path.insert(0,'/home/user/pixel.art.mechanics');from pkc_audio import sfx
k0=sys.argv[1];q=R[k0];os.chdir(q['dir']);SR=48000;D=q['end'];n=int(D*SR);tr=np.zeros(n+SR*4);bed=np.zeros_like(tr);rng=np.random.default_rng(5);v=np.zeros(n+SR*4)
def put(t,x,to=None,fade=.02):
    to=tr if to is None else to;x=np.array(x,float);k=min(len(x),int(fade*SR));x[-k:]*=np.linspace(1,0,k);i=int(max(0,t)*SR);x=x[:len(to)-i];to[i:i+len(x)]+=x
def nz(d,lo,hi,db,env=lambda u:1+0*u):x=sfx.band(rng.standard_normal(int(d*SR)),lo,hi);return sfx.norm(x*env(np.linspace(0,1,len(x))),db)
def eng(a,b,f,db,m=1):put(a,sfx.norm(sum(sfx.engine([(p,w*(1+.13*k*(-1)**k)) for p,w in f],b-a,db=-10) for k in range(m)),db),bed,.08)
def crash(t,db):
    put(t,sfx.impact(.7,f0=150+60*rng.random(),f1=45,db=db));put(t,nz(.35,900,7000,db-7,lambda u:np.exp(-u*7)));g=sfx.tt(.5);put(t+.02,sfx.norm(sum(np.sin(2*np.pi*h*g) for h in rng.uniform(700,3300,4))*np.exp(-g*11),db-9))
for f,a,b,t,tp in q['voice']:
    x,sr=sf.read(V+f+'.wav');x=x[int(a*sr):int(b*sr)];i=np.flatnonzero(np.abs(x)>.02*np.abs(x).max());x=x[max(0,i[0]-240):i[-1]+900];m=int(.008*sr);x[:m]*=np.linspace(0,1,m);x[-m:]*=np.linspace(1,0,m);x*=.16/np.sqrt(np.mean(x**2));sf.write('/tmp/x%s.wav'%k0,x,sr)
    subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/x%s.wav'%k0,'-af',f'atempo={tp}','-ar',str(SR),'/tmp/y%s.wav'%k0],check=True);y,_=sf.read('/tmp/y%s.wav'%k0);j=int(t*SR);v[j:j+len(y)]+=y;print(f,t,round(t+len(y)/SR,2))
put(0,sfx.impact(.9,db=-8))
for c in q['cuts']:put(c-.12,sfx.whoosh(.32,True,-11))
if k0=='a':
    eng(0,2.15,[(0,215),(1,265),(2.15,230)],-14,2);eng(2.15,3.85,[(0,240),(.8,300),(1.7,210)],-14,2);eng(3.85,5.35,[(0,300),(.7,190),(1.5,260)],-15,2);eng(5.35,D,[(0,225),(1.85,215)],-16,2)
    for a,d,db in((.5,.7,-21),(1.4,.6,-21),(3.0,.8,-16),(3.95,1.4,-13),(6.2,.7,-22)):put(a,sfx.screech(d,db),fade=.1)
    crash(2.98,-4);crash(3.95,-5);put(0,nz(D,900,11000,-29),bed,.05)
if k0=='b':
    put(.0,nz(1.72,250,2600,-15,lambda u:.15+u**2));put(.5,sfx.fall(1.2,-15));crash(1.72,-1);put(1.74,sfx.impact(1.2,f0=80,f1=30,db=-4));put(2.06,sfx.thump(.4,-7));put(2.24,sfx.thump(.3,-13));put(2.55,sfx.shimmer(.9,-14))
    put(0,nz(D,180,900,-32),bed,.1);put(3.75,nz(D-3.75,30,140,-10,lambda u:.25+.75*u),bed,.03);eng(3.75,D,[(0,130),(2.85,280)],-12,7);put(5.5,sfx.riser(1.1,-12),fade=.02)
if k0=='c':
    eng(0,2.5,[(0,220),(2.5,270)],-15,6);put(0,nz(D,180,900,-31),bed,.1)
    for t in np.arange(.3,2.4,.3):put(t,sfx.fall(.7,-21))
    for t in np.arange(2.5,4.4,.13):crash(t+rng.random()*.08,-14+6*rng.random())
    eng(4.5,5.47,[(0,150),(.97,330)],-14);crash(5.45,-2);put(5.55,sfx.fall(1.3,-8));put(6.35,nz(.65,300,2500,-15,lambda u:u**2))
v=v[:n];v=np.tanh(v/np.abs(v).max()*1.7)/1.05
raw=subprocess.run(['ffmpeg','-v','error','-ss',str(q['music']),'-t',str(D),'-i','/mnt/project-files/formation-lap/source/apex_corner_sprint.mp3','-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True).stdout;m=np.frombuffer(raw,np.float32).reshape(-1,2)[:n];m=m/np.abs(m).max()
du=np.clip(uniform_filter1d(maximum_filter1d(np.abs(v),4800),4800)/.25,0,1)
x=v[:,None]*.95+(tr[:n]*.46*(1-.4*du)+bed[:n]*.40*(1-.5*du))[:,None]+m*(.33*(1-.5*du))[:,None];k=int(.03*SR);x[-k:]*=np.linspace(1,0,k)[:,None]
sf.write('pre.wav',x/max(1,np.abs(x).max()/.98),SR);subprocess.run(['ffmpeg','-v','error','-y','-i','pre.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000','mix.wav'],check=True)
