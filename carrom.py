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
 balls=[dict(b,vx=0.,vy=0.) for b in coins];balls[0]['vx']=dx*(160+power*7);balls[0]['vy']=dy*(160+power*7)
 pocketed=[];frames=[];dt=1/120
 def frame():return [[round(b['x'],1),round(b['y'],1)] if not b['p'] else None for b in balls]
 frames.append(frame())
 for step in range(1000):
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
   b['vx']*=.991;b['vy']*=.991
   if b['vx']**2+b['vy']**2<12:b['vx']=b['vy']=0.
   else:moving=True
  if step%6==5:frames.append(frame())
  if not moving:break
 for b in balls:b.pop('vx');b.pop('vy')
 return balls,frames,pocketed

# Adda-friendly rules: every coin scores one, red queen scores two, striker foul costs one.
# A successful clean pocket earns another turn; highest points after all coins wins.
import pool
def create(host,name):
 g=pool.create(host,name);g.update(kind='carrom',notice='Coins: 1 point · Queen: 2 points · Striker foul: −1.');return g
def add(g,pid,name):return pool.add(g,pid,name)
def place_striker(balls):
 s=balls[0]
 for y in (510,480,540,450):
  for x in (300,260,340,220,380,180,420,140,460):
   if all(b['p'] or b['n']==0 or (b['x']-x)**2+(b['y']-y)**2>=(STRIKER_R+R+2)**2 for b in balls):
    s.update(x=float(x),y=float(y),p=False);return
 # Extremely crowded boards: search the remaining legal area rather than overlap coins.
 for y in range(50,551,20):
  for x in range(50,551,20):
   if all(b['p'] or b['n']==0 or (b['x']-x)**2+(b['y']-y)**2>=(STRIKER_R+R+2)**2 for b in balls):s.update(x=float(x),y=float(y),p=False);return

def start(g,players):
 if not pool.start(g,players):return False
 g['balls']=rack();g['notice']='Coins 1 point · Red queen 2 points · Striker foul −1.';return True
def next_turn(g,players):return pool.next_turn(g,players)
def apply(g,pid,balls,pocketed,players):
 g['balls']=balls;gained=sum(2 if n==1 else 1 for n in pocketed if n!=0);foul=0 in pocketed
 g['members'][pid]['score']=max(0,g['members'][pid]['score']+gained-(1 if foul else 0));place_striker(balls)
 g['notice']=g['members'][pid]['name']+' scored '+str(gained)+(' · Striker foul −1.' if foul else ' · Extra turn!' if gained else '.')
 if all(b['p'] for b in balls[1:]):
  best=max(p['score'] for p in g['members'].values());g.update(phase='finished',turn=None,winner=[i for i,p in g['members'].items() if p['score']==best]);return
 if not gained or foul or pid not in players or sum(i in players for i in g['members'])<2:next_turn(g,players)
def public(g,players,pid):
 result=pool.public(g,players,pid);result['kind']='carrom';return result
