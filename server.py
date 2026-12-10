import asyncio, os, random, secrets, time
from pathlib import Path
from aiohttp import web
import ludo
import archery
import pool
import carrom
import story
import ulta
import halfdraw
import flick
import football_live
import arcade
import math

WORDS={'easy': ['Apple', 'Banana', 'Mango', 'Watermelon', 'Pizza', 'Burger', 'Cake', 'Ice Cream', 'Samosa', 'Egg', 'Carrot', 'Coconut', 'Sun', 'Moon', 'Star', 'Cloud', 'Rainbow', 'Tree', 'Flower', 'Mountain', 'Fish', 'Cat', 'Dog', 'Elephant', 'Butterfly', 'Bird', 'Snake', 'Rabbit', 'House', 'Car', 'Bus', 'Train', 'Bicycle', 'Boat', 'Airplane', 'Rocket', 'Umbrella', 'Key', 'Lock', 'Clock', 'Phone', 'Camera', 'Television', 'Headphones', 'Guitar', 'Book', 'Pencil', 'Scissors', 'Ball', 'Kite'], 'hard': ['Volcano', 'Robot', 'Helicopter', 'Telescope', 'Lighthouse', 'Penguin', 'Octopus', 'Dinosaur', 'Pirate', 'Astronaut', 'Castle', 'Dragon', 'Turtle', 'Peacock', 'Monkey', 'Crab', 'Giraffe', 'Shark', 'Owl', 'Spider', 'Dolphin', 'Kangaroo', 'Camel', 'Lion', 'Bee', 'Ant', 'Crocodile', 'Jellyfish', 'Pineapple', 'Popcorn', 'Cupcake', 'Sandwich', 'Toothbrush', 'Backpack', 'Laptop', 'Microphone', 'Keyboard', 'Printer', 'Alarm Clock', 'Suitcase', 'Fan', 'Bed', 'Chair', 'Glasses', 'Candle', 'Gift', 'Crown', 'Balloon', 'Bat', 'Light Bulb'], 'very hard': ['Traffic Jam', 'Time Machine', 'Solar System', 'Roller Coaster', 'Haunted House', 'Flying Carpet', 'Space Station', 'Black Hole', 'Shooting Star', 'Tug of War', 'Hide and Seek', 'School Bus', 'Birthday Party', 'Magic Wand', 'Treasure Map', 'Video Call', 'Selfie Stick', 'Wedding Cake', 'Rain Dance', 'Superhero', 'Ghost Train', 'Hot Air Balloon', 'Ice Skating', 'Tennis Match', 'Cricket Match', 'Fishing Boat', 'Sand Castle', 'Jungle Safari', 'Space Suit', 'Alien Invasion', 'Sleeping Beauty', 'Broken Heart', 'Rock Paper Scissors', 'Traffic Police', 'Monkey King', 'Flying Saucer', 'Mountain Climber', 'Underwater City', 'Fire Breathing Dragon', 'Lost Key', 'Power Cut', 'Gold Medal', 'Pirate Ship', 'Water Gun', 'School Picnic', 'Ghost Hunter', 'Robot Dance', 'Magic Show', 'Tea Party', 'Rainy Day']}
assert all(len(x)==50 for x in WORDS.values())
players={}; game=None
night={'matches':[],'names':{}}
NIGHT_GAMES={'draw':'Draw & Guess','ludo':'Ludo','archery':'Archery','pool':'Pool','carrom':'Carrom','story':'Kahani Ki Maa Behen','ulta':'Ulta Samjhaao','halfdraw':'Aadhi Drawing','penfight':'Pen Fight','football':'Flick Football','dragrace':'Neon Drag Race','slap':'Slap Arena','pingpong':'Ping Pong'}
STAKES=['Main sabka beta hoon','Mohalle ka Champion','Kismat ka Maara','Shaant Shikari']
TIE_LINES=['BKL tum gareeb hi maroge, ek game khel lo chupchaap!','Itni diversity votes mein, game kab kheloge mere laalo?','Vote bhi tie? Izzat ka postmortem toh pehle hi ho gaya.','Ek game choose kar lo bhai, viva nahi chal raha.']
TITLES=['','Mohalle ka Champion','Bahana Mantri','Aakhri Over ka Khiladi','Kismat ka Maara','Chai pe Charcha','Shaant Shikari','Raat ka Ustaad']
ENTRY_LINES=['{name} aa gaya! Haarne ke naye bahane taiyaar rakho.','Breaking news: {name} ne bhi aaj chain se jeene ka plan cancel kar diya.','{name} ki entry! Scoreboard ab gawah banega.','Darwaza kholo, {name} apni jeet ke jhoothe vaade leke aa gaya.','{name} aa gaya. Chai mangao, kalesh shuru karo.']
COLORS=['#17212f','#f04770','#ff9b42','#f5c542','#36b78b','#4787eb','#9263d6','#ffffff']

def clean(s): return ' '.join(str(s).split())
def norm(s): return clean(s).casefold()
async def send(p,d):
 if p.get('bot'):return
 try: await p['ws'].send_json(d)
 except (ConnectionError,RuntimeError): pass
async def broadcast(d): await asyncio.gather(*(send(p,d) for p in list(players.values())),return_exceptions=True)
def player_state(pid):
 p=players[pid]; result={'type':'state','players':[{'id':i,'name':q['name'],'title':q.get('penalty_title') or q.get('title',''),'bot':bool(q.get('bot')),'difficulty':q.get('difficulty','')} for i,q in players.items()],'game':None,'night_matches':len(night['matches'])}
 if not game:return result
 if game.get('kind') in ('ludo','archery','pool','carrom','story','ulta','halfdraw','penfight','football','dragrace','slap','pingpong'):
  result['game']=({'ludo':ludo.public,'archery':archery.public,'pool':pool.public,'carrom':carrom.public,'story':story.public,'ulta':ulta.public,'halfdraw':halfdraw.public,'penfight':flick.public,'football':flick.public,'dragrace':arcade.public,'slap':arcade.public,'pingpong':arcade.public}[game['kind']])(game,players,pid);result['game']['chat']=game.get('chat',[]);result['game']['vote']=game.get('vote');result['game']['challenge']=game.get('challenge');result['game']['next_challenge']=game.get('next_challenge');result['game']['bots']=[{'id':i,'name':players[i]['name'],'difficulty':players[i]['difficulty']} for i in game['members'] if i in players and players[i].get('bot')];return result
 g=game; active=pid in g['members']; drawer=pid==g.get('drawer'); hint=''
 if g['phase']=='drawing':
  remaining=max(0,g['deadline']-time.time()); letters=[i for i,c in enumerate(g['word']) if c.isalpha()]; amount=len(letters) if remaining<=1 else min(max(0,len(letters)-1),int(len(letters)*max(0,60-remaining)/60)); reveal=set(g['hint_order'][:amount]);hint=''.join(c if (not c.isalpha() or i in reveal) else '_' for i,c in enumerate(g['word']))
 result['game']={'host':g['host'],'phase':g['phase'],'rounds':g['rounds'],'round':g.get('round',0),'members':[{'id':i,'name':x['name'],'score':x['score'],'connected':i in players,'guessed':i in g['guessed']} for i,x in g['members'].items()],'drawer':g.get('drawer'),'deadline':g.get('deadline'),'options':g['options'] if drawer and g['phase']=='choosing' else [],'word':g['word'] if drawer and g['phase']=='drawing' else '', 'hint':hint,'used':len(g['used']),'strokes':g['strokes'] if g['phase']=='drawing' else [],'active':active,'end_reason':g.get('end_reason',''),'chat':g.get('chat',[]),'vote':g.get('vote'),'challenge':g.get('challenge'),'next_challenge':g.get('next_challenge')}
 return result
def record_match(g):
 if not g or g.get('_night_recorded') or g.get('phase')!='finished':return
 g['_night_recorded']=True;kind=g.get('kind','draw');members=g['members']
 if kind=='draw':
  if g.get('end_reason')!='complete' or not members:return
  best=max(p.get('score',0) for p in members.values());winners=[i for i,p in members.items() if p.get('score',0)==best]
 elif kind=='ludo':winners=[g['winner']] if g.get('winner') else []
 else:winners=g.get('winner',[])
 if not winners:return
 ids=list(members)
 for i,p in members.items():night['names'][i]=p['name']
 challenge=g.get('challenge');result=''
 if challenge and challenge.get('status')=='accepted':
  a,b=challenge['from'],challenge['to'];winner=None
  if a in members and b in members:
   if (a in winners)!=(b in winners):winner=a if a in winners else b
   elif kind!='ludo':
    x,y=members[a].get('score',0),members[b].get('score',0)
    if x!=y:winner=a if x>y else b
   else:
    x=sum(max(0,t+1) for t in members[a]['tokens']);y=sum(max(0,t+1) for t in members[b]['tokens'])
    if x!=y:winner=a if x>y else b
   if winner:
    loser=b if winner==a else a;result=members[loser]['name']+' ne challenge haara: '+challenge['stake']
    if loser in players:players[loser]['penalty_title']=challenge['stake']
   else:result='Challenge draw — dono ki izzat bach gayi.'
  else:result='Challenge cancel: ek player nikal gaya.'
  challenge['result']=result;challenge['status']='settled'
 night['matches'].append({'game':NIGHT_GAMES.get(kind,kind),'members':ids,'winners':list(winners),'challenge':result})

def night_summary():
 scores={i:{'name':name,'played':0,'wins':0,'ties':0,'losses':0} for i,name in night['names'].items()}
 for m in night['matches']:
  for i in m['members']:
   if i not in scores:continue
   p=scores[i];p['played']+=1
   if i in m['winners']:
    if len(m['winners'])>1:p['ties']+=1
    else:p['wins']+=1
   else:p['losses']+=1
 return {'scores':sorted([v for v in scores.values() if v['played']],key=lambda v:(-v['wins'],-v['ties'],v['name'].casefold())),'matches':len(night['matches']),'recent':night['matches'][-8:]}

async def update():
 record_match(game)
 await asyncio.gather(*(send(p,player_state(i)) for i,p in list(players.items()) if not p.get('bot')),return_exceptions=True)
 schedule_football()
 schedule_arcade()
 schedule_bot()


def add_lounge_bots(g,engine):
 for i,p in players.items():
  if p.get('bot'):engine.add(g,i,p['name'])

BOT_GAMES=('ludo','archery','pool','carrom','penfight','football','dragrace','slap','pingpong')
def schedule_bot():
 g=game
 if not g or g.get('kind') not in BOT_GAMES or g.get('kind') in ('football','dragrace','slap','pingpong') or g.get('phase')!='playing' or g.get('animating') or g.get('_bot_task'):return
 pid=g.get('turn')
 if pid not in players or not players[pid].get('bot'):return
 g['_bot_task']=True
 asyncio.create_task(run_bot(g,pid))

def schedule_arcade():
 g=game
 if not g or g.get('kind') not in arcade.KINDS or g.get('phase')!='playing' or g.get('_arcade_task'):return
 g['_arcade_task']=True;asyncio.create_task(arcade_clock(g))

async def arcade_clock(g):
 try:
  last=time.monotonic();next_frame=last;next_probe=last
  while game is g and g.get('phase')=='playing':
   now=time.monotonic()
   if now>=next_probe:
    for i,p in list(players.items()):
     if not p.get('bot'):
      token=secrets.token_hex(4);p['_probe']=(token,now);await send(p,{'type':'latency_probe','token':token})
    next_probe=now+2.
   dt=min(.06,max(0.,now-last));last=now;arcade.tick(g,players,dt,now)
   if g.get('phase')=='finished':await update();break
   if now>=next_frame:
    await asyncio.gather(*(send(p,{'type':'arcade_frame','game':arcade.public(g,players,i)}) for i,p in list(players.items()) if not p.get('bot')),return_exceptions=True);next_frame=now+.05
   await asyncio.sleep(1/60)
 finally:g['_arcade_task']=False

def schedule_football():
 g=game
 if not g or g.get('kind')!='football' or g.get('phase')!='playing' or g.get('mode')!='live' or g.get('_football_task'):return
 g['_football_task']=True;asyncio.create_task(football_clock(g))

async def football_clock(g):
 try:
  last=time.monotonic();next_frame=last
  while game is g and g.get('phase')=='playing' and g.get('mode')=='live':
   now=time.monotonic();elapsed=min(.06,max(0.,now-last));last=now
   active=[i for i in g['members'] if i in players]
   teams={g['members'][i].get('team') for i in active}
   if len(active)<2 or len(teams)<2:
    g.update(phase='finished',turn=None,winner=active if len(teams)==1 else [],notice='Game ended: not enough players on both teams.');await update();break
   if now>=g.get('_reset_until',0):
    for pid in active:
     if players[pid].get('bot'):football_live.bot_shot(g,pid,players[pid]['difficulty'],now)
    steps=max(1,math.ceil(elapsed/(1/90)));goal=None
    for _ in range(steps):
     goal=football_live.step(g,elapsed/steps)
     if goal is not None:break
    if goal is not None:
     await broadcast({'type':'football_goal','team':goal});g['teams'][goal]+=1;g['notice']=('Blue' if goal==0 else 'Red')+' team ka GOAL! ⚽'
     if g['teams'][goal]>=g['target']:
      g['_reset_until']=now+1.2;await asyncio.sleep(.8)
      if game is g and g.get('phase')=='playing':g.update(phase='finished',turn=None,winner=[i for i in active if g['members'][i].get('team')==goal]);await update()
      break
     football_live.reset_positions(g);g['_reset_until']=now+1.0;await update()
   if now>=next_frame:
    await broadcast({'type':'football_frame','bodies':[{k:b[k] for k in ('id','x','y','r','out')} for b in g['bodies']],'teams':g['teams'][:],'notice':g['notice']});next_frame=now+.05
   await asyncio.sleep(1/60)
 finally:g['_football_task']=False

def bot_direction(g,pid,level):
 kind=g['kind'];spread={'easy':.50,'normal':.12,'hard':.025}[level]
 if kind in ('pool','carrom'):
  balls=g['balls'];cue=balls[0]
  targets=[b for b in balls[1:] if not b['p'] and (kind!='carrom' or b.get('owner')==pid)]
  if kind=='carrom' and not g.get('queen_owner') and not g.get('queen_pending') and len(targets)<=2 and not balls[1]['p']:targets=[balls[1]]
  if not targets:targets=[b for b in balls[1:] if not b['p']]
  if not targets:return 0.,-1.,60
  if level=='easy':
   target=random.choice(targets);dx,dy=target['x']-cue['x'],target['y']-cue['y'];power=55
  else:
   pockets=pool.POCKETS if kind=='pool' else carrom.POCKETS
   radius=pool.R if kind=='pool' else carrom.R;cue_r=radius if kind=='pool' else carrom.STRIKER_R
   def clearance(x1,y1,x2,y2,ignored,limit):
    dx=x2-x1;dy=y2-y1;d2=dx*dx+dy*dy
    if d2<1:return 0
    blocks=0
    for o in balls:
     if o['p'] or o['n'] in ignored:continue
     t=max(0.,min(1.,((o['x']-x1)*dx+(o['y']-y1)*dy)/d2));qx=x1+t*dx;qy=y1+t*dy
     if (o['x']-qx)**2+(o['y']-qy)**2<limit**2:blocks+=1
    return blocks
   candidates=[]
   for target in targets:
    for px,py in pockets:
     tx=px-target['x'];ty=py-target['y'];d=math.hypot(tx,ty)
     if d<1:continue
     ux,uy=tx/d,ty/d;gx=target['x']-ux*(radius+cue_r);gy=target['y']-uy*(radius+cue_r)
     if not (25<gx<(800 if kind=='pool' else 600)-25 and 25<gy<(400 if kind=='pool' else 600)-25):continue
     qx,qy=gx-cue['x'],gy-cue['y'];travel=math.hypot(qx,qy)
     if travel<1 or (qx*ux+qy*uy)/travel<.2:continue
     obstacles=clearance(cue['x'],cue['y'],gx,gy,{0,target['n']},radius+cue_r+1)+clearance(target['x'],target['y'],px,py,{0,target['n']},radius*2+1)
     quality=obstacles*1000+travel*.5+d*.4-(qx*ux+qy*uy)/travel*80
     candidates.append((quality,qx,qy,travel+d))
   if candidates:
    candidates.sort(key=lambda v:v[0]);candidates=candidates[:min(len(candidates),3 if level=='normal' else 1)];_,dx,dy,distance=random.choice(candidates);power=max(38,min(95,round(42+distance*.09)))
   else:
    target=min(targets,key=lambda b:(b['x']-cue['x'])**2+(b['y']-cue['y'])**2);dx,dy=target['x']-cue['x'],target['y']-cue['y'];power=70
 elif kind=='penfight':
  own=next((b for b in g['bodies'] if b['id']==pid and not b['out']),None);targets=[b for b in g['bodies'] if b['id']!=pid and not b['out']]
  if not own or not targets:return 1.,0.,40
  target=min(targets,key=lambda b:(b['x']-own['x'])**2+(b['y']-own['y'])**2)
  if level=='easy':dx,dy=target['x']-own['x'],target['y']-own['y']
  else:
   # Aim for a contact point behind the opponent relative to the nearer open edge.
   edge=1 if target['x']>400 else -1;dx,dy=target['x']-edge*20-own['x'],target['y']-own['y']
  power= {'easy':45,'normal':65,'hard':85}[level]
 else:
  ball=next(b for b in g['bodies'] if b['id']=='ball')
  if g['mode']=='penalty':dx,dy=765-ball['x'],250-ball['y']
  else:
   own=next(b for b in g['bodies'] if b['id']==pid);team=g['members'][pid]['team'];goalx=765 if team==0 else 35
   # Aim behind the ball toward the opposing goal when possible.
   gx=1 if goalx>ball['x'] else -1;dx=ball['x']-own['x']-gx*10;dy=ball['y']-own['y']
  power={'easy':45,'normal':65,'hard':85}[level]
 angle=math.atan2(dy,dx)+random.gauss(0,spread);return math.cos(angle),math.sin(angle),power

async def run_bot(g,pid):
 try:
  await asyncio.sleep(.8)
  if game is not g or g['phase']!='playing' or g.get('turn')!=pid or pid not in players or g.get('animating'):return
  level=players[pid]['difficulty'];kind=g['kind']
  if kind=='ludo':
   if g['dice'] is None:
    if ludo.roll(g,pid,players):await broadcast({'type':'dice_roll','value':g['last_dice'],'player':pid});await update();await asyncio.sleep(.8)
   if game is g and g['phase']=='playing' and g['turn']==pid and g.get('legal'):
    legal=g['legal'];p=g['members'][pid]
    if level=='easy':choice=random.choice(legal)
    else:
     def score(i):
      pos=p['tokens'][i];new=0 if pos<0 else pos+g['dice'];absolute=(ludo.COLORS.index(p['color'])*13+new)%52
      captures=sum(1 for oid,op in g['members'].items() if oid!=pid for q in op['tokens'] if 0<=q<=50 and absolute not in ludo.SAFE and (ludo.COLORS.index(op['color'])*13+q)%52==absolute) if new<=50 else 0
      return captures*120+(70 if new==56 else 0)+(20 if pos<0 else 0)+new*.25+(random.random()*15 if level=='normal' else random.random())
     choice=max(legal,key=score)
    await ludo_move_animated(g,pid,choice)
  elif kind=='archery':
   error={'easy':.40,'normal':.20,'hard':.09}[level];wind=g.get('wind',0);comp={'easy':0,'normal':.65,'hard':1}[level];power=random.randint(78,100);x=-wind*.10*comp+random.gauss(0,error);y=-(.04+(100-power)*.002)*comp+random.gauss(0,error)
   shot=archery.shoot(g,pid,x,y,power)
   if shot:
    await broadcast({'type':'archery_shot','shot':shot});await update();await asyncio.sleep(shot['duration']+.25)
    if game is g and g['phase']=='playing':g['animating']=False;archery.advance(g,players)
  elif kind in ('pool','carrom'):
   dx,dy,power=bot_direction(g,pid,level);g['animating']=True;await update();engine=pool if kind=='pool' else carrom
   balls,frames,pocketed=await asyncio.to_thread(engine.calculate,g['balls'],dx,dy,power)
   if game is not g or g['phase']!='playing':return
   fps=20 if kind=='pool' else 30;await broadcast({'type':kind+'_flight','frames':frames,'fps':fps});await asyncio.sleep(len(frames)/fps+.12)
   if game is g and g['phase']=='playing':engine.apply(g,pid,balls,pocketed,players);g['animating']=False
  else:
   dx,dy,power=bot_direction(g,pid,level);g['animating']=True;await update();bodies,frames,goal=await asyncio.to_thread(flick.calc,g,pid,dx,dy,power)
   if game is not g or g['phase']!='playing':return
   await broadcast({'type':'flick_flight','frames':frames,'fps':20});await asyncio.sleep(len(frames)/20+.05)
   if game is g and g['phase']=='playing':flick.apply(g,pid,bodies,goal,players);g['animating']=False
 finally:
  g['_bot_task']=False
  if game is g:await update()


async def maybe_vote(g):
 global game
 if game is not g or g.get('phase')!='finished' or not g.get('vote'):return
 v=g['vote'];eligible=[i for i in g['members'] if i in players and not players[i].get('bot')]
 v['order']=[i for i in v['order'] if i in eligible];v['votes']={i:choice for i,choice in v['votes'].items() if i in eligible}
 if len(eligible)<2:v['message']='Kam se kam 2 players chahiye.';return
 if any(i not in v['votes'] for i in eligible):v['message']='Sabke votes ka intezaar hai...';return
 counts={k:sum(choice==k for choice in v['votes'].values()) for k in NIGHT_GAMES};best=max(counts.values());winners=[k for k,n in counts.items() if n==best]
 if len(winners)!=1:
  v['message']=TIE_LINES[v.get('tie_count',0)%len(TIE_LINES)];v['tie_count']=v.get('tie_count',0)+1;return
 kind=winners[0];host=v['order'][0];record_match(g)
 # Clear the previous session-only challenge title when the next match starts.
 for p in players.values():p.pop('penalty_title',None)
 if kind=='draw':
  new={'host':host,'phase':'lobby','rounds':2,'members':{host:{'name':players[host]['name'],'score':0}},'queue':[],'drawer':None,'deadline':None,'word':'','options':[],'guessed':set(),'used':set(),'strokes':[],'round':0,'generation':0}
  for i in eligible:
   if i!=host:new['members'][i]={'name':players[i]['name'],'score':0}
  new['queue']=[(r,i) for r in range(1,3) for i in new['members']];new['challenge']=g.get('next_challenge') if (g.get('next_challenge') or {}).get('status')=='accepted' else None;game=new;await begin_turn();return
 engine={'pool':pool,'carrom':carrom,'ludo':ludo,'archery':archery,'story':story,'ulta':ulta,'halfdraw':halfdraw,'penfight':flick,'football':flick,'dragrace':arcade,'slap':arcade,'pingpong':arcade}[kind];new=engine.create(kind,host,players[host]['name']) if kind in ('penfight','football','dragrace','slap','pingpong') else engine.create(host,players[host]['name'])
 for i in eligible:
  if i!=host:engine.add(new,i,players[i]['name'])
 if kind in BOT_GAMES:add_lounge_bots(new,engine)
 new['challenge']=g.get('next_challenge') if (g.get('next_challenge') or {}).get('status')=='accepted' else None
 if not engine.start(new,players):return
 game=new
 if kind=='story':asyncio.create_task(story_clock(new))
 elif kind=='ulta':asyncio.create_task(ulta_clock(new))
 elif kind=='halfdraw':asyncio.create_task(half_clock(new))

async def half_clock(g):
 while game is g and g['phase']=='playing':
  await asyncio.sleep(.5)
  if game is not g or g['phase']!='playing':return
  if time.time()>=g['deadline']:halfdraw.finish(g);await update();return

async def ulta_clock(g):
 while game is g and g['phase']=='playing':
  await asyncio.sleep(.5)
  if game is not g or g['phase']!='playing':return
  if time.time()>=g['deadline']:ulta.advance(g,players);await update()

async def story_clock(g):
 while game is g and g['phase']=='playing':
  await asyncio.sleep(.5)
  if game is not g or g['phase']!='playing':return
  now=time.time()
  if now>=g['deadline']:
   g.update(phase='finished',turn=None,turn_deadline=None,reason='Time up!');await update();return
  if now>=g['turn_deadline']:
   story.advance(g,players);await update()

async def event(text,kind='info'):await broadcast({'type':'event','text':text,'kind':kind})
async def append_game_chat(g,pid,text):
 chat=g.setdefault('chat',[]);chat.append({'id':g.get('chat_seq',0)+1,'name':players[pid]['name'],'text':text});g['chat_seq']=chat[-1]['id'];del chat[:-50];await broadcast({'type':'game_chat_message','message':chat[-1]})
async def begin_turn():
 global game
 g=game
 if not g:return
 connected=[i for i in g['members'] if i in players]
 if len(connected)<2:
  g['phase']='finished';g['end_reason']='not_enough';g['deadline']=None;g['drawer']=None;g['generation']+=1;await event('Not enough players. Game ended.','reveal');await update();return
 while g['queue'] and g['queue'][0][1] not in players:g['queue'].pop(0)
 if not g['queue']:
  g['phase']='finished';g['end_reason']='complete';g['deadline']=None;g['drawer']=None;g['generation']+=1;await event('Game over! Check the scores.','win');await update();return
 roundno,pid=g['queue'].pop(0);g['round']=roundno;g['drawer']=pid;g['phase']='choosing';g['word']='';g['guessed']=set();g['strokes']=[]
 g['options']=[{'category':cat,'word':w} for cat,n in [('easy',2),('hard',2),('very hard',1)] for w in random.sample([w for w in WORDS[cat] if norm(w) not in g['used']],n)]
 random.shuffle(g['options']);g['deadline']=time.time()+15;g['generation']+=1; gen=g['generation']
 await event(g['members'][pid]['name']+' is choosing a word.');await update()
 async def timeout():
  await asyncio.sleep(15)
  if game is g and g['phase']=='choosing' and g['generation']==gen:await choose(g['options'][0]['word'])
 asyncio.create_task(timeout())
async def choose(word):
 g=game
 if not g or g['phase']!='choosing' or word not in [x['word'] for x in g['options']]:return
 g['word']=word;g['used'].add(norm(word));g['phase']='drawing';g['deadline']=time.time()+60;g['generation']+=1;gen=g['generation'];g['hint_order']=[i for i,c in enumerate(word) if c.isalpha()];random.shuffle(g['hint_order'])
 await event('Word selected. Start drawing!');await update()
 async def tick():
  while game is g and g['phase']=='drawing' and g['generation']==gen:
   await asyncio.sleep(1)
   if game is not g or g['phase']!='drawing' or g['generation']!=gen:return
   if time.time()>=g['deadline']:await finish_turn();return
   await update_hint(g)
 asyncio.create_task(tick())
async def update_hint(g):
 # Private state carries the drawer's word only to the drawer; hint updates do not resend drawing data.
 for i,p in list(players.items()):
  s=player_state(i)['game']
  if s:await send(p,{'type':'hint','hint':s['hint']})
async def finish_turn():
 g=game
 if not g or g['phase'] not in ('drawing','choosing'):return
 word=g['word'];g['phase']='reveal';g['deadline']=time.time()+4;g['generation']+=1;gen=g['generation']
 await event(('The word was '+word+'!' if word else 'Drawer left before choosing a word.'),'reveal');await update()
 async def wait():
  await asyncio.sleep(4)
  if game is g and g['phase']=='reveal' and g['generation']==gen:await begin_turn()
 asyncio.create_task(wait())
async def ludo_move_animated(g,pid,token):
 p=g['members'].get(pid);old=p['tokens'][token] if p and type(token)==int and 0<=token<4 else None
 if old is None or game is not g or not ludo.move(g,pid,token,players):return False
 pos=p['tokens'][token];steps=1 if old<0 or pos<old else max(1,pos-old);duration=max(.35,min(1.25,steps*.16));g['animating']=True
 await broadcast({'type':'ludo_move','player':pid,'token':token,'color':p['color'],'old':old,'new':pos,'duration':duration,'name':p['name']});await asyncio.sleep(duration+(.85 if pos==56 else .05));g['animating']=False
 return True
async def index(req):return web.FileResponse(Path(__file__).with_name('index.html'))
async def handler(req):
 global game
 ws=web.WebSocketResponse(heartbeat=20,max_msg_size=8192);await ws.prepare(req);pid=None
 try:
  async for m in ws:
   if m.type!=web.WSMsgType.TEXT:continue
   try:d=m.json()
   except (ValueError,TypeError):continue
   if not isinstance(d,dict):continue
   t=d.get('type')
   if t=='ping':await ws.send_json({'type':'pong'});continue
   if t=='latency_reply' and pid:
    probe=players[pid].get('_probe')
    if probe and d.get('token')==probe[0]:players[pid]['_rtt']=min(2.,max(0.,time.monotonic()-probe[1]));players[pid].pop('_probe',None)
    continue
   if t=='leave_adda' and pid:
    break
   if not pid:
    if t!='join':continue
    name=clean(d.get('name',''))[:18]
    if not name:await ws.send_json({'type':'error','message':'Pehle apna naam likho.'});continue
    if len(players)>=4:await ws.send_json({'type':'error','message':'Adda abhi full hai. Kisi ke jaane par dobara try karna.'});continue
    pid=secrets.token_hex(8);title=d.get('title','');players[pid]={'name':name,'title':title if title in TITLES else '', 'ws':ws};await ws.send_json({'type':'joined','id':pid});await update()
    line=random.choice(ENTRY_LINES).format(name=name);await broadcast({'type':'entry_announcement','text':line})
    continue
   if t=='set_title':
    title=d.get('title','')
    if isinstance(title,str) and title in TITLES:players[pid]['title']=title;await update()
    continue
   g=game
   if t in ('bot_add','bot_edit','bot_remove'):
    real_host=next((i for i,p in players.items() if not p.get('bot')),None)
    allowed=(not g and pid==real_host) or (g and g.get('phase')=='lobby' and pid==g.get('host') and g.get('kind') in ('ludo','archery','pool','carrom','penfight','football','dragrace','slap','pingpong'))
    if allowed:
     bid=d.get('id');name=d.get('name');level=d.get('difficulty')
     if t=='bot_add' and len(players)<4:
      bid='bot-'+secrets.token_hex(6);name=clean(name)[:18] if isinstance(name,str) else '';level=level if level in ('easy','normal','hard') else 'normal';name=name or 'Bot '+str(1+sum(p.get('bot',False) for p in players.values()))
      if not g or len(g['members'])<4:
       players[bid]={'name':name,'bot':True,'difficulty':level}
       if g:
        engine={'ludo':ludo,'archery':archery,'pool':pool,'carrom':carrom,'penfight':flick,'football':flick,'dragrace':arcade,'slap':arcade,'pingpong':arcade}[g['kind']]
        if not engine.add(g,bid,name):players.pop(bid,None)
     elif isinstance(bid,str) and bid in players and players[bid].get('bot'):
      if t=='bot_remove':
       if g:g['members'].pop(bid,None)
       del players[bid]
      else:
       if isinstance(name,str) and clean(name):
        players[bid]['name']=clean(name)[:18]
        if g and bid in g['members']:g['members'][bid]['name']=players[bid]['name']
       if level in ('easy','normal','hard'):players[bid]['difficulty']=level
    await update();continue
   if t=='end_night':
    if g and g['phase']!='finished':await send(players[pid],{'type':'night_error','message':'Pehle current game khatam karo.'});continue
    record_match(g);summary=night_summary()
    if not summary['matches']:await send(players[pid],{'type':'night_error','message':'Pehle kam se kam ek match khel lo.'});continue
    game=None;night['matches'].clear();night['names'].clear();await broadcast({'type':'night_summary','summary':summary});await update();continue
   if g and g['phase']=='finished' and t=='open_vote' and pid in g['members'] and sum(i in players and not players[i].get('bot') for i in g['members'])>=2:
    if not g.get('vote'):g['vote']={'votes':{},'order':[],'message':'Sabke votes ka intezaar hai...'}
    await update();continue
   if g and g['phase']=='finished' and t=='vote_game' and pid in g['members'] and g.get('vote'):
    choice=d.get('game')
    if not isinstance(choice,str) or choice not in NIGHT_GAMES:continue
    v=g['vote'];v['votes'][pid]=choice
    if pid not in v['order']:v['order'].append(pid)
    await maybe_vote(g);await update();continue
   if g and g['phase'] in ('lobby','finished') and t=='challenge_offer' and pid in g['members']:
    target=d.get('to');stake=d.get('stake');key='challenge' if g['phase']=='lobby' else 'next_challenge'
    if isinstance(target,str) and target in g['members'] and target!=pid and target in players and not players[target].get('bot') and isinstance(stake,str) and stake in STAKES and not g.get(key):
     g[key]={'from':pid,'to':target,'stake':stake,'status':'pending'}
    await update();continue
   if g and g['phase'] in ('lobby','finished') and t=='challenge_reply' and g.get('challenge' if g['phase']=='lobby' else 'next_challenge'):
    key='challenge' if g['phase']=='lobby' else 'next_challenge';c=g[key]
    if c['status']=='pending' and pid==c['to'] and d.get('accept') is True:c['status']='accepted'
    elif (pid==c['to'] and c['status']=='pending' and d.get('accept') is False) or (pid in (c['from'],c['to']) and d.get('cancel') is True):g[key]=None
    await update();continue
   if t=='leave_running' and g and pid in g['members'] and g['phase']!='lobby':
    kind=g.get('kind');remaining={i:p for i,p in players.items() if i!=pid};was_turn=g.get('turn')==pid;was_drawer=g.get('drawer')==pid
    if kind in ('pool','carrom','ludo') and g['phase']=='playing' and (was_turn or sum(i in remaining for i in g['members'])<2):
     (carrom if kind=='carrom' else pool if kind=='pool' else ludo).next_turn(g,remaining)
    if kind in ('penfight','football') and g['phase']=='playing':
     for body in g['bodies']:
      if body['id']==pid:body['out']=True
     if was_turn or len(g['members'])<=2:flick.next_turn(g,remaining)
    if kind=='halfdraw' and g['phase']=='playing':
     g['roles'].pop(pid,None);g['strokes'].pop(pid,None);g['ready'].discard(pid)
     if len(g['roles'])<2 or all(i in g['ready'] for i in g['roles']):halfdraw.finish(g)
    if kind=='ulta' and g['phase']=='playing' and (was_turn or len(g['members'])<=2):ulta.advance(g,remaining)
    if kind=='story' and g['phase']=='playing' and (was_turn or len(g['members'])<=2):story.advance(g,remaining)
    if kind=='archery' and g['phase']=='playing' and (was_turn or sum(i in remaining for i in g['members'])<2):archery.advance(g,remaining)
    if kind=='carrom':
     for ball in g.get('balls',[]):
      if ball.get('owner')==pid:ball['p']=True
    del g['members'][pid]
    if kind in arcade.KINDS:g['_queue']=[i for i in g.get('_queue',[]) if i!=pid];g['_next']=[i for i in g.get('_next',[]) if i!=pid]
    if g['host']==pid:g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
    if not g['members'] or not g['host']:
     if not kind:g['generation']+=1
     game=None
    elif not kind and g['phase'] in ('drawing','choosing') and (was_drawer or len(g['members'])<2):await finish_turn()
    elif not kind and g['phase']=='drawing':
     eligible=[i for i in g['members'] if i in players and i!=g['drawer']]
     if eligible and all(i in g['guessed'] for i in eligible):await finish_turn()
    if game is g and g.get('phase')=='finished' and g.get('vote'):await maybe_vote(g)
    await update();continue
   if t=='game_chat' and g:
    text=clean(d.get('text',''))[:180]
    if not text:continue
    if g.get('kind')=='ulta' and g['phase']=='playing':
     n=' '+ulta.norm(text)+' ';terms=[g['word']]+(g['banned'] if pid==g['turn'] else [])
     if any(' '+ulta.norm(term)+' ' in n for term in terms):
      await send(players[pid],{'type':'chat_error','message':'Secret ya banned word chat mein nahi. Guess box use karo.'});continue
    if not g.get('kind') and g.get('phase')=='drawing' and g.get('word') and norm(g['word']) in norm(text):
     await send(players[pid],{'type':'chat_error','message':'Secret word chat mein mat likho! Guess box use karo.'});continue
    await append_game_chat(g,pid,text);continue
   if t in ('create_dragrace','create_slap','create_pingpong') and not g:
    game=arcade.create(t[7:],pid,players[pid]['name']);add_lounge_bots(game,arcade);await update();continue
   if g and g.get('kind') in arcade.KINDS:
    if t=='join_game':arcade.add(g,pid,players[pid]['name'])
    elif t=='arcade_target' and g['kind']=='pingpong' and g['phase']=='lobby' and pid==g['host'] and type(d.get('value')) is int and d['value'] in (5,11):g['target']=d['value']
    elif t=='start' and g['phase']=='lobby' and pid==g['host']:
     if not arcade.start(g,players):await send(players[pid],{'type':'error','message':'2 players chahiye.'})
    elif t=='arcade_action' and g['phase']=='playing':
     arcade.act(g,pid,d.get('action'),d.get('value'),latency=players[pid].get('_rtt',0)/2);continue
    elif t=='leave_game' and g['phase']=='lobby' and pid in g['members']:
     del g['members'][pid]
     if pid==g['host']:g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
     if not g['host']:game=None
    elif t=='back' and g['phase']=='finished' and pid==g['host']:game=None
    elif t=='replay' and g['phase']=='finished' and pid==g['host']:
     g.pop('_night_recorded',None);g['vote']=None;arcade.start(g,players)
    await update();continue
   if t in ('create_penfight','create_football') and not g:
    game=flick.create('penfight' if t=='create_penfight' else 'football',pid,players[pid]['name']);add_lounge_bots(game,flick);await update();continue
   if g and g.get('kind') in ('penfight','football'):
    if t=='join_game':flick.add(g,pid,players[pid]['name'])
    elif t=='football_target' and g['kind']=='football' and g['phase']=='lobby' and pid==g['host'] and type(d.get('value')) is int and d['value'] in (2,4,8):g['target']=d['value']
    elif t=='choose_pen' and g['kind']=='penfight' and g['phase']=='lobby' and pid in g['members'] and type(d.get('value')) is int and 0<=d['value']<len(flick.PENS):g['members'][pid]['pen']=d['value']
    elif t=='start' and g['phase']=='lobby' and pid==g['host']:
     if not flick.start(g,players):await send(players[pid],{'type':'error','message':'2 players chahiye.'})
    elif t=='flick_shot' and g['kind']=='football' and g['phase']=='playing':
     football_live.kick(g,pid,d.get('dx'),d.get('dy'),d.get('power'))
    elif t=='flick_shot' and g['phase']=='playing' and pid==g['turn'] and not g['animating']:
     dx,dy,power=d.get('dx'),d.get('dy'),d.get('power')
     if not all(type(v) in (float,int) and math.isfinite(v) for v in (dx,dy,power)):continue
     magnitude=math.hypot(dx,dy)
     if not .01<=magnitude<=2 or not 10<=power<=100:continue
     g['animating']=True;await update();bodies,frames,goal=await asyncio.to_thread(flick.calc,g,pid,dx/magnitude,dy/magnitude,power)
     if game is not g or g['phase']!='playing':continue
     await broadcast({'type':'flick_flight','frames':frames,'fps':20});await asyncio.sleep(len(frames)/20+.05)
     if game is g and g['phase']=='playing':flick.apply(g,pid,bodies,goal,players);g['animating']=False
    elif t=='leave_game' and g['phase']=='lobby' and pid in g['members']:
     del g['members'][pid]
     if not g['members']:game=None
     elif pid==g['host']:
      g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
      if not g['host']:game=None
    elif t=='back' and g['phase']=='finished' and pid==g['host']:game=None
    elif t=='replay' and g['phase']=='finished' and pid==g['host']:
     g.pop('_night_recorded',None);g.pop('vote',None);g['members']={i:p for i,p in g['members'].items() if i in players};g['phase']='lobby'
     flick.start(g,players)
    await update();continue
   if t=='create_halfdraw' and not g:
    game=halfdraw.create(pid,players[pid]['name']);await update();continue
   if g and g.get('kind')=='halfdraw':
    if t=='join_game':halfdraw.add(g,pid,players[pid]['name'])
    elif t=='start' and g['phase']=='lobby' and pid==g['host']:
     if halfdraw.start(g,players):asyncio.create_task(half_clock(g))
     else:await send(players[pid],{'type':'error','message':'2 players chahiye.'})
    elif t=='half_stroke':
     halfdraw.stroke(g,pid,d.get('a'),d.get('b'),d.get('color'),d.get('width'));continue
    elif t=='half_done':halfdraw.done(g,pid,d.get('text',''))
    elif t=='leave_game' and g['phase']=='lobby' and pid in g['members']:
     del g['members'][pid]
     if not g['members']:game=None
     elif pid==g['host']:
      g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
      if not g['host']:game=None
    elif t=='back' and g['phase']=='finished' and pid==g['host']:game=None
    elif t=='replay' and g['phase']=='finished' and pid==g['host']:
     g.pop('vote',None);g.pop('_night_recorded',None);g['members']={i:p for i,p in g['members'].items() if i in players};g['phase']='lobby'
     if halfdraw.start(g,players):asyncio.create_task(half_clock(g))
    await update();continue
   if t=='create_ulta' and not g:
    game=ulta.create(pid,players[pid]['name']);await update();continue
   if g and g.get('kind')=='ulta':
    if t=='join_game':ulta.add(g,pid,players[pid]['name'])
    elif t=='ulta_rounds' and g['phase']=='lobby' and pid==g['host'] and type(d.get('value')) is int and d['value'] in (2,4,8):g['rounds']=d['value']
    elif t=='start' and g['phase']=='lobby' and pid==g['host']:
     if ulta.start(g,players):asyncio.create_task(ulta_clock(g))
     else:await send(players[pid],{'type':'error','message':'2 players chahiye.'})
    elif t=='ulta_clue':
     error=ulta.clue(g,pid,d.get('text'))
     if error:await send(players[pid],{'type':'ulta_error','message':error})
    elif t=='ulta_guess':
     if ulta.guess(g,pid,d.get('text')):
      eligible=[i for i in g['members'] if i in players and i!=g['turn']]
      if eligible and all(i in g['guessed'] for i in eligible):ulta.advance(g,players)
    elif t=='leave_game' and g['phase']=='lobby' and pid in g['members']:
     del g['members'][pid]
     if not g['members']:game=None
     elif pid==g['host']:
      g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
      if not g['host']:game=None
    elif t=='back' and g['phase']=='finished' and pid==g['host']:game=None
    elif t=='replay' and g['phase']=='finished' and pid==g['host']:
     g.pop('vote',None);g.pop('_night_recorded',None);g['members']={i:p for i,p in g['members'].items() if i in players};g['phase']='lobby';g['reason']=''
     if ulta.start(g,players):asyncio.create_task(ulta_clock(g))
    await update();continue
   if t=='create_story' and not g:
    game=story.create(pid,players[pid]['name']);await update();continue
   if g and g.get('kind')=='story':
    if t=='join_game':story.add(g,pid,players[pid]['name'])
    elif t=='story_minutes' and g['phase']=='lobby' and pid==g['host'] and type(d.get('value')) is int and d['value'] in (2,4,8):g['minutes']=d['value']
    elif t=='start' and g['phase']=='lobby' and pid==g['host']:
     if story.start(g,players):asyncio.create_task(story_clock(g))
     else:await send(players[pid],{'type':'error','message':'2 players chahiye.'})
    elif t=='story_line':story.submit(g,pid,d.get('text'),players)
    elif t=='leave_game' and g['phase']=='lobby' and pid in g['members']:
     del g['members'][pid]
     if not g['members']:game=None
     elif pid==g['host']:
      g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
      if not g['host']:game=None
    elif t=='back' and g['phase']=='finished' and pid==g['host']:game=None
    elif t=='replay' and g['phase']=='finished' and pid==g['host']:
     g.pop('vote',None);g.pop('_night_recorded',None);g['members']={i:p for i,p in g['members'].items() if i in players};g['phase']='lobby';g['reason']=''
     if story.start(g,players):asyncio.create_task(story_clock(g))
    await update();continue
   if t=='create_pool' and not g:
    game=pool.create(pid,players[pid]['name']);add_lounge_bots(game,pool);await update();continue
   if t=='create_carrom' and not g:
    game=carrom.create(pid,players[pid]['name']);add_lounge_bots(game,carrom);await update();continue
   if g and g.get('kind') in ('pool','carrom'):
    engine=pool if g['kind']=='pool' else carrom
    if t=='join_game':engine.add(g,pid,players[pid]['name'])
    elif t=='carrom_count' and g['kind']=='carrom' and g['phase']=='lobby' and pid==g['host'] and type(d.get('value')) is int and d['value'] in (2,3,9):g['coin_count']=d['value']
    elif t=='start' and g['phase']=='lobby' and pid==g['host']:
     if (g.get('challenge') or {}).get('status')=='pending':g['challenge']=None
     for p in players.values():p.pop('penalty_title',None)
     if not engine.start(g,players):await send(players[pid],{'type':'error','message':'2 players chahiye.'});continue
    elif t=='carrom_place' and g['kind']=='carrom' and g['phase']=='playing' and pid==g['turn'] and not g['animating']:
     x=d.get('x')
     if type(x) in (int,float) and math.isfinite(x) and 130<=x<=470:
      carrom.set_striker(g,x)
    elif t==g['kind']+'_shoot' and g['phase']=='playing' and pid==g['turn'] and not g['animating']:
     dx,dy,power=d.get('dx'),d.get('dy'),d.get('power')
     if not all(type(v) in (int,float) and math.isfinite(v) for v in (dx,dy,power)):continue
     magnitude=math.hypot(dx,dy)
     if not .01<=magnitude<=2 or not 10<=power<=100:continue
     g['animating']=True;await update();balls,frames,pocketed=await asyncio.to_thread(engine.calculate,g['balls'],dx/magnitude,dy/magnitude,power)
     if game is not g or g['phase']!='playing':continue
     fps=30 if g['kind']=='carrom' else 20;await broadcast({'type':g['kind']+'_flight','frames':frames,'fps':fps});await asyncio.sleep(len(frames)/fps+.12)
     if game is g and g['phase']=='playing':engine.apply(g,pid,balls,pocketed,players);g['animating']=False
    elif t=='leave_game' and g['phase']=='lobby' and pid in g['members']:
     del g['members'][pid]
     if not g['members']:game=None
     elif pid==g['host']:
      g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
      if not g['host']:game=None
    elif t=='back' and g['phase']=='finished' and pid==g['host']:game=None
    elif t=='replay' and g['phase']=='finished' and pid==g['host']:
     g.pop('_night_recorded',None);g['challenge']=g.pop('next_challenge',None);g['challenge']=g['challenge'] if (g['challenge'] or {}).get('status')=='accepted' else None;g.pop('vote',None)
     for p in players.values():p.pop('penalty_title',None)
     g['members']={i:{'name':players[i]['name'],'score':0} for i in g['members'] if i in players};g['phase']='lobby';g['animating']=False;g['winner']=[];g['turn']=None;g['balls']=[]
     if len(g['members'])>=2:engine.start(g,players)
    await update();continue
   if t=='create_archery' and not g:
    game=archery.create(pid,players[pid]['name']);add_lounge_bots(game,archery);await update();continue
   if g and g.get('kind')=='archery':
    if t=='join_game':archery.add(g,pid,players[pid]['name'])
    elif t=='archery_rounds' and g['phase']=='lobby' and pid==g['host'] and type(d.get('value')) is int and d['value'] in (2,3,4,8):g['total_rounds']=d['value']
    elif t=='start' and g['phase']=='lobby' and pid==g['host']:
     if (g.get('challenge') or {}).get('status')=='pending':g['challenge']=None
     for p in players.values():p.pop('penalty_title',None)
     if not archery.start(g,players):await send(players[pid],{'type':'error','message':'Game start karne ke liye 2 players chahiye.'});continue
    elif t=='archery_shoot':
     shot=archery.shoot(g,pid,d.get('x'),d.get('y'),d.get('power'))
     if shot:
      await broadcast({'type':'archery_shot','shot':shot});await update();await asyncio.sleep(shot['duration']+.25)
      if game is g and g['phase']=='playing':g['animating']=False;archery.advance(g,players)
    elif t=='leave_game' and g['phase']=='lobby' and pid in g['members']:
     del g['members'][pid]
     if not g['members']:game=None
     elif pid==g['host']:
      g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
      if not g['host']:game=None
    elif t=='back' and g['phase']=='finished' and pid==g['host']:game=None
    elif t=='replay' and g['phase']=='finished' and pid==g['host']:
     g.pop('_night_recorded',None);g['challenge']=g.pop('next_challenge',None);g['challenge']=g['challenge'] if (g['challenge'] or {}).get('status')=='accepted' else None;g.pop('vote',None)
     for p in players.values():p.pop('penalty_title',None)
     g['members']={i:{'name':players[i]['name'],'score':0,'shots':[]} for i in g['members'] if i in players};g['phase']='lobby';g['turn']=None;g['round']=0;g['queue']=[];g['winner']=[];g['last_shot']=None;g['animating']=False;g['reason']='';g['wind']=0
     if len(g['members'])>=2:archery.start(g,players)
    await update();continue
   if t=='create_ludo' and not g:
    game=ludo.create(pid,players[pid]['name']);add_lounge_bots(game,ludo);await update();continue
   if g and g.get('kind')=='ludo':
    if t=='join_game':ludo.add(g,pid,players[pid]['name'])
    elif t=='start' and g['phase']=='lobby' and pid==g['host']:
     if (g.get('challenge') or {}).get('status')=='pending':g['challenge']=None
     for p in players.values():p.pop('penalty_title',None)
     if not ludo.start(g,players):await send(players[pid],{'type':'error','message':'Game start karne ke liye 2 players chahiye.'});continue
    elif t=='roll' and not g.get('animating'):
     if ludo.roll(g,pid,players):
      await broadcast({'type':'dice_roll','value':g['last_dice'],'player':pid})
      legal=g['legal'][:];p=g['members'].get(pid);bases=[i for i in legal if p['tokens'][i]==-1] if p else [];outside=[i for i in legal if p['tokens'][i]>=0] if p else []
      auto=legal[0] if len(legal)==1 else bases[0] if bases and not outside else None
      if auto is not None:
       g['animating']=True;await update();await asyncio.sleep(.85);g['animating']=False
       if game is g:await ludo_move_animated(g,pid,auto)
    elif t=='move' and not g.get('animating'):
     await ludo_move_animated(g,pid,d.get('token'))
    elif t=='leave_game' and g['phase']=='lobby' and pid in g['members']:
     del g['members'][pid]
     if not g['members']:game=None
     elif pid==g['host']:
      g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
      if not g['host']:game=None
    elif t=='back' and g['phase']=='finished' and pid==g['host']:game=None
    elif t=='replay' and g['phase']=='finished' and pid==g['host']:
     g.pop('_night_recorded',None);g['challenge']=g.pop('next_challenge',None);g['challenge']=g['challenge'] if (g['challenge'] or {}).get('status')=='accepted' else None;g.pop('vote',None)
     for p in players.values():p.pop('penalty_title',None)
     g['members']={i:{'name':players[i]['name'],'color':p['color'],'tokens':[-1]*4} for i,p in g['members'].items() if i in players};g['phase']='lobby';g['turn']=None;g['dice']=None;g['last_dice']=None;g['winner']=None;g['legal']=[];g['consecutive_sixes']=0;g['notice']='Join karke game shuru karo.'
     if len(g['members'])>=2:ludo.start(g,players)
    await update();continue
   if t=='create_game' and not g:
    game={'host':pid,'phase':'lobby','rounds':2,'members':{pid:{'name':players[pid]['name'],'score':0}},'queue':[],'drawer':None,'deadline':None,'word':'','options':[],'guessed':set(),'used':set(),'strokes':[],'round':0,'generation':0};await event(players[pid]['name']+' created a game.');await update()
   elif t=='join_game' and g and g['phase']=='lobby' and pid not in g['members']:
    g['members'][pid]={'name':players[pid]['name'],'score':0};await update()
   elif t=='rounds' and g and g['phase']=='lobby' and pid==g['host'] and d.get('value') in (2,4,8):g['rounds']=d['value'];await update()
   elif t=='start' and g and g['phase']=='lobby' and pid==g['host']:
    connected=[i for i in g['members'] if i in players]
    if len(connected)<2:await send(players[pid],{'type':'error','message':'Game start karne ke liye 2 players chahiye.'});continue
    if (g.get('challenge') or {}).get('status')=='pending':g['challenge']=None
    for p in players.values():p.pop('penalty_title',None)
    g['used']=set();g['queue']=[(r,i) for r in range(1,g['rounds']+1) for i in connected];await begin_turn()
   elif t=='choose' and g and g['phase']=='choosing' and pid==g['drawer']:
    await choose(d.get('word'))
   elif t=='stroke' and g and g['phase']=='drawing' and pid==g['drawer']:
    try:
     a,b,color,width=d['a'],d['b'],d['color'],float(d['width'])
     if not (isinstance(a,list) and isinstance(b,list) and len(a)==len(b)==2 and all(isinstance(v,(int,float)) and 0<=v<=1 for v in a+b) and color in COLORS and 1<=width<=30):continue
     if len(g['strokes'])>=5000:continue
     s={'type':'stroke','a':a,'b':b,'color':color,'width':width};g['strokes'].append(s);await broadcast(s)
    except (KeyError,TypeError,ValueError):continue
   elif t=='clear' and g and g['phase']=='drawing' and pid==g['drawer']:
    g['strokes']=[];await broadcast({'type':'clear'})
   elif t=='guess' and g and not g.get('kind') and g['phase']!='lobby':
    text=clean(d.get('text',''))[:180]
    if not text:continue
    active=g['phase']=='drawing';eligible=active and pid in g['members'] and pid!=g['drawer'] and pid not in g['guessed']
    if eligible and norm(text)==norm(g['word']):
     g['guessed'].add(pid);pts=max(50,round(100*max(0,g['deadline']-time.time())/60));g['members'][pid]['score']+=pts;g['members'][g['drawer']]['score']+=25
     await event(players[pid]['name']+' guessed it! +'+str(pts),'win');await update()
     others=[i for i in g['members'] if i in players and i!=g['drawer']]
     if others and all(i in g['guessed'] for i in others):await finish_turn()
    elif active and g.get('word') and norm(g['word']) in norm(text):
     await send(players[pid],{'type':'chat_error','message':'Secret word chat mein mat likho!'})
    else:await append_game_chat(g,pid,text)
   elif t=='replay' and g and g['phase']=='finished' and pid==g['host']:
    g.pop('_night_recorded',None);g['challenge']=g.pop('next_challenge',None);g['challenge']=g['challenge'] if (g['challenge'] or {}).get('status')=='accepted' else None;g.pop('vote',None)
    for p in players.values():p.pop('penalty_title',None)
    g['members']={i:{'name':players[i]['name'],'score':0} for i in g['members'] if i in players}; g['phase']='lobby';g['end_reason']='';g['queue']=[];g['round']=0;g['used']=set();g['word']='';g['strokes']=[];g['deadline']=None;g['drawer']=None;g['generation']+=1
    if len(g['members'])>=2:
     g['queue']=[(r,i) for r in range(1,g['rounds']+1) for i in g['members']];await begin_turn()
    else:await update()
   elif t=='back' and g and g['phase']=='finished' and pid==g['host']:
    g['generation']+=1;game=None;await update()
   elif t=='leave_game' and g and g['phase']=='lobby' and pid in g['members']:
    del g['members'][pid]
    if not g['members']:game=None
    elif pid==g['host']:
      g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
      if not g['host']:game=None
    await update()
 finally:
  if pid and pid in players:
   del players[pid];g=game
   if not any(not p.get('bot') for p in players.values()):
    players.clear();game=None;g=None
   if not players:night['matches'].clear();night['names'].clear()
   if g and g.get('phase')=='finished' and g.get('vote'):
    await maybe_vote(g)
    if game is not g:await update();return ws
   if g and g.get('kind') in arcade.KINDS:
    if g['phase']=='lobby':g['members'].pop(pid,None)
    if g['host']==pid:g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
    if not g['host']:game=None
    await update();return ws
   if g and g.get('kind') in ('penfight','football'):
    if g['phase']=='lobby' and pid in g['members']:del g['members'][pid]
    if g['host']==pid:g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
    if not g['host']:game=None
    elif g['phase']=='playing':
     for body in g['bodies']:
      if body['id']==pid:body['out']=True
     if g['turn']==pid or sum(i in players for i in g['members'])<2:flick.next_turn(g,players)
    await update();return ws
   if g and g.get('kind')=='halfdraw':
    if g['phase']=='lobby' and pid in g['members']:del g['members'][pid]
    if g['host']==pid:g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
    if not g['host']:game=None
    elif g['phase']=='playing':
     g['roles'].pop(pid,None);g['strokes'].pop(pid,None);g['ready'].discard(pid)
     if len(g['roles'])<2 or all(i in g['ready'] for i in g['roles']):halfdraw.finish(g)
    await update();return ws
   if g and g.get('kind')=='ulta':
    if g['phase']=='lobby' and pid in g['members']:del g['members'][pid]
    if g['host']==pid:g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
    if not g['host']:game=None
    elif g['phase']=='playing' and (g['turn']==pid or sum(i in players for i in g['members'])<2):ulta.advance(g,players)
    await update();return ws
   if g and g.get('kind')=='story':
    if g['phase']=='lobby' and pid in g['members']:del g['members'][pid]
    if g['host']==pid:g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),None)
    if not g['host']:game=None
    elif g['phase']=='playing' and (g['turn']==pid or sum(i in players for i in g['members'])<2):story.advance(g,players)
    await update();return ws
   if g and g.get('kind')=='archery':
    if g['phase']=='lobby' and pid in g['members']:del g['members'][pid]
    if g['host']==pid:g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),next((i for i,p in players.items() if not p.get('bot')),None))
    if not players or not g['host']:game=None
    elif g['phase']=='playing' and (pid==g['turn'] or len([i for i in g['members'] if i in players])<2):archery.advance(g,players)
    await update();return ws
   if g and g.get('kind') in ('pool','carrom'):
    if g['phase']=='lobby' and pid in g['members']:del g['members'][pid]
    if g['host']==pid:g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),next((i for i,p in players.items() if not p.get('bot')),None))
    if not players or not g['host']:game=None
    elif g['phase']=='playing' and (len([i for i in g['members'] if i in players])<2 or (pid==g['turn'] and not g['animating'])):(carrom if g['kind']=='carrom' else pool).next_turn(g,players)
    await update();return ws
   if g and g.get('kind')=='ludo':
    if g['phase']=='lobby' and pid in g['members']:del g['members'][pid]
    if g['host']==pid:g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),next((i for i,p in players.items() if not p.get('bot')),None))
    if not players or not g['host']:game=None
    elif g['phase']=='playing' and (pid==g['turn'] or len([i for i in g['members'] if i in players])<2):ludo.next_turn(g,players)
    await update();return ws
   if g and pid in g['members']:
    if g['phase']=='lobby':del g['members'][pid]
    if g['host']==pid:
     g['host']=next((i for i in g['members'] if i in players and not players[i].get('bot')),next((i for i,p in players.items() if not p.get('bot')),None))
    if not players or not g['host']:g['generation']+=1;game=None
    elif g['phase'] in ('drawing','choosing') and (pid==g['drawer'] or len([i for i in g['members'] if i in players])<2):await finish_turn()
    elif g['phase']=='drawing':
     eligible=[i for i in g['members'] if i in players and i!=g['drawer']]
     if eligible and all(i in g['guessed'] for i in eligible):await finish_turn()
   await update()
 return ws
app=web.Application();app.router.add_get('/',index);app.router.add_get('/ws',handler)
for asset in ('manifest.webmanifest','sw.js','icon-192.png','icon-512.png','gymnopedie.mp3','clair-de-lune.mp3','zara-zara.mp3','karz-theme.mp3','ajnabi-hawaayein.mp3','ajnabi-hawaayein-instrumental.mp3','music-credits.txt'):
 async def serve_asset(req,filename=asset): return web.FileResponse(Path(__file__).with_name(filename),headers={'Cache-Control':'no-cache','Link':'</music-credits.txt>; rel="copyright"'})
 app.router.add_get('/'+asset,serve_asset)
if __name__=='__main__':web.run_app(app,host='0.0.0.0',port=int(os.environ.get('PORT','8770')))
