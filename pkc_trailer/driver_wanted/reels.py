"""The three reels: folders, length, voice pieces (file, from, to, when), words on screen, sounds."""
V='/home/user/pixel.art.mechanics/cache/vo_gemini/Orus/fl_driver_wanted/'
# voice: (file, from s, to s, start in the film, tempo); words: (from, to, lines, yellow line)
R={'a':dict(dir='/home/user/quiz',end=7.2,cuts=[2.15,3.85,5.35],music=60,
  voice=[('a1',0,9,.05,1.0),('a2',0,1.50,1.02,1.12),('a2',1.55,9,3.12,1.0),('a3',0,9,5.36,1.12)],
  words=[(0,2.6,['THIS KART HAS','NO DRIVER'],1),(3.1,5.3,["IT'S DOING",'ITS BEST'],1),(5.38,6.42,['PLEASE.'],0),(6.42,7.2,['SOMEBODY','DRIVE IT'],1)],last=5.35),
 'b':dict(dir='/home/user/run_b',end=6.6,cuts=[2.35,3.75],music=60,
  voice=[('b1',0,9,.05,1.15),('b2',0,9,2.55,1.0),('b3',0,9,3.95,1.0)],
  words=[(0,2.3,['AND THIS','HAPPENS'],1),(2.5,3.7,["THAT'S",'YOURS NOW'],1),(3.92,6.6,['THOSE ARE THE','PEOPLE TO BEAT'],1)],last=3.75),
 'c':dict(dir='/home/user/run_c',end=7.0,cuts=[2.5,4.45],music=60,
  voice=[('c1',0,9,.05,1.02),('c2',0,9,2.72,1.0),('c3',0,9,4.75,.92)],
  words=[(0,2.45,["I'LL THROW YOU",'OFF THIS AIRSHIP'],1),(2.68,4.4,['LOOK HOW MUCH',"FUN THEY'RE HAVING"],1),(4.72,7.0,["YOU'RE",'NEXT'],1)],last=4.45)}
