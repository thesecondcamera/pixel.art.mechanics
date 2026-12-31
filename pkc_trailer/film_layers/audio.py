"""Sound: voice, engine, one sound per layer, music -> mix.wav"""
import json,sys,subprocess,numpy as np,soundfile as sf
from scipy.signal import resample_poly
from scipy.ndimage import maximum_filter1d,uniform_filter1d
sys.path.insert(0,'/home/user/pixel.art.mechanics');from pkc_audio import sfx
SR=48000;C=json.load(open('clock.json'));D=C['duration'];T={x['id']:x['t'] for x in C['lines']};n=int(D*SR);tr=np.zeros(n+SR*4);bed=np.zeros_like(tr);rng=np.random.default_rng(3)
def put(t,x,to=None,fade=.02):
    to=tr if to is None else to;x=np.array(x,float);k=min(len(x),int(fade*SR));x[-k:]*=np.linspace(1,0,k);i=int(max(0,t)*SR);x=x[:len(to)-i];to[i:i+len(x)]+=x
def nz(d,lo,hi,db,env=lambda u:1+0*u):x=sfx.band(rng.standard_normal(int(d*SR)),lo,hi);return sfx.norm(x*env(np.linspace(0,1,len(x))),db)
def eng(a,b,f,db):put(a,sfx.norm(sfx.engine(f,b-a,db=-10)+.5*sfx.engine([(q,v*1.31) for q,v in f],b-a,db=-10),db),bed,.06)
for a,b,f,db in ((0,2.08,[(0,215),(1.0,250),(1.2,285),(2.08,300)],-13),(2.08,4.12,[(0,205),(2.04,265)],-15),(8.08,10.67,[(0,150),(2.6,240)],-21),(10.67,13.47,[(0,235),(1.15,265),(1.35,95),(2.3,90),(2.6,240),(2.8,260)],-16),(13.48,17.4,[(0,215),(3.9,280)],-18),(17.4,20.79,[(0,205),(3.4,270)],-18),(20.79,23.03,[(0,240),(2.24,285)],-17),(23.04,25.6,[(0,255),(1.4,290),(2.56,205)],-15),(25.6,D,[(0,205),(1.4,240),(1.6,285),(3.6,300),(D-25.6,215)],-13)):eng(a,b,f,db)
for a,d,db in ((0,.9,-18),(2.1,.8,-20),(10.75,1.1,-20),(12.95,.5,-19),(17.45,.8,-23),(23.9,1.2,-17),(25.65,.9,-20),(29.4,.85,-19)):put(a,sfx.screech(d,db),fade=.1)
for a in (1.05,26.7):put(a,sfx.impact(.6,f0=150,f1=50,db=-4));put(a,sfx.shimmer(.5,-12))
for a,b in ((1.1,1.1),(27.0,2.3)):put(a,nz(b,90,1400,-13,lambda u:np.minimum(1,u*12)*(1-u)**.5))
[put(c-.10,sfx.whoosh(.28,True,-12)) for c in (2.08,5.5,10.67,13.477,17.402,20.793,23.036,25.6)]
put(0,sfx.impact(1.0,db=-5));put(5.5,sfx.whoosh(.5,True,-9));put(6.5,sfx.whoosh(.45,False,-9))
[put(T['a2b']+.05*k,sfx.key(-11)) for k in range(19)];put(3.93,sfx.tap(-4))
# the lazy game: a beep, a toy motor
put(4.08,sfx.beep(523,.10,-8));put(4.19,sfx.beep(392,.22,-8));u=np.arange(int(3.9*SR))/SR;put(4.12,sfx.norm(np.sign(np.sin(2*np.pi*(62+3*np.sin(u*9))*u)),-27),bed,.1)
put(T['a3c'],sfx.riser(1.25,-11))
W=[(4.10,.42,0),(8.2,.75,0),(9.36,.7,1),(10.98,.55,2),(11.87,.75,2),(15.38,.85,3),(17.74,.85,4),(21.2,.7,5),(23.48,.8,6)]
for t,d,k in W:put(t-.06,sfx.whoosh(d*.9,True,-8));put(t,sfx.impact(.9,f0=88+5*k,f1=34,db=-5));put(t+.05,sfx.shimmer(1.0,-17))
[put(8.15+.045*k,sfx.tap(-15)) for k in range(22)];put(9.45,sfx.thump(.4,-7))
for k,q in enumerate(('b2c','b2d','b2e')):put(T[q],sfx.pop(-9) if k<2 else sfx.norm(sum(np.sin(2*np.pi*g*sfx.tt(.6))*np.exp(-sfx.tt(.6)*7) for g in(1180,1870,2960)),-11))
put(14.36,sfx.fall(.6,-9));put(14.9,sfx.thump(.5,-3));t0=15.38;[put(t0+.10*k+.02*rng.random(),sfx.key(-7)) for k in range(12)]
h=np.arange(int(9.5*SR))/SR;put(15.5,sfx.norm(sum(np.sin(2*np.pi*g*h) for g in(100,200.5,301))*np.minimum(1,h*2),-31),bed,.5)
put(17.9,nz(1.0,300,2500,-16,lambda u:np.sin(np.pi*u)**2))
put(21.36,nz(D-21.36,900,11000,-20,lambda u:np.minimum(1,u*14)),bed,.1)
g=T['b5c']+.12;put(g,nz(.14,1500,12000,-6,lambda u:np.exp(-u*7)));put(g+.03,nz(2.0,25,230,-2,lambda u:np.exp(-u*3)*(1+.6*np.sin(u*41))))
def cheer(d,db):x=sum(sfx.band(rng.standard_normal(int(d*SR)),a,b)*(1+.5*np.sin(np.arange(int(d*SR))/SR*w)) for a,b,w in((500,900,17),(900,1500,23),(1500,2600,31)));u=np.linspace(0,1,len(x));return sfx.norm(x*np.minimum(1,u*8)*(1-u)**.6,db)
put(23.7,cheer(3.2,-15),fade=.3);put(T['b6d']+.05,nz(.8,150,900,-14,lambda u:np.sin(np.pi*u)**2));put(T['b6e'],sfx.riser(.6,-12));put(25.6,sfx.impact(1.2,db=-3));put(28.35,sfx.thump(.3,-7))
v,r=sf.read('/home/user/w/voice.wav');v=resample_poly(v,2,1);v=np.pad(v,(0,max(0,n-len(v))))[:n];v=np.tanh(v/np.abs(v).max()*1.7)/1.05
raw=subprocess.run(['ffmpeg','-v','error','-ss','60','-t',str(D),'-i','/mnt/project-files/formation-lap/source/apex_corner_sprint.mp3','-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True).stdout;m=np.frombuffer(raw,np.float32).reshape(-1,2);m=np.pad(m,((0,max(0,n-len(m))),(0,0)))[:n];m=m/np.abs(m).max()
du=np.clip(uniform_filter1d(maximum_filter1d(np.abs(v),4800),4800)/.25,0,1);q=np.ones(n);s=lambda a:int(a*SR);q[s(4.08):s(8.05)]=0;q[s(14.5):s(15.4)]=.15;q[s(25.6):]=1.35;q=uniform_filter1d(q,2400)
x=v[:,None]*.95+(tr[:n]*.48*(1-.4*du)+bed[:n]*.40*(1-.5*du))[:,None]+m*(.34*(1-.5*du)*q)[:,None];k=s(.05);x[-k:]*=np.linspace(1,0,k)[:,None]
sf.write('pre.wav',x/max(1,np.abs(x).max()/.98),SR);subprocess.run(['ffmpeg','-v','error','-y','-i','pre.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000','mix.wav'],check=True);print('ok',D)
