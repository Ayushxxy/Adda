"""Turn-based 2–4 player archery. Server calculates shots and points."""
import math
import secrets

def create(host,name):
 return {'kind':'archery','host':host,'phase':'lobby','members':{host:{'name':name,'score':0,'shots':[]}},'turn':None,'round':0,'total_rounds':3,'queue':[],'winner':[],'last_shot':None,'animating':False,'wind':0}
def add(g,pid,name):
 if g['phase']!='lobby' or pid in g['members'] or len(g['members'])>=4:return False
 g['members'][pid]={'name':name,'score':0,'shots':[]};return True
def start(g,players):
 ids=[i for i in g['members'] if i in players]
 if len(ids)<2:return False
 g['phase']='playing';g['round']=1;g['queue']=[(r,i) for r in range(1,g['total_rounds']+1) for i in ids];g['winner']=[];g['last_shot']=None;advance(g,players);return True
def advance(g,players):
 if len([i for i in g['members'] if i in players])<2:
  g['phase']='finished';g['turn']=None;g['winner']=[];g['reason']='not_enough';return
 while g['queue'] and g['queue'][0][1] not in players:g['queue'].pop(0)
 if not g['queue']:
  g['phase']='finished';g['turn']=None;g['reason']='complete';best=max(x['score'] for x in g['members'].values());g['winner']=[i for i,p in g['members'].items() if p['score']==best];return
 g['round'],g['turn']=g['queue'].pop(0);g['wind']=secrets.randbelow(9)-4
def shoot(g,pid,x,y,power):
 if g['phase']!='playing' or g['turn']!=pid or g['animating']:return None
 if not all(type(v) in (float,int) and math.isfinite(v) for v in (x,y,power)):return None
 if not (-6<=x<=6 and -6<=y<=6 and 0<=power<=100):return None
 actual_x=x+g.get('wind',0)*.05;actual_y=y+.04+(100-power)*.002;r=math.hypot(actual_x,actual_y)
 points=10 if r<=.2 else 8 if r<=.4 else 6 if r<=.6 else 4 if r<=.8 else 2 if r<=1 else 0
 shot={'player':pid,'x':actual_x,'y':actual_y,'aim_x':x,'aim_y':y,'wind':g.get('wind',0),'points':points,'power':power,'duration':round(.5+(100-power)*.0075,3)};g['last_shot']=shot;g['members'][pid]['score']+=points;g['members'][pid]['shots'].append(points);g['animating']=True;return shot
def public(g,players,pid):
 return {'kind':'archery','host':g['host'],'phase':g['phase'],'members':[{'id':i,'name':p['name'],'score':p['score'],'shots':p['shots'],'connected':i in players} for i,p in g['members'].items()],'active':pid in g['members'],'turn':g['turn'],'round':g['round'],'total_rounds':g['total_rounds'],'last_shot':g['last_shot'],'winner':g['winner'],'reason':g.get('reason',''),'animating':g['animating'],'wind':g.get('wind',0)}
