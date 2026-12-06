"""Carrom physics, 2–4 player simplified scoring. Board dimensions 600×600."""
import math
W=600; R=12; STRIKER_R=16
POCKETS=((32,32),(568,32),(32,568),(568,568))
def rack():
 coins=[{'n':0,'x':300.,'y':510.,'p':False}, {'n':1,'x':300.,'y':300.,'p':False}]
 for ring,count in ((1,6),(2,12)):
  for i in range(count):
   a=i*2*math.pi/count; coins.append({'n':len(coins),'x':300+ring*25*math.cos(a),'y':300+ring*25*math.sin(a),'p':False})
 return coins

def calculate(coins,dx,dy,power):
 balls=[dict(b,vx=0.,vy=0.) for b in coins];balls[0]['vx']=dx*(180+power*14.2);balls[0]['vy']=dy*(180+power*14.2)
 pocketed=[];frames=[];dt=1/240
 def frame():return [[round(b['x'],1),round(b['y'],1)] if not b['p'] else None for b in balls]
 frames.append(frame())
 for step in range(2000):
  moving=False
  for b in balls:
   if b['p']:continue
   radius=STRIKER_R if b['n']==0 else R;b['x']+=b['vx']*dt;b['y']+=b['vy']*dt
   if any((b['x']-x)**2+(b['y']-y)**2<24**2 for x,y in POCKETS):b.update(p=True,vx=0.,vy=0.);pocketed.append(b['n']);continue
   if b['x']<25+radius:b['x']=25+radius;b['vx']=abs(b['vx'])*.82
   elif b['x']>575-radius:b['x']=575-radius;b['vx']=-abs(b['vx'])*.82
   if b['y']<25+radius:b['y']=25+radius;b['vy']=abs(b['vy'])*.82
   elif b['y']>575-radius:b['y']=575-radius;b['vy']=-abs(b['vy'])*.82
  for i,a in enumerate(balls):
   if a['p']:continue
   for b in balls[i+1:]:
    if b['p']:continue
    x=b['x']-a['x'];y=b['y']-a['y'];d2=x*x+y*y; target=(STRIKER_R if a['n']==0 else R)+(STRIKER_R if b['n']==0 else R)
    if d2>=target*target:continue
    if d2<1e-12:x=1e-6;y=0;d2=x*x
    d=math.sqrt(d2);nx=x/d;ny=y/d;over=(target-d)*.5;a['x']-=nx*over;a['y']-=ny*over;b['x']+=nx*over;b['y']+=ny*over
    rel=(b['vx']-a['vx'])*nx+(b['vy']-a['vy'])*ny
    if rel<0:
     impulse=-rel*.95;a['vx']-=impulse*nx;a['vy']-=impulse*ny;b['vx']+=impulse*nx;b['vy']+=impulse*ny
  for b in balls:
   if b['p']:continue
   b['vx']*=.9955;b['vy']*=.9955
   if b['vx']**2+b['vy']**2<12:b['vx']=b['vy']=0.
   else:moving=True
  if step%8==7:frames.append(frame())
  if not moving and step%8!=7:frames.append(frame())
  if not moving:break
 for b in balls:b.pop('vx');b.pop('vy')
 return balls,frames,pocketed

# Adda-friendly rules: every coin scores one, red queen scores two, striker foul costs one.
# A successful clean pocket earns another turn; highest points after all coins wins.
import pool
def create(host,name):
 g=pool.create(host,name);g.update(kind='carrom',notice='Coins: 1 point · Queen: 2 points · Striker foul: −1.');return g
def add(g,pid,name):return pool.add(g,pid,name)
def to_world(side,x,y):
 if side==1:return 600-y,x
 if side==2:return 600-x,600-y
 if side==3:return y,600-x
 return x,y

def to_local(side,x,y):
 if side==1:return y,600-x
 if side==2:return 600-x,600-y
 if side==3:return 600-y,x
 return x,y

def set_striker(g,local_x,local_y=510):
 balls=g['balls'];side=g['members'][g['turn']]['side'];x,y=to_world(side,local_x,local_y)
 if all(b['p'] or b['n']==0 or (b['x']-x)**2+(b['y']-y)**2>=(STRIKER_R+R+2)**2 for b in balls):
  balls[0].update(x=float(x),y=float(y),p=False);return True
 return False

def place_striker(g):
 for y in (510,500,520,490,530,480,540,460):
  for x in range(300,469,10):
   for xx in ({x,600-x} if x!=300 else {300}):
    if 130<=xx<=470 and set_striker(g,xx,y):return True
 return False

def start(g,players):
 if not pool.start(g,players):return False
 g['balls']=rack();ids=list(g['members']);side_plan={2:[0,2],3:[0,1,3],4:[0,1,2,3]}[len(ids)]
 for i,side in zip(ids,side_plan):g['members'][i]['side']=side
 if len(ids)==4:g['balls']=g['balls'][:18]
 for idx,coin in enumerate(g['balls'][2:]):coin['owner']=ids[idx%len(ids)]
 place_striker(g);g['notice']='Apne colour ka coin: 1 point · Red queen: 2 · Striker foul: −1.';return True
def next_turn(g,players):
 pool.next_turn(g,players)
 if g['phase']=='playing':place_striker(g)
def respot(balls,coin):
 for radius in range(0,241,26):
  steps=max(1,round(radius*math.pi*2/26))
  for i in range(steps):
   angle=2*math.pi*i/steps;x=300+radius*math.cos(angle);y=300+radius*math.sin(angle)
   if 55<x<545 and 55<y<545 and all(b is coin or b['p'] or (b['x']-x)**2+(b['y']-y)**2 >= ((STRIKER_R if b['n']==0 else R)+R+2)**2 for b in balls):
    coin.update(x=x,y=y,p=False);return True
 return False

def apply(g,pid,balls,pocketed,players):
 g['balls']=balls;foul=0 in pocketed;gained=0;returned=0
 for ball in balls[2:]:
  if ball.get('owner') not in g['members']:ball['p']=True
 for n in pocketed:
  if n==0:continue
  ball=balls[n]
  if n!=1 and ball.get('owner') not in g['members']:continue
  if n==1:gained+=2
  elif ball.get('owner')==pid:gained+=1
  else:respot(balls,ball);returned+=1
 g['members'][pid]['score']=max(0,g['members'][pid]['score']+gained-(1 if foul else 0))
 g['notice']=g['members'][pid]['name']+' scored '+str(gained)+(' · Opponent coin returned.' if returned else '')+(' · Striker foul −1.' if foul else ' · Extra turn!' if gained else '.')
 active=[i for i in g['members'] if i in players]
 if len(active)>=2 and all(b['p'] or (b['n']!=1 and b.get('owner') not in active) for b in balls[1:]):
  best=max(g['members'][i]['score'] for i in active);g.update(phase='finished',turn=None,winner=[i for i in active if g['members'][i]['score']==best]);return
 if not gained or foul or pid not in players or len(active)<2:next_turn(g,players)
 else:place_striker(g)
def public(g,players,pid):
 result=pool.public(g,players,pid);result['kind']='carrom';result['my_side']=g['members'].get(pid,{}).get('side',0)
 for item in result['members']:item['side']=g['members'][item['id']].get('side',0)
 return result
