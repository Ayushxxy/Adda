"""Small server-authoritative arcade games. Coordinates use a unit square."""
import math, random, time
KINDS=('dragrace','slap','pingpong')
def create(kind,host,name):
 return {'kind':kind,'host':host,'phase':'lobby','members':{host:{'name':name,'score':0}},'winner':[],'notice':'2–4 players','round':0,'pair':[],'scores':{},'chat':[],'vote':None,'target':11}
def add(g,pid,name):
 if g['phase']!='lobby' or pid in g['members'] or len(g['members'])>=4:return False
 g['members'][pid]={'name':name,'score':0};return True
def start(g,players):
 ids=[i for i in g['members'] if i in players]
 if len(ids)<2:return False
 g.update(phase='playing',winner=[],round=0,notice='',_endtime=0,_last_input={},_bot_due={});now=time.monotonic()
 if g['kind']=='dragrace':
  g.update(_start=now+3,racers={i:{'distance':0.,'speed':0.,'gear':1,'boost':False,'finished':False} for i in ids},finish_order=[],notice='Ready! Shift in the green zone.')
 else:
  g.update(_queue=ids[:],_next=[],pair=[],scores={},_winner_pair=None);next_pair(g,now)
 return True
def next_pair(g,now):
 queue=g['_queue'];nxt=g['_next']
 if len(queue)==1 and not nxt: g['winner']=queue[:];g['phase']='finished';g['notice']='Tournament complete!';return
 if len(queue)==1:nxt.append(queue.pop(0))
 if not queue:
  g['_queue']=nxt[:];g['_next']=[];queue=g['_queue']
 if len(queue)<2:
  if queue:g['winner']=queue[:];g['phase']='finished'
  return
 g['pair']=[queue.pop(0),queue.pop(0)];g['round']+=1;g['scores']={i:0 for i in g['pair']};g['_start']=now+2.;g['_last_input']={};g['_bot_due']={};g['notice']='Next match!'
 if g['kind']=='slap':g['hp']={i:100 for i in g['pair']};g['turn']=g['pair'][0];g['_turn_start']=now+2
 else:g.update(paddles={i:.5 for i in g['pair']},ball={'x':.5,'y':.5,'vx':.19,'vy':.58},_serve=now+2)
def pair_win(g,winner,now):
 g['_next'].append(winner);g['notice']=g['members'][winner]['name']+' wins the round!';g['_winner_pair']=winner;g['_endtime']=now+1.4

def act(g,pid,action,value=None,now=None,latency=0.):
 now=time.monotonic() if now is None else now
 if g['phase']!='playing' or pid not in g['members'] or now<g.get('_start',0) or g.get('_endtime'):return False
 if g['kind']=='dragrace':
  r=g['racers'].get(pid)
  if not r or r['finished']:return False
  if action=='boost' and not r['boost']:r['boost']=True;r['boost_until']=now+2.;r['speed']+=10;return True
  if action=='shift' and r['gear']<5 and now-g['_last_input'].get(pid,0)>.18:
   # Peak engine rev lies near the upper end of each gear's speed range.
   cap=25+r['gear']*12;estimated_speed=max(0.,r['speed']-min(.12,max(0.,latency))*15);quality=max(0.,1.-abs(estimated_speed-(cap-3))/12.);r['speed']=max(5.,r['speed']-(1-quality)*8);r['gear']+=1;r['last_quality']=round(quality,2);g['_last_input'][pid]=now;return True
 if pid not in g['pair']:return False
 if g['kind']=='slap' and action=='slap' and g['turn']==pid:
  if now<g['_turn_start']:return False
  observed=max(g['_turn_start'],now-min(.12,max(0.,latency)));meter=(math.sin((observed-g['_turn_start'])*3.3)+1)/2;damage=8+round(27*(1-abs(meter-.82)/.82)) if meter<=.82 else 8+round(27*(1-(meter-.82)/.18));damage=max(8,min(35,damage));other=next(i for i in g['pair'] if i!=pid);g['hp'][other]=max(0,g['hp'][other]-damage);g['notice']=g['members'][pid]['name']+' slapped · '+str(damage);g['impact']=g.get('impact',0)+1
  if g['hp'][other]<=0:pair_win(g,pid,now)
  else:g['turn']=other;g['_turn_start']=now+.65
  return True
 if g['kind']=='pingpong' and action=='paddle' and type(value) in (int,float) and math.isfinite(value):
  # Limit network updates but permit simultaneous independent players.
  if now-g['_last_input'].get(pid,0)<.012:return False
  g['_last_input'][pid]=now;g['paddles'][pid]=max(.08,min(.92,value));return True
 return False

def tick(g,players,dt,now):
 if g['phase']!='playing':return
 ids=[i for i in g['members'] if i in players]
 if len(ids)<2:g.update(phase='finished',winner=ids,notice='Not enough players.');return
 if g['kind']!='dragrace':
  if any(i not in players for i in g['pair']):
   alive=[i for i in g['pair'] if i in players]
   if alive and not g.get('_endtime'):pair_win(g,alive[0],now)
   elif not alive and not g.get('_endtime'):g['_endtime']=now
  if g.get('_endtime'):
   if now>=g['_endtime']:
    g['_queue']=[i for i in g['_queue'] if i in players];g['_next']=[i for i in g['_next'] if i in players];g['_endtime']=0;next_pair(g,now)
   return
 if now<g['_start']:return
 for pid in ids:
  if not players[pid].get('bot'):continue
  level=players[pid].get('difficulty','normal');delay={'easy':.8,'normal':.35,'hard':.15}[level]
  if now<g['_bot_due'].get(pid,0):continue
  g['_bot_due'][pid]=now+delay
  if g['kind']=='dragrace':
   r=g['racers'][pid];cap=25+r['gear']*12
   if r['speed']>=cap-({'easy':9,'normal':5,'hard':3}[level]):act(g,pid,'shift',now=now)
   if r['distance']>400 and not r['boost']:act(g,pid,'boost',now=now)
  elif pid in g['pair'] and g['kind']=='slap' and g['turn']==pid and now>g['_turn_start']+.1:
   meter=(math.sin((now-g['_turn_start'])*3.3)+1)/2
   if meter>({'easy':.5,'normal':.7,'hard':.78}[level]):act(g,pid,'slap',now=now)
  elif pid in g['pair'] and g['kind']=='pingpong':
   target=g['ball']['x']+random.uniform(-1,1)*{'easy':.16,'normal':.07,'hard':.018}[level];act(g,pid,'paddle',target,now)
 if g['kind']=='dragrace':
  for i in ids:
   r=g['racers'][i]
   if r['finished']:continue
   cap=25+r['gear']*12+(12 if now<r.get('boost_until',0) else 0);r['speed']=min(cap,r['speed']+dt*15);r['distance']+=r['speed']*dt
   if r['distance']>=900:r['distance']=900;r['finished']=True;g['finish_order'].append(i)
  if g['finish_order']:
   g.update(phase='finished',winner=[g['finish_order'][0]],notice='Finish!')
 elif g['kind']=='pingpong' and now>=g['_serve']:
  ball=g['ball'];ball['x']+=ball['vx']*dt;ball['y']+=ball['vy']*dt
  if ball['x']<.04:ball['x']=.04;ball['vx']=abs(ball['vx'])
  if ball['x']>.96:ball['x']=.96;ball['vx']=-abs(ball['vx'])
  for index,pid in enumerate(g['pair']):
   hit=(index==0 and ball['y']<=.08 and ball['vy']<0) or (index==1 and ball['y']>=.92 and ball['vy']>0)
   if not hit:continue
   if abs(ball['x']-g['paddles'][pid])<.14:
    ball['y']=.081 if index==0 else .919;ball['vy']=-ball['vy']*1.025;ball['vy']=max(-1.0,min(1.0,ball['vy']));ball['vx']=max(-.55,min(.55,ball['vx']+(ball['x']-g['paddles'][pid])*1.5))
   else:
    scorer=g['pair'][1-index];g['scores'][scorer]+=1
    if g['scores'][scorer]>=g['target']:pair_win(g,scorer,now);return
    g['ball']={'x':.5,'y':.5,'vx':random.choice([-.19,.19]),'vy':.58 if index==0 else -.58};g['_serve']=now+1.;return

def public(g,players,pid):
 d={k:v for k,v in g.items() if not k.startswith('_') and k not in ('members','chat','vote')};d['members']=[{'id':i,'name':p['name'],'score':p.get('score',0),'connected':i in players} for i,p in g['members'].items()];d['active']=pid in g['members'];d['ping_ms']=round(players.get(pid,{}).get('_rtt',0)*1000);d['countdown']=max(0.,g.get('_start',0)-time.monotonic());d['serve_in']=max(0.,g.get('_serve',0)-time.monotonic());d['meter']=(math.sin((time.monotonic()-g.get('_turn_start',0))*3.3)+1)/2 if g.get('kind')=='slap' and g.get('phase')=='playing' else 0;return d
