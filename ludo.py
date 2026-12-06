"""Four-seat server-authoritative Ludo. Positions: -1 base, 0..50 track, 51..55 home lane, 56 finished."""
import secrets
COLORS=('red','green','yellow','blue')
SAFE={0,8,13,21,26,34,39,47}

def create(host,name):
 return {'kind':'ludo','host':host,'phase':'lobby','members':{host:{'name':name,'color':'red','tokens':[-1]*4}},'turn':None,'dice':None,'last_dice':None,'consecutive_sixes':0,'winner':None,'notice':'Join karke game shuru karo.','legal':[]}
def add(g,pid,name):
 if g['phase']!='lobby' or pid in g['members'] or len(g['members'])>=4:return False
 used={p['color'] for p in g['members'].values()}; color=next(c for c in COLORS if c not in used)
 g['members'][pid]={'name':name,'color':color,'tokens':[-1]*4};return True
def start(g,players):
 members=[i for i in g['members'] if i in players]
 if len(members)<2:return False
 g['phase']='playing';g['turn']=members[0];g['dice']=None;g['last_dice']=None;g['consecutive_sixes']=0;g['winner']=None;g['legal']=[];g['notice']=g['members'][members[0]]['name']+' ki turn';return True
def next_turn(g,players):
 ids=list(g['members']);active=[i for i in ids if i in players]
 if len(active)<2:
  g['phase']='finished';g['winner']=None;g['turn']=None;g['dice']=None;g['legal']=[];g['notice']='Not enough players. Game ended.';return
 old=ids.index(g['turn']) if g['turn'] in ids else -1
 for step in range(1,len(ids)+1):
  candidate=ids[(old+step)%len(ids)]
  if candidate in players:g['turn']=candidate;break
 g['dice']=None;g['legal']=[];g['consecutive_sixes']=0

def legal_moves(p,dice):
 return [i for i,pos in enumerate(p['tokens']) if (pos==-1 and dice==6) or (0<=pos<56 and pos+dice<=56)]
def roll(g,pid,players,dice=None):
 if g['phase']!='playing' or g['turn']!=pid or g['dice'] is not None:return False
 d=dice if dice is not None else secrets.randbelow(6)+1
 if d not in range(1,7):return False
 g['last_dice']=d;g['consecutive_sixes']=g['consecutive_sixes']+1 if d==6 else 0
 name=g['members'][pid]['name']
 if g['consecutive_sixes']>=3:
  next_turn(g,players);g['notice']=name+' ne teen 6 roll kiye. Turn over.';return True
 moves=legal_moves(g['members'][pid],d)
 if not moves:
  if d==6:g['notice']=name+' rolled 6. Roll again.';g['dice']=None;g['legal']=[]
  else:next_turn(g,players);g['notice']=name+' rolled '+str(d)+'. No move possible.'
  return True
 g['dice']=d;g['legal']=moves;g['notice']=name+' rolled '+str(d)+'. Token choose karo.';return True

def move(g,pid,index,players):
 if g['phase']!='playing' or g['turn']!=pid or type(index)!=int or index not in g['legal'] or g['dice'] is None:return False
 p=g['members'][pid];d=g['dice'];pos=p['tokens'][index];new=0 if pos==-1 else pos+d;p['tokens'][index]=new
 captured=False; seat=COLORS.index(p['color']);absolute=(seat*13+new)%52 if 0<=new<=50 else None
 if absolute is not None and absolute not in SAFE:
  for opid,op in g['members'].items():
   if opid==pid:continue
   offset=COLORS.index(op['color'])*13
   for i,other in enumerate(op['tokens']):
    if 0<=other<=50 and (offset+other)%52==absolute:op['tokens'][i]=-1;captured=True
 if all(x==56 for x in p['tokens']):
  g['phase']='finished';g['winner']=pid;g['turn']=None;g['dice']=None;g['legal']=[];g['notice']=p['name']+' wins!';return True
 extra=d==6 or captured or new==56
 g['dice']=None;g['legal']=[]
 if extra:g['notice']=p['name']+(' captured a token! Roll again.' if captured else ' gets another turn!')
 else:next_turn(g,players);g['notice']=p['name']+' moved. Next turn.'
 return True

def public(g,players,pid):
 return {'kind':'ludo','host':g['host'],'phase':g['phase'],'members':[{'id':i,'name':p['name'],'color':p['color'],'tokens':p['tokens'][:],'connected':i in players} for i,p in g['members'].items()], 'active':pid in g['members'],'turn':g['turn'],'dice':g['dice'],'last_dice':g['last_dice'],'legal':g['legal'][:] if pid==g['turn'] and not g.get('animating') else [],'animating':bool(g.get('animating')),'winner':g['winner'],'notice':g['notice']}
