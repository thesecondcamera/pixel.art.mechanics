"""Words over the film: python over.py a|b|c [seconds ...] -> /tmp/o_a.jpg; no seconds -> video.mp4, cover.jpg"""
import sys,os,subprocess,functools
from PIL import Image,ImageDraw,ImageFont
from multiprocessing import Pool
from reels import R
K=sys.argv[1];q=R[K];os.chdir(q['dir']);N=round(q['end']*30);F='/home/user/sito/assets/fonts/';NAVY,Y,W,RED,CR=(8,12,38),(255,217,59),(255,255,255),(232,51,58),(250,246,232)
BEAT=[0]+[v[3] for v in q['voice'][1:]]
@functools.lru_cache(None)
def f(z):return ImageFont.truetype(F+'PressStart2P-Regular.ttf',z)
def pop(u):return 1 if u>.20 else max(.5,.55+.67*u/.09) if u<.09 else 1.22-.22*(u-.09)/.11
def stamp(im,L,x,y,k=1,r=0):
    if k!=1:L=L.resize((max(1,int(L.width*k)),max(1,int(L.height*k))),2)
    if r:L=L.rotate(r,2,expand=True)
    im.paste(L,(int(x-L.width/2),int(y-L.height/2)),L)
def word(im,x,y,s,z,c,k=1,o=14):
    z=min(z,int(z*940/f(z).getlength(s)));L=Image.new('RGBA',(int(f(z).getlength(s))+80,z+90));ImageDraw.Draw(L).text((L.width/2+z*.06,L.height/2),s,font=f(z),fill=c,anchor='mm',stroke_width=o,stroke_fill=NAVY);stamp(im,L,x,y,k)
@functools.lru_cache(None)
def sign():
    L=Image.new('RGBA',(900,372));d=ImageDraw.Draw(L);d.rectangle((14,14,899,371),fill=(0,0,0,120));d.rectangle((0,0,885,357),fill=RED,outline=CR,width=12)
    d.text((447,82),'COMMENT',font=f(70),fill=W,anchor='mm');d.text((455,226),'KART',font=f(186),fill=Y,anchor='mm',stroke_width=10,stroke_fill=NAVY);return L
def frame(i):
    t=i/30;im=Image.open(f'out/{i:04d}.jpg').convert('RGB')
    for c in q['cuts']:
        k=round((t-c)*30)
        if 0<=t-c+1e-3<.075:z=1.08-.04*max(0,k);w,h=1080/z,1920/z;im=im.crop((int(540-w/2),int(960-h/2),int(540+w/2),int(960+h/2))).resize((1080,1920),2);im=Image.blend(im,Image.new('RGB',im.size,W),.14 if k<=0 else .05)
    b=1+.05*max(0,1-abs(t-.42)/.14)+.045*max(0,1-(t-q['last'])/.25)*(t>=q['last'])
    stamp(im,sign(),540,400,b)
    if t>=q['last']+.4:word(im,540,640,'RACE 7 IS OPEN',48,W,pop(t-q['last']-.4),11)
    for a,e,L,y in q['words']:
        if a-1e-3<=t<e:
            u=pop(t-a) if a else 1
            for j,s in enumerate(L):word(im,540,1440+(j-(len(L)-1)/2)*112+8,s,86 if j==y else 64,Y if j==y else W,u,15)
    return im
def job(i):return frame(i).tobytes()
if __name__=='__main__':
    ts=[float(a) for a in sys.argv[2:]]
    if ts:
        n=min(6,len(ts));o=Image.new('RGB',(n*330,587*((len(ts)+n-1)//n)))
        for i,t in enumerate(ts):o.paste(frame(round(t*30)).resize((330,587),3),(i%n*330,i//n*587))
        o.save(f'/tmp/o_{K}.jpg',quality=88)
    else:
        p=subprocess.Popen('ffmpeg -v error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -r 30 -i - -i mix.wav -c:v libx264 -preset medium -crf 15 -maxrate 19M -bufsize 30M -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -vf scale=out_color_matrix=bt709:out_range=tv -c:a aac -b:a 192k -ar 48000 -movflags +faststart -shortest video.mp4'.split(),stdin=subprocess.PIPE)
        with Pool(4) as pool:
            for b in pool.imap(job,range(N),4):p.stdin.write(b)
        p.stdin.close();print(p.wait());frame(0).save('cover.jpg',quality=92)
