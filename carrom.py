"""Carrom physics, 2–4 player simplified scoring. Board dimensions 600×600."""
import math
W=600; R=12; STRIKER_R=16
POCKETS=((32,32),(568,32),(32,568),(568,568))
def rack(count=18):
 # Compact hexagonal rack: striker, queen, then one piece per owner per round.
 coins=[{'n':0,'x':300.,'y':510.,'p':False}, {'n':1,'x':300.,'y':300.,'p':False}]
 coords=[]
 for row in range(-7,8):
  for col in range(-7,8):
   x=25.5*(col+row*.5);y=25.5*math.sqrt(3)/2*row
   if abs(x)+abs(y)<.01:continue
   coords.append((x*x+y*y,x,y))
 coords.sort()
 for _,x,y in coords[:count]:coins.append({'n':len(coins),'x':300+x,'y':300+y,'p':False})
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
 g=pool.create(host,name);g.update(kind='carrom',coin_count=9,notice='Apne colour ka coin tumhara point. Queen cover karni hai.');return g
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
 ids=[i for i in g['members'] if i in players];side_plan={2:[0,2],3:[0,1,3],4:[0,1,2,3]}[len(ids)]
 for i,side in zip(ids,side_plan):g['members'][i]['side']=side;g['members'][i]['due']=0
 g['balls']=rack(len(ids)*g.get('coin_count',9))
 for idx,coin in enumerate(g['balls'][2:]):coin['owner']=ids[idx%len(ids)]
 g['queen_pending']=None;g['queen_owner']=None
 place_striker(g);g['notice']='Apne colour ka coin tumhara point · Queen cover karo · Striker foul par goti wapas.';return True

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
 # Adda house rules: queen requires an own-colour coin on the NEXT shot.
 # This is deliberately not a full ICF implementation (2–4 colours and
 # configurable coin count are Adda-specific).
 g['balls']=balls;foul=0 in pocketed;old_pending=g.get('queen_pending');queen=1 in pocketed
 member=g['members'][pid];own=0;returned_last=False
 for ball in balls[2:]:
  if ball.get('owner') not in g['members']:ball['p']=True
 # Score legal pocketed coins; on striker foul return shooter's coins from this shot.
 for n in pocketed:
  if n<2 or n>=len(balls):continue
  ball=balls[n];owner=ball.get('owner')
  if owner not in g['members']:continue
  m=g['members'][owner]
  if (foul and owner==pid) or m.get('due',0)>0:
   if m.get('due',0)>0 and not (foul and owner==pid):m['due']-=1
   respot(balls,ball)
  else:
   m['score']+=1
   if owner==pid:own+=1
 if foul:
  previous=[b for b in balls[2:] if b.get('owner')==pid and b['p']]
  if previous:
   if respot(balls,previous[-1]):member['score']=max(0,member['score']-1)
  else:member['due']=member.get('due',0)+1
 if old_pending==pid:
  if own and not foul:g['queen_owner']=pid;member['score']+=2
  else:respot(balls,balls[1])
  g['queen_pending']=None
 if queen:
  if foul:respot(balls,balls[1]);g['queen_pending']=None
  else:g['queen_pending']=pid;g['queen_owner']=None
 # No player may run out of cover pieces while the queen is unconfirmed.
 if not g.get('queen_owner'):
  for owner in g['members']:
   coins=[b for b in balls[2:] if b.get('owner')==owner]
   if not coins or any(not b['p'] for b in coins):continue
   candidates=[balls[n] for n in pocketed if n>=2 and n<len(balls) and balls[n].get('owner')==owner and balls[n]['p']]
   if not candidates:continue
   coin=candidates[-1]
   if respot(balls,coin):
    g['members'][owner]['score']=max(0,g['members'][owner]['score']-1)
    if owner==pid:own=max(0,own-1)
    returned_last=True
 active=[i for i in g['members'] if i in players]
 if g.get('queen_owner') and len(active)>=2:
  cleared=[i for i in active if not any(not b['p'] and b.get('owner')==i for b in balls[2:])]
  if cleared:
   g.update(phase='finished',turn=None,winner=cleared,notice='Colour clear aur queen covered — game complete!');return
 name=member['name']
 if foul:msg='Striker foul: goti wapas.'
 elif g.get('queen_pending')==pid:msg='Queen pocket! Agle shot mein apni goti se cover karo.'
 elif returned_last:msg='Pehle queen daalo, phir last goti. Last goti wapas.'
 elif old_pending==pid and g.get('queen_owner')==pid:msg='Queen covered!'
 elif old_pending==pid:msg='Cover miss — queen wapas.'
 elif own:msg='Apni goti: extra turn!'
 else:msg='Turn over.'
 g['notice']=name+' · '+msg
 if (not own and not (queen and not foul)) or foul or pid not in players or len(active)<2:next_turn(g,players)
 else:place_striker(g)

def public(g,players,pid):
 result=pool.public(g,players,pid);result['kind']='carrom';result['coin_count']=g.get('coin_count',9);result['my_side']=g['members'].get(pid,{}).get('side',0)
 for item in result['members']:item['side']=g['members'][item['id']].get('side',0)
 return result
