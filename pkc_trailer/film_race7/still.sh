n=$1;shift;J="[";for t in "$@";do J="$J{\"t\":$t,\"o\":\"/tmp/s_$t.jpg\"},";done;J="${J%,}]"
node cap.cjs still "$J" 432 768;fs="";for t in "$@";do fs="$fs /tmp/s_$t.jpg";done;/home/user/v/bin/python - $n $fs <<'P'
import sys;from PIL import Image
f=sys.argv[2:];k=min(6,len(f));r=(len(f)+k-1)//k;o=Image.new('RGB',(k*330,r*587))
for i,x in enumerate(f):o.paste(Image.open(x).resize((330,587)),(i%k*330,i//k*587))
o.save(f'/tmp/{sys.argv[1]}.jpg',quality=88)
P
