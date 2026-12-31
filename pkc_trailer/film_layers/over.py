"""Words over the film: python over.py [seconds ...] -> stills; no arguments -> video.mp4 (1080x1920, 30 fps)"""
import json,sys,subprocess,functools
from PIL import Image,ImageDraw,ImageFont
from multiprocessing import Pool
C=json.load(open('clock.json'));DUR=C['duration'];N=round(DUR*30);T={x['id']:x['t'] for x in C['lines']};F='/home/user/sito/assets/fonts/'
@functools.lru_cache(None)
def f(n,s):return ImageFont.truetype({'p':F+'PressStart2P-Regular.ttf','s':F+'Silkscreen-Bold.ttf','a':'/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf'}[n],s)
NAVY,Y,W,CY=(8,12,38),(255,217,59),(255,255,255),(24,220,228)
def tx(d,x,y,s,n,z,c=W,a='mm',o=8):d.text((x,y),s,font=f(n,z),fill=c,anchor=a,stroke_width=o,stroke_fill=NAVY)
def panel(d,x0,y0,x1,y1,c=NAVY,b=W,w=6):d.rectangle((x0+10,y0+10,x1+10,y1+10),fill=(0,0,0));d.rectangle((x0,y0,x1,y1),fill=c,outline=b,width=w)
LAY=[('b1','SHAPE','THE CITY: 273,840 TRIANGLES'),('b2','MATERIALS','PAINT, RUBBER, METAL, GLASS'),('b3','LIGHT','288 LAMPS, EVERY SIGN GLOWS'),('b4','REFLECTIONS','THE ROAD MIRRORS THE PICTURE'),('b5','WEATHER','2,600 DROPS AROUND YOU'),('b6','LIFE','CROWD, 240 FLYING CARS, RIVALS')]
GROUP=[]  # phrases shown together
for ids in (['a1'],['a2'],['a2c'],['a3','a3b'],['a3c'],['b1c'],['b2c','b2d','b2e'],['b3c'],['b3d','b3e'],['b4c'],['b5c'],['b6c','b6d'],['b6e'],['c1'],['c2']):
    L=[x for x in C['lines'] if x['id'] in ids];GROUP.append((L[0]['t'],L[-1]['end'],[w for x in L for w in x['words']]))
def lines(ws,z,mx):
    out=[[]];w=0
    for q in ws:
        l=f('p',z).getlength(q[0]+' ')
        if w+l>mx and out[-1]:out.append([]);w=0
        out[-1].append(q);w+=l
    return out
CUTS=[2.08,5.5,8.08,10.67,13.477,17.402,20.793,23.036,25.6]
def pop(u):  # size of something that has just appeared: jumps in too big, settles
    return 1 if u>.20 else .55+.67*min(1,u/.09) if u<.09 else 1.22-.22*(u-.09)/.11
CH=[]
for a,b,ws in GROUP:
    k=0
    while k<len(ws):
        m=1
        while k+m<len(ws) and m<3 and sum(len(q[0])+1 for q in ws[k:k+m+1])<=(15 if not CH else 13):m+=1
        CH.append([ws[k][1],None,ws[k:k+m],b]);k+=m
for i,c in enumerate(CH):c[1]=min(CH[i+1][0] if i+1<len(CH) else 99,c[3]+.30)
def caption(im,t):
    for a,b,ws,_ in CH:
        if (a-.03 if a>.1 else 0)<=t+1e-6<b-.03:
            z=78;s=' '.join(q[0] for q in ws);z=min(z,int(z*960/f('p',z).getlength(s)));cur=max([q[1] for q in ws if q[1]<=t+.04],default=-1)
            L=Image.new('RGBA',(1080,220));d=ImageDraw.Draw(L);x=540-f('p',z).getlength(s)/2
            for q in ws:
                on=q[1]==cur;tx(d,x,110-(10 if on else 0),q[0],'p',z,Y if on else W,'lm',14);x+=f('p',z).getlength(q[0]+' ')
            stamp(im,L,540,1500,pop(t-a+.03 if a>.1 else 1),(-3 if int(a*10)%2 else 3)*(a>.1)*max(0,1-(t-a)/.2))
def stamp(im,L,x,y,k,r=0):
    if k!=1:L=L.resize((max(1,int(L.width*k)),max(1,int(L.height*k))),2)
    if r:L=L.rotate(r,2,expand=True)
    im.paste(L,(int(x-L.width/2),int(y-L.height/2)),L)
def word(im,x,y,s,z,c,k,o=12,r=0):
    L=Image.new('RGBA',(int(f('p',z).getlength(s))+60,z+70));tx(ImageDraw.Draw(L),L.width/2,L.height/2,s,'p',z,c,o=o);stamp(im,L,x,y,k,r)
PASS=[(1.0,3),(26.55,5),(27.55,4)]
def hud(im,d,t):
    n=4 if t<20 else 6
    for a,p in PASS:
        if (a<20)==(t<20) and t>=a:n=p;hit=t-a
    last=[a for a,p in PASS if a<=t];u=t-last[-1] if last else 9
    word(im,170,300,f'P{n}',84,Y if u<.6 else W,pop(u),r=0);d.text((72,372),'POSITION',font=f('s',30),fill=W,stroke_width=5,stroke_fill=NAVY)
    v=94+int(2.4*np_sin(t*7)+1.5*np_sin(t*17));tx(d,1010,300,str(v),'p',84,W,'rm',12);d.text((1008,372),'KM/H',font=f('s',30),fill=W,anchor='ra',stroke_width=5,stroke_fill=NAVY)
    if last and u<.75:word(im,540,300,'PASS!',64,CY,pop(u),r=-6)
from math import sin as np_sin
def frame(t):
    im=Image.open(f'out/{min(N-1,int(round(t*30))):04d}.jpg').convert('RGB')
    for c in CUTS:            # the first two frames of a shot arrive with a small jump in size and light
        k=round((t-c)*30)
        if 0<=t-c+1e-3<.075:z=1.10-.05*max(0,k);w,h=1080/z,1920/z;im=im.crop((int(540-w/2),int(960-h/2),int(540+w/2),int(960+h/2))).resize((1080,1920),2);im=Image.blend(im,Image.new('RGB',im.size,(255,255,255)),.16 if k<=0 else .06)
    d=ImageDraw.Draw(im)
    if t<2.2 or t>=25.62 and t<28.35:hud(im,d,t)
    if 2.2<=t<5.3:
        s='make me a kart game';n=int(len(s)*min(1,max(0,(t-T['a2b'])/.95)));go=t>=3.95;o=int(-160*max(0,1-(t-2.2)/.13));panel(d,90,290+o,990,420+o,(244,244,240),CY);d.text((130,356+o),s[:n]+('|' if int(t*3)%2 or n<len(s) else ''),font=f('p',36),fill=NAVY,anchor='lm');d.rectangle((905,318+o,965,392+o),fill=Y if go else (200,204,214));d.polygon([(920,364+o),(950,364+o),(935,338+o)],fill=NAVY)
        if t<4.08:tx(d,540,240+o,'YOU TYPE','s',42,W,o=6)
    if 4.3<=t<8.08 and not 5.5<=t<7.0:
        v=int(37+3*(t*2%2));[d.text(p,s,font=f('a',38),fill=(255,255,255)) for p,s in (((60,520),'Score: 0'),((60,566),'Lap: 1/3'),((60,612),f'Speed: {v} km/h'),((790,612),'WASD = drive'))]
    if 5.7<=t<6.75:
        u=t-5.7;word(im,250,330,'LAZY',58,W,pop(u));word(im,250,405,'PROMPT',58,W,pop(u));word(im,810,330,'GOOD',58,Y,pop(u-.1) if u>.1 else .5);word(im,810,405,'PROMPTS',58,Y,pop(u-.1) if u>.1 else .5)
    if t>=T['a3c'] and t<T['b1']-.03:u=t-T['a3c'];word(im,540,330,'6 BETTER',88,W,pop(u),14);word(im,540,440,'PROMPTS',88,Y,pop(max(0,u-.12)),14)
    k=max([i for i,l in enumerate(LAY) if t>=T[l[0]]-.02],default=-1)
    if k>=0 and t<25.6:
        q,n,st=LAY[k];u=t-T[q]+.02;z=62;x0=70;y0=270;v=u-(T[q+'b']-T[q])
        L=Image.new('RGBA',(230,150));e=ImageDraw.Draw(L);panel(e,10,12,200,128,Y,NAVY,8);e.text((107,74),f'{k+1}/6',font=f('p',44),fill=NAVY,anchor='mm');stamp(im,L,x0+105,y0+63,pop(u),8*max(0,1-u/.2))
        if v>=0:
            w=f('p',z).getlength(n)+56;m=min(1,v/.12);d.rectangle((x0+200,y0,x0+200+w*m,y0+116),fill=NAVY)
            if m==1:d.text((x0+228,y0+62),n,font=f('p',z),fill=Y if v<.2 else W,anchor='lm')
            sh=st[:int(max(0,u-.45)*60)]
            if sh:d.rectangle((x0,y0+130,x0+f('s',32).getlength(sh)+36,y0+186),fill=(244,244,240));d.text((x0+18,y0+157),sh,font=f('s',32),fill=NAVY,anchor='lm')
    if T['a3c']<=t<25.6:
        for i in range(6):x=70+i*160;d.rectangle((x,226,x+140,242),fill=Y if i<=k else (20,28,60),outline=NAVY,width=3)
    if t>=28.35:u=t-28.35;word(im,540,330,'PLAY IT FREE',76,W,pop(u),13);word(im,540,430,'LINK IN BIO',62,Y,pop(max(0,u-.15)),13)
    caption(im,t);return im
def job(i):
    im=frame(i/30);return im.tobytes()
if __name__=='__main__':
    ts=[float(a) for a in sys.argv[1:]]
    if ts:
        n=min(6,len(ts));o=Image.new('RGB',(n*330,587*((len(ts)+n-1)//n)))
        for i,t in enumerate(ts):o.paste(frame(t).resize((330,587),3),(i%n*330,i//n*587))
        o.save('/home/user/w/s.jpg',quality=90)
    else:
        p=subprocess.Popen('ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -i mix.wav -c:v libx264 -preset medium -crf 15 -maxrate 19M -bufferrate 30M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf scale=out_color_matrix=bt709:out_range=tv -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest video.mp4'.replace('-bufferrate','-bufsize').split(),stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for b in pool.imap(job,range(N),4):p.stdin.write(b)
        p.stdin.close();print(p.wait(),N)
