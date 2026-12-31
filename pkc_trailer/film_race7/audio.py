"""Sound: voice, engines that grow with the karts, crashes read from the simulation, wind and silence, music -> mix.wav"""
import json,sys,subprocess,numpy as np,soundfile as sf
from scipy.signal import resample_poly
from scipy.ndimage import maximum_filter1d,uniform_filter1d
sys.path.insert(0,'/home/user/pixel.art.mechanics');from pkc_audio import sfx
SR=48000;C=json.load(open('clock.json'));D=C['duration'];T={x['id']:x['t'] for x in C['lines']};n=int(D*SR);tr=np.zeros(n+SR*4);bed=np.zeros_like(tr);rng=np.random.default_rng(7)
def put(t,x,to=None,fade=.02):
    to=tr if to is None else to;x=np.array(x,float);k=min(len(x),int(fade*SR));x[-k:]*=np.linspace(1,0,k);i=int(max(0,t)*SR);x=x[:len(to)-i];to[i:i+len(x)]+=x
def nz(d,lo,hi,db,env=lambda u:1+0*u):x=sfx.band(rng.standard_normal(int(d*SR)),lo,hi);return sfx.norm(x*env(np.linspace(0,1,len(x))),db)
def eng(a,b,f,db,m=1):put(a,sfx.norm(sum(sfx.engine([(q,v*(1+.13*k*(-1)**k)) for q,v in f],b-a,db=-10) for k in range(m)),db),bed,.08)
def crash(t,db):
    put(t,sfx.impact(.7,f0=150+60*rng.random(),f1=45,db=db));put(t,nz(.35,900,7000,db-7,lambda u:np.exp(-u*7)));g=sfx.tt(.5);put(t+.02,sfx.norm(sum(np.sin(2*np.pi*h*g) for h in rng.uniform(700,3300,4))*np.exp(-g*11),db-9))
def cheer(d,db):x=sum(sfx.band(rng.standard_normal(int(d*SR)),a,b)*(1+.5*np.sin(np.arange(int(d*SR))/SR*w)) for a,b,w in((500,900,17),(900,1500,23),(1500,2600,31)));u=np.linspace(0,1,len(x));return sfx.norm(x*np.minimum(1,u*8)*(1-u)**.6,db)
eng(0,2.6,[(0,210),(2.6,260)],-15,6);eng(2.6,4.55,[(0,210),(.8,300),(1.4,250),(1.95,200)],-13);eng(4.55,7.65,[(0,200),(1.2,290),(3.1,170)],-14,3);eng(7.65,10.95,[(0,215),(1.7,280),(3.3,190)],-14,5);eng(10.95,12.95,[(0,120),(2,270)],-12,7);eng(12.95,18.7,[(0,230),(3,270),(5.75,240)],-13,7)
put(10.95,nz(7.75,30,140,-13,lambda u:np.minimum(1,.15+u*4)),bed,.1)
for t in np.arange(.1,2.5,.17):crash(t+rng.random()*.08,-15+5*rng.random())
put(3.2,sfx.whoosh(.8,True,-12));put(4.02,sfx.thump(.4,-5));put(4.05,sfx.screech(.4,-20));put(4.08,cheer(.9,-19),fade=.2)
[put(5.6+.12*k,sfx.thump(.35,-9)) for k in range(5)];crash(6.1,-9);put(6.45,cheer(.9,-21),fade=.2)
for t in np.arange(9.0,10.95,.15):crash(t+rng.random()*.08,-13+5*rng.random())
put(11.0,sfx.impact(1.3,db=-3));put(11.6,sfx.riser(1.35,-9));put(12.88,sfx.whoosh(.5,True,-6))
for t in np.arange(13.4,18.5,.11):crash(t+rng.random()*.08,-15+6*rng.random())
for t in(16.8,17.3,17.9):put(t,sfx.fall(.9,-13))
[put(c-.10,sfx.whoosh(.28,True,-12)) for c in(2.6,4.55,7.65,9.4,12.95,15.2,16.6)]
put(18.62,sfx.screech(.25,-9));put(18.7,sfx.thump(.4,-5));put(18.7,nz(5.7,180,900,-31,lambda u:.6+.4*np.sin(u*14)),bed,.3)
[put(T['f2']+.5*k,sfx.beep(520,.09,-15)) for k in range(3)];put(T['g1'],sfx.thump(.5,-9));put(T['g2']+.5,sfx.impact(1.4,f0=80,f1=30,db=-6))
put(24.25,sfx.impact(1.0,db=-4));put(24.28,sfx.shimmer(1.2,-13));put(T['h2'],sfx.pop(-8));put(T['h2']+.55,sfx.pop(-6))
eng(27.05,28.4,[(0,150),(1.3,320)],-13);crash(28.35,-2);put(28.45,sfx.fall(1.3,-9));put(29.2,nz(.7,300,2500,-14,lambda u:u**2));eng(29.3,D,[(0,190),(.6,210)],-19,4)
v,r=sf.read('voice.wav');v=resample_poly(v,2,1);v=np.pad(v,(0,max(0,n-len(v))))[:n];v=np.tanh(v/np.abs(v).max()*1.7)/1.05
raw=subprocess.run(['ffmpeg','-v','error','-ss','60','-t',str(D),'-i','/mnt/project-files/formation-lap/source/apex_corner_sprint.mp3','-f','f32le','-ac','2','-ar',str(SR),'-'],capture_output=True,check=True).stdout;m=np.frombuffer(raw,np.float32).reshape(-1,2);m=np.pad(m,((0,max(0,n-len(m))),(0,0)))[:n];m=m/np.abs(m).max()
du=np.clip(uniform_filter1d(maximum_filter1d(np.abs(v),4800),4800)/.25,0,1);q=np.ones(n);s=lambda a:int(a*SR);q[s(10.95):s(12.9)]=.25;q[s(12.9):s(18.65)]=1.25;q[s(18.65):s(24.25)]=0;q=uniform_filter1d(q,1800)
x=v[:,None]*.95+(tr[:n]*.42*(1-.4*du)+bed[:n]*.40*(1-.5*du))[:,None]+m*(.32*(1-.5*du)*q)[:,None];k=s(.04);x[-k:]*=np.linspace(1,0,k)[:,None]
sf.write('pre.wav',x/max(1,np.abs(x).max()/.98),SR);subprocess.run(['ffmpeg','-v','error','-y','-i','pre.wav','-af','loudnorm=I=-14:TP=-1.5:LRA=9,aresample=48000','mix.wav'],check=True);print('ok',D)
