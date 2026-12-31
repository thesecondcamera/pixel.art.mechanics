"""Words over the film: python over.py [seconds ...] -> stills s.jpg; no arguments -> video.mp4 (1080x1920, 30 fps)"""
import json,sys,subprocess,functools
from PIL import Image,ImageDraw,ImageFont
from multiprocessing import Pool
C=json.load(open('clock.json'));DUR=C['duration'];N=round(DUR*30);T={x['id']:x['t'] for x in C['lines']};F='/home/user/sito/assets/fonts/'
S={n:json.load(open(f'w{n}.bin.json'))['stat'] for n in(1,10,100,1000)}
@functools.lru_cache(None)
def f(n,s):return ImageFont.truetype({'p':F+'PressStart2P-Regular.ttf','s':F+'Silkscreen-Bold.ttf'}[n],s)
NAVY,Y,W,RED,GR=(8,12,38),(255,217,59),(255,255,255),(232,51,58),(120,240,120)
def tx(d,x,y,s,n,z,c=W,a='mm',o=8):d.text((x,y),s,font=f(n,z),fill=c,anchor=a,stroke_width=o,stroke_fill=NAVY)
def lines(ids):return [w for x in C['lines'] if x['id'] in ids for w in x['words']]
def pop(u):return 1 if u>.20 else .55+.67*max(0,u)/.09 if u<.09 else 1.22-.22*(u-.09)/.11
CH=[]
for L in C['lines']:
    if L['id']=='a1':continue
    ws=L['words'];k=0
    while k<len(ws):
        m=1 if L['id']!='g2' else 2
        while L['id']!='g2' and k+m<len(ws) and m<3 and sum(len(q[0])+1 for q in ws[k:k+m+1])<=16:m+=1
        CH.append([ws[k][1],None,ws[k:k+m],L['end'],L['id']]);k+=m
for i,c in enumerate(CH):c[1]=min(CH[i+1][0] if i+1<len(CH) else 99,c[3]+.30)
def stamp(im,L,x,y,k,r=0):
    if k!=1:L=L.resize((max(1,int(L.width*k)),max(1,int(L.height*k))),2)
    if r:L=L.rotate(r,2,expand=True)
    im.paste(L,(int(x-L.width/2),int(y-L.height/2)),L)
def word(im,x,y,s,z,c,k=1,o=12,r=0):
    L=Image.new('RGBA',(int(f('p',z).getlength(s))+60,z+70));tx(ImageDraw.Draw(L),L.width/2,L.height/2,s,'p',z,c,o=o);stamp(im,L,x,y,k,r)
def caption(im,t):
    for a,b,ws,_,q0 in CH:
        if a-.03<=t<b-.03:
            z=78;s=' '.join(q[0] for q in ws);z=min(z,int(z*830/f('p',z).getlength(s)));cur=max([q[1] for q in ws if q[1]<=t+.04],default=-1)
            L=Image.new('RGBA',(1080,220));d=ImageDraw.Draw(L);x=540-f('p',z).getlength(s)/2
            for q in ws:
                on=q[1]==cur;tx(d,x,110-(10 if on else 0),q[0],'p',z,Y if on else W,'lm',14);x+=f('p',z).getlength(q[0]+' ')
            stamp(im,L,540,700 if q0 in('h1','h2') else 1500,pop(t-a+.03),(-3 if int(a*10)%2 else 3)*max(0,1-(t-a)/.2))
def redbox(im,k=1,y=437):
    L=Image.new('RGBA',(950,330));d=ImageDraw.Draw(L);d.rectangle((13,15,936,314),fill=RED,outline=(250,246,232),width=10);d.text((478,115),'RACE 7',font=f('p',116),fill=W,anchor='mm');d.text((478,236),'ENTRIES OPEN',font=f('p',56),fill=Y,anchor='mm');stamp(im,L,540,y,k)
WAVE=[(2.6,1,'1 KART',1.17,1),(4.55,10,'10 KARTS',1.3,.82),(7.65,100,'100 KARTS',1.0,1),(9.4,100,'100 KARTS',2.75,.85),(10.95,1000,'1,000 KARTS',.72,.86),(12.95,1000,'',3.4,1),(15.2,1000,'',9.5,1),(16.6,1000,'',15.2,1.05),(18.7,1000,'',23,0)]
def st(w,sim):return S[w][max(0,min(len(S[w])-1,int(sim*30)))]
CUTS=[2.6,4.55,7.65,9.4,10.95,12.95,15.2,16.6,18.7,22.9,24.25]
def frame(t,cap=True):
    im=Image.open(f'out/{min(N-1,int(round(t*30))):04d}.jpg').convert('RGB')
    for c in CUTS[:8]:
        k=round((t-c)*30)
        if 0<=t-c+1e-3<.075:z=1.10-.05*max(0,k);w,h=1080/z,1920/z;im=im.crop((int(540-w/2),int(960-h/2),int(540+w/2),int(960+h/2))).resize((1080,1920),2);im=Image.blend(im,Image.new('RGB',im.size,(255,255,255)),.16 if k<=0 else .06)
    if t<2.6:word(im,540,262,'CAN',62,W);word(im,540,365,'1,000 KARTS',88,Y,1+.05*max(0,1-abs(t-.55)/.15),15);word(im,540,470,'MAKE THIS JUMP?',62,W,1,13)
    elif t<22.9:
        q=[x for x in WAVE if t>=x[0]-1e-3][-1];u=t-(7.65 if q[1]==100 else q[0]);jm,md,_=st(q[1],q[3]+(t-q[0])*q[4])
        if q[2]:word(im,540,300,q[2],88 if q[1]<1000 else 84,Y,pop(u),15)
        if q[1]<1000:
            old=st(q[1],q[3]+(t-.12-q[0])*q[4])[1];word(im,540,410,f'MADE IT {md}/{q[1]}',52,GR if md else W,1.12 if md>old else 1,11)
        elif not q[2]:
            n=min(999,jm)
            if t>=18.35:n=int(st(1000,15.2+1.75*1.05)[0]+(999-st(1000,15.2+1.75*1.05)[0])*min(1,(t-18.35)/.5))
            hot=t>=T['f2'];p=1+(.10*max(0,1-((t-T['f2'])%.5)/.25) if hot and t<T['g1'] else 0);word(im,540,285,'JUMPED',54,W,1,11);word(im,540,395,f'{n}/1,000',96,(255,90,80) if hot else Y,p,15)
    elif t>=T['h1']-.05 and t<27.05:
        redbox(im,pop(t-T['h1']+.05))
        if t>25.7:tx(ImageDraw.Draw(im),540,830,'RACED BEFORE? COMMENT AGAIN','s',44,W,o=7)
    if cap:caption(im,t)
    return im
def job(i):return frame(i/30).tobytes()
if __name__=='__main__':
    ts=[float(a) for a in sys.argv[1:]]
    if ts:
        n=min(6,len(ts));o=Image.new('RGB',(n*330,587*((len(ts)+n-1)//n)))
        for i,t in enumerate(ts):o.paste(frame(t).resize((330,587),3),(i%n*330,i//n*587))
        o.save('/tmp/s.jpg',quality=90)
    else:
        p=subprocess.Popen('ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -i mix.wav -c:v libx264 -preset medium -crf 16 -maxrate 22M -bufsize 34M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf scale=out_color_matrix=bt709:out_range=tv -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest video.mp4'.split(),stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for b in pool.imap(job,range(N),4):p.stdin.write(b)
        p.stdin.close();print(p.wait(),N)
