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
def caption(d,t):
    for i,(a,b,ws) in enumerate(GROUP):
        nx=GROUP[i+1][0] if i+1<len(GROUP) else 99
        if a-.03<=t<min(b+.35,nx-.03):
            if len(ws)>7:                       # long phrases in two halves
                h=5 if len(ws)>9 else 4;k=t>=ws[h][1]-.03;ws=ws[h:] if k else ws[:h]
            z=50;L=lines(ws,z,930);cur=max([q[1] for q in ws if q[1]<=t+.04],default=-1)
            for j,l in enumerate(L):
                x=540-f('p',z).getlength(' '.join(q[0] for q in l))/2
                for q in l:tx(d,x,1528+j*78,q[0],'p',z,Y if q[1]==cur else W,'lm',11);x+=f('p',z).getlength(q[0]+' ')
def sides(d,split,k=1):
    x=1080*split;tx(d,x-265,560,'LAZY','p',46,W);tx(d,x-265,622,'PROMPT','p',46,W);tx(d,x+270,560,'GOOD','p',46,Y);tx(d,x+270,622,'PROMPTS','p',46,Y)
def frame(t):
    im=Image.open(f'out/{min(N-1,int(round(t*30))):04d}.jpg').convert('RGB');d=ImageDraw.Draw(im)
    if t<1.75:tx(d,540,330,'SAME AI','p',104,W,o=14)
    if t<1.5:sides(d,.52)
    if 2.05<=t<4.08+1.1:
        s='make me a kart game';n=int(len(s)*min(1,max(0,(t-T['a2b'])/.95)));panel(d,90,290,990,420,(244,244,240),CY);d.text((130,356),s[:n]+('|' if int(t*3)%2 or n<len(s) else ''),font=f('p',36),fill=NAVY,anchor='lm');go=t>=3.9;d.rectangle((905,318,965,392),fill=Y if go else (200,204,214));d.polygon([(920,364),(950,364),(935,338)],fill=NAVY)
        if t<4.08:tx(d,540,250,'YOU TYPE','s',38,W,o=6)
    if 4.08<=t<8.08:
        v=int(37+3*(t*2%2));[d.text(p,s,font=f('a',38),fill=(255,255,255)) for p,s in (((60,520),'Score: 0'),((60,566),'Lap: 1/3'),((60,612),f'Speed: {v} km/h'),((790,612),'WASD = drive'))]
    if t>=T['a3c'] and t<T['b1']-.03:tx(d,540,330,'6 BETTER','p',72,W,o=12);tx(d,540,420,'PROMPTS','p',72,Y,o=12)
    k=max([i for i,l in enumerate(LAY) if t>=T[l[0]]-.02],default=-1)
    if k>=0 and t<26.3:
        q,n,st=LAY[k];u=t-T[q];z=62;x0=70;y0=270;w=f('p',z).getlength(n) if u>=T[q+'b']-T[q]-.02 else 0
        panel(d,x0,y0,x0+190,y0+116,Y,NAVY,8);d.text((x0+97,y0+62),f'{k+1}/6',font=f('p',44),fill=NAVY,anchor='mm')
        if w:
            d.rectangle((x0+200,y0,x0+200+w+56,y0+116),fill=NAVY);d.text((x0+228,y0+62),n,font=f('p',z),fill=W,anchor='lm')
            sh=st[:int(max(0,u-.45)*42)];
            if sh:d.rectangle((x0,y0+130,x0+f('s',32).getlength(sh)+36,y0+186),fill=(244,244,240));d.text((x0+18,y0+157),sh,font=f('s',32),fill=NAVY,anchor='lm')
    if (T['a3c']<=t<26.3):
        for i in range(6):x=70+i*160;on=i<k or i==k;d.rectangle((x,226,x+140,242),fill=Y if on else (20,28,60),outline=NAVY,width=3)
    if t>=28.45:sides(d,.55)
    if t>=29.0:tx(d,540,330,'PLAY IT FREE','p',72,W,o=12);tx(d,540,420,'LINK IN BIO','p',56,Y,o=12)
    caption(d,t);return im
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
