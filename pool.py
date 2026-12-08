"""Lightweight server-authoritative 2–4 player pocket-count pool."""
import math
W,H,R=800,400,11
POCKETS=((20,20),(400,14),(780,20),(20,380),(400,386),(780,380))

def create(host,name):
 return {'kind':'pool','host':host,'phase':'lobby','members':{host:{'name':name,'score':0}},'turn':None,'balls':[], 'animating':False,'winner':[],'notice':'Har turn ek shot. Sabse zyada balls wins.'}
def add(g,pid,name):
 if g['phase']!='lobby' or pid in g['members'] or len(g['members'])>=4:return False
 g['members'][pid]={'name':name,'score':0};return True
def rack():
 balls=[{'n':0,'x':190.,'y':200.,'p':False}];n=1
 for col in range(5):
  for row in range(col+1):
   balls.append({'n':n,'x':570+col*19.3,'y':200+(row-col/2)*22.2,'p':False});n+=1
 return balls
def start(g,players):
 ids=[i for i in g['members'] if i in players]
 if len(ids)<2:return False
 for p in g['members'].values():p['score']=0
 g.update(phase='playing',turn=ids[0],balls=rack(),animating=False,winner=[],notice='Aim karo, drag karke release karo.');return True

def next_turn(g,players):
 ids=list(g['members']);active=[i for i in ids if i in players]
 if len(active)<2:g.update(phase='finished',turn=None,winner=[],notice='Not enough players. Game ended.');return
 pos=ids.index(g['turn']) if g['turn'] in ids else -1
 for j in range(1,len(ids)+1):
  i=ids[(pos+j)%len(ids)]
  if i in players:g['turn']=i;return

def calculate(balls,dx,dy,power):
 balls=[dict(b,vx=0.,vy=0.) for b in balls];speed=150+power*10;balls[0]['vx']=dx*speed;balls[0]['vy']=dy*speed
 frames=[]; pocketed=[];dt=1/120
 def frame():return [[round(b['x'],1),round(b['y'],1)] if not b['p'] else None for b in balls]
 frames.append(frame())
 for step in range(1200):
  moving=False
  for b in balls:
   if b['p']:continue
   b['x']+=b['vx']*dt;b['y']+=b['vy']*dt
   if any((b['x']-x)**2+(b['y']-y)**2<20**2 for x,y in POCKETS):b['p']=True;b['vx']=b['vy']=0.;pocketed.append(b['n']);continue
   if b['x']<R+20:b['x']=R+20;b['vx']=abs(b['vx'])*.84
   elif b['x']>W-R-20:b['x']=W-R-20;b['vx']=-abs(b['vx'])*.84
   if b['y']<R+20:b['y']=R+20;b['vy']=abs(b['vy'])*.84
   elif b['y']>H-R-20:b['y']=H-R-20;b['vy']=-abs(b['vy'])*.84
  for i,a in enumerate(balls):
   if a['p']:continue
   for b in balls[i+1:]:
    if b['p']:continue
    x=b['x']-a['x'];y=b['y']-a['y'];d2=x*x+y*y
    if d2>=4*R*R:continue
    d=math.sqrt(d2) if d2>1e-8 else .001;nx=x/d;ny=y/d;over=(2*R-d)*.5;a['x']-=nx*over;a['y']-=ny*over;b['x']+=nx*over;b['y']+=ny*over
    rel=(b['vx']-a['vx'])*nx+(b['vy']-a['vy'])*ny
    if rel<0:
     impulse=-rel*.96;a['vx']-=impulse*nx;a['vy']-=impulse*ny;b['vx']+=impulse*nx;b['vy']+=impulse*ny
  for b in balls:
   if b['p']:continue
   b['vx']*=.994;b['vy']*=.994
   if b['vx']**2+b['vy']**2<12:b['vx']=b['vy']=0.
   else:moving=True
  if step%6==5:frames.append(frame())
  if not moving:break
 for b in balls:b.pop('vx');b.pop('vy')
 return balls,frames,pocketed

def cue_return(balls):
 cue=balls[0]
 for x in range(170,61,-24):
  for y in range(200,351,25):
   if all(b['p'] or b['n']==0 or (b['x']-x)**2+(b['y']-y)**2>(R*2+2)**2 for b in balls):cue.update(x=float(x),y=float(y),p=False);return

def apply(g,pid,balls,pocketed,players):
 g['balls']=balls;n=sum(i!=0 for i in pocketed);g['members'][pid]['score']+=n
 if 0 in pocketed:cue_return(g['balls'])
 g['notice']=g['members'][pid]['name']+' ne '+str(n)+' ball'+('s' if n!=1 else '')+' pot ki'+(' · White wapas aayegi.' if 0 in pocketed else '.')
 if all(b['p'] for b in g['balls'][1:]):
  best=max(p['score'] for p in g['members'].values());g.update(phase='finished',turn=None,winner=[i for i,p in g['members'].items() if p['score']==best]);return
 next_turn(g,players)

def public(g,players,pid):
 return {'kind':'pool','host':g['host'],'phase':g['phase'],'members':[{'id':i,'name':p['name'],'score':p['score'],'connected':i in players} for i,p in g['members'].items()],'turn':g['turn'],'active':pid in g['members'],'balls':g['balls'],'animating':g['animating'],'winner':g['winner'],'notice':g['notice']}
