"""Cuts the take phrase by phrase (times read from its silences), speeds it up a little and lays it on the clock -> voice.wav, clock.json"""
import json,subprocess,numpy as np,soundfile as sf
D='/home/user/w/';x,sr=sf.read(D+'take.wav');TEMPO=1.08
P=[('a1',0,1.88,.04,'THIS KART GAME WAS MADE WITH AI.'),('a2',3.01,3.70,.32,'BUT JUST TYPE:'),('a2b',3.85,5.19,.05,'"MAKE ME A KART GAME"'),('a2c',5.21,5.93,.12,'AND YOU GET THIS.'),
('a3',7.17,7.73,.70,'SAME AI.'),('a3b',8.38,8.99,.10,'SAME CORNER.'),('a3c',9.57,10.51,.12,'SIX BETTER PROMPTS.'),
('b1',11.80,12.14,.35,'ONE.'),('b1b',13.02,13.28,.08,'SHAPE.'),('b1c',13.89,14.98,.18,'GIVE IT A REAL CITY TO BUILD.'),
('b2',15.00,15.25,.75,'TWO.'),('b2b',16.05,16.80,.08,'MATERIALS.'),('b2c',17.35,17.58,.18,'PAINT,'),('b2d',18.09,18.41,.12,'RUBBER,'),('b2e',18.91,19.22,.12,'METAL.'),
('b3',20.46,20.75,.55,'THREE.'),('b3b',21.57,21.90,.08,'LIGHT.'),('b3c',22.99,23.64,.20,'KILL THE SUN...'),('b3d',23.98,24.63,.45,'AND SWITCH ON'),('b3e',24.79,25.47,.05,'EVERY SIGN.'),
('b4',26.72,26.96,.75,'FOUR.'),('b4b',27.79,28.61,.08,'REFLECTIONS.'),('b4c',29.91,31.55,.18,'NOW THE ROAD COPIES THE WHOLE CITY.'),
('b5',32.79,33.05,.60,'FIVE.'),('b5b',33.84,34.16,.08,'WEATHER.'),('b5c',35.0,35.58,.22,'MAKE IT POUR.'),
('b6',36.66,37.04,.85,'SIX.'),('b6b',37.94,38.29,.08,'LIFE.'),('b6c',39.24,39.64,.20,'A CROWD,'),('b6d',39.99,40.42,.14,'TRAFFIC,'),('b6e',41.34,42.01,.14,'AND SOMEBODY TO BEAT.'),
('c1',43.46,45.80,.80,"SEND THIS TO THE FRIEND WHO SAYS AI CAN'T MAKE GAMES."),('c2',46.92,47.86,.35,'THEN BEAT THEM ON THIS TRACK.')]
t=0;clock=[];tr=np.zeros(sr*60)
for pid,a,b,gap,txt in P:
    y=x[int(a*sr):int(b*sr)].copy();n=int(.008*sr);y[:n]*=np.linspace(0,1,n);y[-n:]*=np.linspace(1,0,n);y*=.16/max(.02,np.sqrt(np.mean(y**2)));sf.write('/tmp/x.wav',y,sr)
    subprocess.run(['ffmpeg','-v','error','-y','-i','/tmp/x.wav','-af',f'atempo={TEMPO}','/tmp/y.wav'],check=True);y,_=sf.read('/tmp/y.wav');t+=gap;i=int(t*sr);tr[i:i+len(y)]+=y;L=len(y)/sr
    sp=txt.split();c=np.cumsum([0]+[len(q)+1.5 for q in sp]);clock.append({'id':pid,'t':round(t,3),'end':round(t+L,3),'words':[[q,round(t+L*.95*c[k]/c[-1],3)] for k,q in enumerate(sp)]});t+=L
dur=round(t+.40,2);dur=round(dur*30)/30;sf.write(D+'voice.wav',tr[:int(dur*sr)],sr);json.dump({'duration':dur,'lines':clock},open('clock.json','w'));print(dur,*[f"{c['id']}:{c['t']:.2f}-{c['end']:.2f}" for c in clock])
