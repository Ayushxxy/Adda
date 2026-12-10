"""Real-time server-authoritative flick football; simulation is independent of FPS."""
import math,random,time
W,H=800,500
POSITIONS=((200,250),(600,250),(230,340),(570,160))
def start(g,ids):
 g.update(mode='live',turn=None,animating=False,teams=[0,0],shots=0,winner=[],notice='Sab ek saath khelo · Apni disc flick karo!')
 g['bodies']=[{'id':'ball','x':400.,'y':250.,'r':13,'out':False}]
 for n,pid in enumerate(ids):
  g['members'][pid]['team']=n%2
  x,y=POSITIONS[n];g['bodies'].append({'id':pid,'x':float(x),'y':float(y),'r':25,'out':False})
 g['_vel']={b['id']:[0.,0.] for b in g['bodies']};g['_cooldowns']={};g['_reset_until']=0.;g['_bot_due']={}
def reset_positions(g):
 for n,(pid,p) in enumerate(g['members'].items()):
  for b in g['bodies']:
   if b['id']==pid:b['x'],b['y']=map(float,POSITIONS[n])
 ball=g['bodies'][0];ball.update(x=400.,y=250.)
 for b in g['bodies']:g['_vel'][b['id']]=[0.,0.]
def kick(g,pid,dx,dy,power,now=None):
 now=time.monotonic() if now is None else now
 if g['phase']!='playing' or now<g.get('_reset_until',0) or pid not in g['members'] or now<g['_cooldowns'].get(pid,0):return False
 if not all(type(v) in (int,float) and math.isfinite(v) for v in (dx,dy,power)):return False
 mag=math.hypot(dx,dy)
 if not .01<=mag<=2 or not 10<=power<=100:return False
 if not any(b['id']==pid and not b['out'] for b in g['bodies']):return False
 speed=100+power*4.0;vel=g['_vel'][pid];vel[0]=dx/mag*speed;vel[1]=dy/mag*speed
 g['_cooldowns'][pid]=now+.45;g['shots']+=1;return True

def step(g,dt):
 bodies=g['bodies'];vel=g['_vel'];goal=None
 for b in bodies:
  if b.get('out'):continue
  v=vel[b['id']];b['x']+=v[0]*dt;b['y']+=v[1]*dt;r=b['r']
  lane=b['id']=='ball' and 170<b['y']<330
  if lane and (b['x']<35 or b['x']>765):goal=1 if b['x']<35 else 0;break
  if b['x']<35+r and not lane:b['x']=35+r;v[0]=abs(v[0])*.82
  elif b['x']>765-r and not lane:b['x']=765-r;v[0]=-abs(v[0])*.82
  if b['y']<25+r:b['y']=25+r;v[1]=abs(v[1])*.82
  elif b['y']>475-r:b['y']=475-r;v[1]=-abs(v[1])*.82
 if goal is not None:return goal
 for i,a in enumerate(bodies):
  if a.get('out'):continue
  for b in bodies[i+1:]:
   if b.get('out'):continue
   x=b['x']-a['x'];y=b['y']-a['y'];d=math.hypot(x,y);minimum=a['r']+b['r']
   if d>=minimum:continue
   if d<.001:x,y,d=1.,0.,1.
   nx,ny=x/d,y/d;over=(minimum-d)*.5;a['x']-=nx*over;a['y']-=ny*over;b['x']+=nx*over;b['y']+=ny*over
   va,vb=vel[a['id']],vel[b['id']];rel=(vb[0]-va[0])*nx+(vb[1]-va[1])*ny
   if rel<0:
    impulse=-rel*.92;va[0]-=impulse*nx;va[1]-=impulse*ny;vb[0]+=impulse*nx;vb[1]+=impulse*ny
 drag=.992**(dt*120)
 for b in bodies:
  v=vel[b['id']];v[0]*=drag;v[1]*=drag
  if v[0]*v[0]+v[1]*v[1]<12:v[0]=v[1]=0.
 return None

def bot_shot(g,pid,level,now):
 if now<g['_bot_due'].get(pid,0):return
 delay={'easy':2.4,'normal':1.7,'hard':1.2}[level];g['_bot_due'][pid]=now+delay
 ball=next((b for b in g['bodies'] if b['id']=='ball'),None);own=next((b for b in g['bodies'] if b['id']==pid and not b['out']),None)
 if not ball or not own:return
 team=g['members'][pid]['team'];direction=1 if team==0 else -1
 # Plan the contact from the ball toward the opposing goal, rather than chase blindly.
 gx=(765 if team==0 else 35)-ball['x'];gy=250-ball['y'];length=max(1.,math.hypot(gx,gy));ux,uy=gx/length,gy/length
 ox=own['x']-ball['x'];oy=own['y']-ball['y'];behind=ox*ux+oy*uy
 lateral=abs(ox*uy-oy*ux);distance=math.hypot(ox,oy)
 if behind < -24 and lateral < 24 and distance < 135:
  tx=ball['x']+ux*90;ty=ball['y']+uy*90
 else:
  tx=ball['x']-ux*58;ty=ball['y']-uy*58
  # When in front, move around the ball instead of pushing it toward our own goal.
  if behind>0 and distance<100:
   side=1 if ox*uy-oy*ux>=0 else -1;tx=ball['x']-ux*55+uy*side*55;ty=ball['y']-uy*55-ux*side*55
 tx=max(60,min(740,tx));ty=max(50,min(450,ty))
 angle=math.atan2(ty-own['y'],tx-own['x'])+random.gauss(0,{'easy':.55,'normal':.20,'hard':.045}[level]);kick(g,pid,math.cos(angle),math.sin(angle),{'easy':55,'normal':75,'hard':90}[level],now)
