# two stills of the same instant (t 6.75, only box / only full) side by side, each kart moved into its own half
import over;from PIL import Image,ImageDraw,ImageFilter
a=Image.open('/tmp/k1.jpg').convert('RGB');b=Image.open('/tmp/k2.jpg').convert('RGB')
def half(i,cx):z=.92;w=int(1080/z);h=int(1920/z);j=i.resize((w,h),1);return j
import sys;ca,cb=int(sys.argv[1]),int(sys.argv[2])
im=Image.new('RGB',(1080,1920));L=a.transform((1080,1920),Image.AFFINE,(1,0,ca,0,1,0),2);R=b.transform((1080,1920),Image.AFFINE,(1,0,-cb,0,1,0),2)
m=Image.new('L',(1080,1920),0);ImageDraw.Draw(m).polygon([(630,0),(1080,0),(1080,1920),(450,1920)],fill=255);im=Image.composite(R,L,m)
g=Image.new('L',im.size,0);ImageDraw.Draw(g).line([(630,0),(450,1920)],fill=255,width=30);im.paste((60,230,255),(0,0),g.filter(ImageFilter.GaussianBlur(24)));ImageDraw.Draw(im).line([(630,0),(450,1920)],fill=(255,255,255),width=12)
over.word(im,540,330,'SAME AI',124,over.W,1,18)
for x,p,q,c in((250,'LAZY','PROMPT',over.W),(820,'GOOD','PROMPTS',over.Y)):over.word(im,x,500,p,56,c,1);over.word(im,x,575,q,56,c,1)
im.save('copertina.jpg',quality=92)
