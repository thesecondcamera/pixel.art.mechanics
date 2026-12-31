"""Cuts the take phrase by phrase and lays it on the clock -> voice.wav, clock.json"""
import json,subprocess,numpy as np,soundfile as sf
x,sr=sf.read('/home/user/pixel.art.mechanics/cache/vo_gemini/Orus/fl_race7_open/take.wav');TEMPO=1.1
P=[('a1',0,2.80,.03,'CAN 1,000 KARTS MAKE THIS JUMP?'),('b1',3.56,4.24,2.66,'ONE KART?'),('b2',4.78,5.30,4.0,'EASY.'),('c1',6.03,6.97,4.62,'TEN KARTS?'),('c2',7.30,8.07,6.35,'NINE MADE IT.'),('c3',8.62,9.26,7.12,'FINE.'),
('d1',10.06,10.84,7.78,'ONE HUNDRED?'),('d2',11.42,11.64,9.55,'OH.'),('d3',12.37,12.90,10.15,'OH NO.'),('e1',13.70,14.87,11.05,'ONE THOUSAND.'),('e2',15.45,17.08,14.0,'WHY IS NOBODY BRAKING?!'),
('f1',17.68,18.08,18.75,'WAIT.'),('f2',18.75,20.36,19.35,'NINE HUNDRED AND NINETY-NINE.'),('g1',21.0,22.64,21.15,"ONE KART DIDN'T JUMP."),('g2',23.08,24.14,23.0,'IT HAS NO DRIVER.'),('h1',24.86,25.53,24.3,"THAT'S YOUR SEAT."),('h2',25.99,27.95,25.1,"COMMENT KART, AND YOU'RE IN RACE 7."),('i1',28.73,30.80,27.1,"AND SEND THIS TO THE FRIEND WHO'D PUSH YOU OFF.")]
DUR=29.9;tr=np.zeros(int(DUR*sr));clock=[]
for pid,a,b,t,txt in P:
    y=x[int(a*sr):int(b*sr)].copy();n=int(.008*sr);y[:n]*=np.linspace(0,1,n);y[-n:]*=np.linspace(1,0,n);y*=.16/max(.02,np.sqrt(np.mean(y**2)));sf.write('/tmp/x.wav',y,sr)
    subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/x.wav','-af',f'atempo={TEMPO}','/tmp/y.wav'],check=True);y,_=sf.read('/tmp/y.wav')
    if clock and t<clock[-1]['end']-.01:print('OVERLAP',pid,clock[-1]['end'],t)
    i=int(t*sr);y=y[:len(tr)-i];tr[i:i+len(y)]+=y;L=len(y)/sr;sp=txt.split();c=np.cumsum([0]+[len(q)+1.5 for q in sp]);clock.append({'id':pid,'t':round(t,3),'end':round(t+L,3),'words':[[q,round(t+L*.95*c[k]/c[-1],3)] for k,q in enumerate(sp)]})
sf.write('voice.wav',tr,sr);json.dump({'duration':DUR,'lines':clock},open('clock.json','w'));print(*[f"{c['id']}:{c['t']:.2f}-{c['end']:.2f}" for c in clock])
