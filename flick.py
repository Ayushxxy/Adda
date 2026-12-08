"""Server-authoritative turn-based Pen Fight and Flick Football."""
import math
import random
W,H=800,500
PENS=[('Classic Blue','#3278c6'),('Jet Black','#303644'),('Red Rocket','#e04e59'),('Gold Boss','#d3a632'),('Mint','#37a88b'),('Violet','#8759bc')]
def create(kind,host,name):
 return {'kind':kind,'host':host,'phase':'lobby','members':{host:{'name':name,'score':0,'pen':0}},'turn':None,'bodies':[],'winner':[],'animating':False,'notice':'2–4 dost join karo.','shots':0,'teams':[0,0],'mode':'','target':2}
def add(g,pid,name):
 if g['phase']!='lobby' or pid in g['members'] or len(g['members'])>=4:return False
 g['members'][pid]={'name':name,'score':0,'pen':len(g['members'])%len(PENS)};return True
def start(g,players):
 ids=[i for i in g['members'] if i in players]
 if len(ids)<2:return False
 for i in ids:g['members'][i]['score']=0
 g.update(phase='playing',turn=ids[0],winner=[],animating=False,shots=0,teams=[0,0])
 if g['kind']=='penfight':
  pos=[(240,200),(560,300),(560,200),(240,300)]
  g['bodies']=[{'id':i,'x':pos[n][0],'y':pos[n][1],'r':23,'out':False,'angle':n*.9} for n,i in enumerate(ids)];g['notice']='Do sides par wall hai; khuli sides se pen girao!'
 else:
  g['mode']='penalty' if len(ids)==3 else 'match';g['bodies']=[{'id':'ball','x':400.,'y':250.,'r':13,'out':False}]
  if g['mode']=='match':
   pos=[(200,250),(600,250),(230,340),(570,160)]
   for n,i in enumerate(ids):g['members'][i]['team']=n%2;g['bodies'].append({'id':i,'x':pos[n][0],'y':pos[n][1],'r':25,'out':False})
  else:
   g['bodies'][0].update(x=265.,y=250.);g['bodies'].append({'id':'keeper','x':680.,'y':250.,'r':27,'out':False})
  g['notice']='3 players: penalty challenge · '+str(g['target'])+' goals ka target.' if g['mode']=='penalty' else 'Apni disc flick karo, ball ko goal tak pahunchao!'
 return True
def next_turn(g,players):
 ids=list(g['members']);active=[i for i in ids if i in players and (g['kind']!='penfight' or any(b['id']==i and not b['out'] for b in g['bodies']))]
 if len(active)<2:
  g.update(phase='finished',turn=None,winner=active,notice='Game complete.');return
 n=ids.index(g['turn']) if g['turn'] in ids else -1
 for j in range(1,len(ids)+1):
  x=ids[(n+j)%len(ids)]
  if x in active:g['turn']=x;return

def calc(g,pid,dx,dy,power):
 bodies=[dict(x,vx=0.,vy=0.) for x in g['bodies']];chosen='ball' if g['kind']=='football' and g['mode']=='penalty' else pid
 for b in bodies:
  if b['id']==chosen:
   speed=(70+power*3.6) if g['kind']=='penfight' else ((130+power*4.5) if g['mode']=='penalty' else (110+power*3.2))
   b['vx']=dx*speed;b['vy']=dy*speed
 frames=[];goal=None
 def frame():return [[round(b['x'],1),round(b['y'],1),bool(b['out']),round(b.get('angle',0),2)] for b in bodies]
 frames.append(frame())
 for step in range(900):
  moving=False
  for b in bodies:
   if b['out']:continue
   b['x']+=b['vx']/120;b['y']+=b['vy']/120
   if g['kind']=='penfight':
    if b['x']<47 or b['x']>753:b.update(out=True,vx=0.,vy=0.);continue
    # The two long edges are rails; only the two short ends are open.
    if b['y']<47:b['y']=47;b['vy']=abs(b['vy'])*.75
    elif b['y']>453:b['y']=453;b['vy']=-abs(b['vy'])*.75
    b['angle']=b.get('angle',0)+(abs(b['vx'])+abs(b['vy']))*.00012
   else:
    r=b['r']
    if b['id']=='ball' and 170<b['y']<330 and (b['x']<35 or b['x']>765):goal=1 if b['x']<35 else 0;b['vx']=b['vy']=0.;break
    goal_lane=b['id']=='ball' and 170<b['y']<330
    if not goal_lane and b['x']<35+r:b['x']=35+r;b['vx']=abs(b['vx'])*.82
    elif not goal_lane and b['x']>765-r:b['x']=765-r;b['vx']=-abs(b['vx'])*.82
    if b['y']<25+r:b['y']=25+r;b['vy']=abs(b['vy'])*.82
    elif b['y']>475-r:b['y']=475-r;b['vy']=-abs(b['vy'])*.82
  if goal is not None:frames.append(frame());break
  for n,a in enumerate(bodies):
   if a['out']:continue
   for b in bodies[n+1:]:
    if b['out']:continue
    x=b['x']-a['x'];y=b['y']-a['y'];dist=math.hypot(x,y);minimum=a['r']+b['r']
    if dist>=minimum:continue
    if dist<.001:x,y,dist=1.,0.,1.
    nx,ny=x/dist,y/dist;over=(minimum-dist)/2;a['x']-=nx*over;a['y']-=ny*over;b['x']+=nx*over;b['y']+=ny*over
    rel=(b['vx']-a['vx'])*nx+(b['vy']-a['vy'])*ny
    if rel<0:
     impulse=-rel*.92;a['vx']-=impulse*nx;a['vy']-=impulse*ny;b['vx']+=impulse*nx;b['vy']+=impulse*ny
  for b in bodies:
   b['vx']*=.992;b['vy']*=.992
   if b['vx']**2+b['vy']**2<12:b['vx']=b['vy']=0.
   else:moving=True
  if step%6==5:frames.append(frame())
  if not moving:break
 for b in bodies:b.pop('vx');b.pop('vy')
 return bodies,frames,goal

def apply(g,pid,bodies,goal,players):
 g['bodies']=bodies;g['shots']+=1;ids=[i for i in g['members'] if i in players]
 if g['kind']=='penfight':
  alive=[b['id'] for b in bodies if not b['out'] and b['id'] in players]
  if len(alive)<=1:g.update(phase='finished',turn=None,winner=alive,notice='Last pen standing!');return
  g['notice']='Pen gira? Izzat bhi saath gayi.' if any(b['out'] for b in bodies) else 'Agla player, nishana sambhal ke.';next_turn(g,players);return
 if g['mode']=='penalty':
  if goal==0:g['members'][pid]['score']+=1
  g['notice']=g['members'][pid]['name']+(' ne goal maara! ⚽' if goal==0 else ' ka shot miss!')
  if g['shots']%len(ids)==0:
   best=max(g['members'][i]['score'] for i in ids);leaders=[i for i in ids if g['members'][i]['score']==best]
   if best>=g['target'] and len(leaders)==1:
    g.update(phase='finished',turn=None,winner=leaders);return
   if best>=g['target']:g['notice']='Tie! Sabko ek aur penalty milegi.'
  g['bodies'][0].update(x=265.,y=250.);g['bodies'][1].update(x=680.,y=random.choice([200.,250.,300.]));next_turn(g,players);return
 if goal is not None:
  g['teams'][goal]+=1;g['notice']=('Blue' if goal==0 else 'Red')+' team ka GOAL! ⚽'
  if g['teams'][goal]>=g['target']:
   g.update(phase='finished',turn=None,winner=[i for i in ids if g['members'][i].get('team')==goal]);return
  g['bodies'][0].update(x=400.,y=250.)
  positions=[(200,250),(600,250),(230,340),(570,160)]
  for n,i in enumerate(ids):
   for b in g['bodies']:
    if b['id']==i:b.update(x=positions[n][0],y=positions[n][1])
 else:g['notice']='Agla flick!';
 next_turn(g,players)
def public(g,players,pid):
 return {'kind':g['kind'],'host':g['host'],'phase':g['phase'],'members':[{'id':i,'name':p['name'],'pen':p.get('pen',0),'score':p.get('score',0),'team':p.get('team'),'connected':i in players} for i,p in g['members'].items()],'active':pid in g['members'],'turn':g['turn'],'bodies':g['bodies'],'winner':g['winner'],'notice':g['notice'],'animating':g['animating'],'mode':g['mode'],'teams':g['teams'],'shots':g['shots'],'target':g['target'],'pens':PENS}
