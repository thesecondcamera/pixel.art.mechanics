"""Words over the quiz: python over.py [seconds ...] -> stills; nothing -> video.mp4"""
import json,sys,subprocess,functools,glob
from PIL import Image,ImageDraw,ImageFont
from multiprocessing import Pool
N=300;C=json.load(open('clock.json'));F='/home/user/sito/assets/fonts/';NAVY,Y,W=(8,12,38),(255,217,59),(255,255,255);COL={'a':(18,216,255),'b':(255,210,31),'c':(255,70,170)};RED=(232,51,58)
CUTS=[2.7,4.45,6.15,8.1];OPT=[('a',2.7,4.45,'GO AROUND'),('b',4.45,6.15,'WAIT FOR THE EXIT'),('c',6.15,8.1,'DIVE INSIDE')]
POS={}
for p in glob.glob('out/pos_*.json'):
    for r in json.load(open(p)):POS[round(r['t']*30)]=r
@functools.lru_cache(None)
def f(z):return ImageFont.truetype(F+'PressStart2P-Regular.ttf',z)
def pop(u):return 1 if u>.20 else max(.5,.55+.67*u/.09) if u<.09 else 1.22-.22*(u-.09)/.11
def stamp(im,L,x,y,k=1,r=0):
    if k!=1:L=L.resize((max(1,int(L.width*k)),max(1,int(L.height*k))),2)
    if r:L=L.rotate(r,2,expand=True)
    im.paste(L,(int(x-L.width/2),int(y-L.height/2)),L)
def word(im,x,y,s,z,c,k=1,o=14,r=0):
    L=Image.new('RGBA',(int(f(z).getlength(s))+80,z+90));ImageDraw.Draw(L).text((L.width/2+z*.06,L.height/2),s,font=f(z),fill=c,anchor='mm',stroke_width=o,stroke_fill=NAVY);stamp(im,L,x,y,k,r)
def box(im,x,y,s,z,c,k=1,fg=NAVY,r=0):
    w=f(z).getlength(s);L=Image.new('RGBA',(int(w+z*.9)+20,int(z*1.75)+20));d=ImageDraw.Draw(L);d.rectangle((10,10,L.width-1,L.height-1),fill=(0,0,0,190));d.rectangle((0,0,L.width-11,L.height-11),fill=c,outline=NAVY,width=max(5,z//9));d.text(((L.width-10)/2+z*.06,(L.height-10)/2+2),s,font=f(z),fill=fg,anchor='mm');stamp(im,L,x,y,k,r);return L.width
def frame(i):
    t=i/30;im=Image.open(f'out/{i:04d}.jpg').convert('RGB');p=POS[i]
    for c in CUTS:
        k=round((t-c)*30)
        if 0<=t-c+1e-3<.075:z=1.08-.04*max(0,k);w,h=1080/z,1920/z;im=im.crop((int(540-w/2),int(960-h/2),int(540+w/2),int(960+h/2))).resize((1080,1920),2);im=Image.blend(im,Image.new('RGB',im.size,W),.14 if k<=0 else .05)
    every=t<2.7 or t>=8.1
    for k in 'abc':
        if not every and not any(o==k and a<=t<b for o,a,b,_ in OPT):continue
        q=p['tag'][k][0 if k=='b' else 3 if every else 0]
        if k=='b' and not(q[2]<1 and .3<q[1]<.84):q=[p['x'],min(.87,p['y']+.13),0]
        if q[2]<1 and -.02<q[0]<1.02 and .3<q[1]<.92:
            u=t-next((a for o,a,b,_ in OPT if o==k and not every),-9);x=min(1000,max(80,q[0]*1080));box(im,x,min(1680,q[1]*1920),k.upper(),54,COL[k],pop(u))
    x,y,z=p['rv']
    if z<1 and .1<x<.9 and .2<y<.8:box(im,x*1080,y*1920-10,'RIVAL',26,RED,fg=W)
    word(im,540,300,'WHERE DO YOU',66,W);beat=max(0,1-((t*2.2)%1)*5)*.05;word(im,540,415,'PASS?',128,Y,1+beat,18)
    o=next(((k,a,s) for k,a,b,s in OPT if a<=t<b),None)
    if o:
        k,a,s=o;z=46;w=f(z).getlength(s);x=540-(w+150)/2;u=pop(t-a)
        L=Image.new('RGBA',(int(w+170),110));d=ImageDraw.Draw(L);d.rectangle((100,8,L.width-2,100),fill=NAVY);d.text((126,57),s,font=f(z),fill=W,anchor='lm');d.rectangle((2,2,104,106),fill=COL[k],outline=NAVY,width=7);d.text((56,58),k.upper(),font=f(56),fill=NAVY,anchor='mm');stamp(im,L,540,560,u)
    elif t<2.7:
        for j,k in enumerate('abc'):box(im,390+150*j,560,k.upper(),56,COL[k])
    else:
        box(im,330,560,'COMMENT',54,(255,122,26),pop(t-8.1),W)
        for j,k in enumerate('abc'):
            u=t-(8.72+.28*j)
            if u>=0:box(im,670+135*j,560,k.upper(),54,COL[k],pop(u))
    return im
def job(i):return frame(i).tobytes()
if __name__=='__main__':
    ts=[float(a) for a in sys.argv[1:]]
    if ts:
        n=min(7,len(ts));o=Image.new('RGB',(n*280,498*((len(ts)+n-1)//n)))
        for i,t in enumerate(ts):o.paste(frame(round(t*30)).resize((280,498),3),(i%n*280,i//n*498))
        o.save('/tmp/qo.jpg',quality=90)
    else:
        p=subprocess.Popen('ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -i mix.wav -c:v libx264 -preset medium -crf 15 -maxrate 19M -bufsize 30M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf scale=out_color_matrix=bt709:out_range=tv -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest video.mp4'.split(),stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for b in pool.imap(job,range(N),4):p.stdin.write(b)
        p.stdin.close();print(p.wait())
