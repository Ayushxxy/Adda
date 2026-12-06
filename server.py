import asyncio, os, random, secrets, time
from pathlib import Path
from aiohttp import web
import ludo
import archery
import pool
import carrom
import math

WORDS={'easy': ['Apple', 'Banana', 'Mango', 'Watermelon', 'Pizza', 'Burger', 'Cake', 'Ice Cream', 'Samosa', 'Egg', 'Carrot', 'Coconut', 'Sun', 'Moon', 'Star', 'Cloud', 'Rainbow', 'Tree', 'Flower', 'Mountain', 'Fish', 'Cat', 'Dog', 'Elephant', 'Butterfly', 'Bird', 'Snake', 'Rabbit', 'House', 'Car', 'Bus', 'Train', 'Bicycle', 'Boat', 'Airplane', 'Rocket', 'Umbrella', 'Key', 'Lock', 'Clock', 'Phone', 'Camera', 'Television', 'Headphones', 'Guitar', 'Book', 'Pencil', 'Scissors', 'Ball', 'Kite'], 'hard': ['Volcano', 'Robot', 'Helicopter', 'Telescope', 'Lighthouse', 'Penguin', 'Octopus', 'Dinosaur', 'Pirate', 'Astronaut', 'Castle', 'Dragon', 'Turtle', 'Peacock', 'Monkey', 'Crab', 'Giraffe', 'Shark', 'Owl', 'Spider', 'Dolphin', 'Kangaroo', 'Camel', 'Lion', 'Bee', 'Ant', 'Crocodile', 'Jellyfish', 'Pineapple', 'Popcorn', 'Cupcake', 'Sandwich', 'Toothbrush', 'Backpack', 'Laptop', 'Microphone', 'Keyboard', 'Printer', 'Alarm Clock', 'Suitcase', 'Fan', 'Bed', 'Chair', 'Glasses', 'Candle', 'Gift', 'Crown', 'Balloon', 'Bat', 'Light Bulb'], 'very hard': ['Traffic Jam', 'Time Machine', 'Solar System', 'Roller Coaster', 'Haunted House', 'Flying Carpet', 'Space Station', 'Black Hole', 'Shooting Star', 'Tug of War', 'Hide and Seek', 'School Bus', 'Birthday Party', 'Magic Wand', 'Treasure Map', 'Video Call', 'Selfie Stick', 'Wedding Cake', 'Rain Dance', 'Superhero', 'Ghost Train', 'Hot Air Balloon', 'Ice Skating', 'Tennis Match', 'Cricket Match', 'Fishing Boat', 'Sand Castle', 'Jungle Safari', 'Space Suit', 'Alien Invasion', 'Sleeping Beauty', 'Broken Heart', 'Rock Paper Scissors', 'Traffic Police', 'Monkey King', 'Flying Saucer', 'Mountain Climber', 'Underwater City', 'Fire Breathing Dragon', 'Lost Key', 'Power Cut', 'Gold Medal', 'Pirate Ship', 'Water Gun', 'School Picnic', 'Ghost Hunter', 'Robot Dance', 'Magic Show', 'Tea Party', 'Rainy Day']}
assert all(len(x)==50 for x in WORDS.values())
players={}; game=None
COLORS=['#17212f','#f04770','#ff9b42','#f5c542','#36b78b','#4787eb','#9263d6','#ffffff']

def clean(s): return ' '.join(str(s).split())
def norm(s): return clean(s).casefold()
async def send(p,d):
 try: await p['ws'].send_json(d)
 except (ConnectionError,RuntimeError): pass
async def broadcast(d): await asyncio.gather(*(send(p,d) for p in list(players.values())),return_exceptions=True)
def player_state(pid):
 p=players[pid]; result={'type':'state','players':[{'id':i,'name':q['name']} for i,q in players.items()],'game':None}
 if not game:return result
 if game.get('kind') in ('ludo','archery','pool','carrom'):
  result['game']=({'ludo':ludo.public,'archery':archery.public,'pool':pool.public,'carrom':carrom.public}[game['kind']])(game,players,pid);result['game']['chat']=game.get('chat',[]);return result
 g=game; active=pid in g['members']; drawer=pid==g.get('drawer'); hint=''
 if g['phase']=='drawing':
  remaining=max(0,g['deadline']-time.time()); letters=[i for i,c in enumerate(g['word']) if c.isalpha()]; amount=len(letters) if remaining<=1 else min(max(0,len(letters)-1),int(len(letters)*max(0,60-remaining)/60)); reveal=set(g['hint_order'][:amount]);hint=''.join(c if (not c.isalpha() or i in reveal) else '_' for i,c in enumerate(g['word']))
 result['game']={'host':g['host'],'phase':g['phase'],'rounds':g['rounds'],'round':g.get('round',0),'members':[{'id':i,'name':x['name'],'score':x['score'],'connected':i in players,'guessed':i in g['guessed']} for i,x in g['members'].items()],'drawer':g.get('drawer'),'deadline':g.get('deadline'),'options':g['options'] if drawer and g['phase']=='choosing' else [],'word':g['word'] if drawer and g['phase']=='drawing' else '', 'hint':hint,'used':len(g['used']),'strokes':g['strokes'] if g['phase']=='drawing' else [],'active':active,'end_reason':g.get('end_reason',''),'chat':g.get('chat',[])}
 return result
async def update(): await asyncio.gather(*(send(p,player_state(i)) for i,p in list(players.items())),return_exceptions=True)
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
   if t=='leave_adda' and pid:
    break
   if not pid:
    if t!='join':continue
    name=clean(d.get('name',''))[:18]
    if not name:await ws.send_json({'type':'error','message':'Pehle apna naam likho.'});continue
    if len(players)>=4:await ws.send_json({'type':'error','message':'Adda abhi full hai. Kisi ke jaane par dobara try karna.'});continue
    pid=secrets.token_hex(8);players[pid]={'name':name,'ws':ws};await ws.send_json({'type':'joined','id':pid});await update();continue
   g=game
   if t=='leave_running' and g and pid in g['members'] and g['phase']!='lobby':
    kind=g.get('kind');remaining={i:p for i,p in players.items() if i!=pid};was_turn=g.get('turn')==pid;was_drawer=g.get('drawer')==pid
    if kind in ('pool','carrom','ludo') and g['phase']=='playing' and (was_turn or sum(i in remaining for i in g['members'])<2):
     (carrom if kind=='carrom' else pool if kind=='pool' else ludo).next_turn(g,remaining)
    if kind=='archery' and g['phase']=='playing' and (was_turn or sum(i in remaining for i in g['members'])<2):archery.advance(g,remaining)
    if kind=='carrom':
     for ball in g.get('balls',[]):
      if ball.get('owner')==pid:ball['p']=True
    del g['members'][pid]
    if g['host']==pid:g['host']=next((i for i in g['members'] if i in players),None)
    if not g['members'] or not g['host']:
     if not kind:g['generation']+=1
     game=None
    elif not kind and g['phase'] in ('drawing','choosing') and (was_drawer or len(g['members'])<2):await finish_turn()
    elif not kind and g['phase']=='drawing':
     eligible=[i for i in g['members'] if i in players and i!=g['drawer']]
     if eligible and all(i in g['guessed'] for i in eligible):await finish_turn()
    await update();continue
   if t=='game_chat' and g:
    text=clean(d.get('text',''))[:180]
    if not text:continue
    if not g.get('kind') and g.get('phase')=='drawing' and g.get('word') and norm(g['word']) in norm(text):
     await send(players[pid],{'type':'chat_error','message':'Secret word chat mein mat likho! Guess box use karo.'});continue
    await append_game_chat(g,pid,text);continue
   if t=='create_pool' and not g:
    game=pool.create(pid,players[pid]['name']);await update();continue
   if t=='create_carrom' and not g:
    game=carrom.create(pid,players[pid]['name']);await update();continue
   if g and g.get('kind') in ('pool','carrom'):
    engine=pool if g['kind']=='pool' else carrom
    if t=='join_game':engine.add(g,pid,players[pid]['name'])
    elif t=='start' and g['phase']=='lobby' and pid==g['host']:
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
     elif pid==g['host']:g['host']=next(iter(g['members']))
    elif t=='back' and g['phase']=='finished' and pid==g['host']:game=None
    elif t=='replay' and g['phase']=='finished' and pid==g['host']:
     g['members']={i:{'name':players[i]['name'],'score':0} for i in g['members'] if i in players};g['phase']='lobby';g['animating']=False;g['winner']=[];g['turn']=None;g['balls']=[]
     if len(g['members'])>=2:engine.start(g,players)
    await update();continue
   if t=='create_archery' and not g:
    game=archery.create(pid,players[pid]['name']);await update();continue
   if g and g.get('kind')=='archery':
    if t=='join_game':archery.add(g,pid,players[pid]['name'])
    elif t=='archery_rounds' and g['phase']=='lobby' and pid==g['host'] and type(d.get('value')) is int and d['value'] in (2,3,4,8):g['total_rounds']=d['value']
    elif t=='start' and g['phase']=='lobby' and pid==g['host']:
     if not archery.start(g,players):await send(players[pid],{'type':'error','message':'Game start karne ke liye 2 players chahiye.'});continue
    elif t=='archery_shoot':
     shot=archery.shoot(g,pid,d.get('x'),d.get('y'),d.get('power'))
     if shot:
      await broadcast({'type':'archery_shot','shot':shot});await update();await asyncio.sleep(shot['duration']+.25)
      if game is g and g['phase']=='playing':g['animating']=False;archery.advance(g,players)
    elif t=='leave_game' and g['phase']=='lobby' and pid in g['members']:
     del g['members'][pid]
     if not g['members']:game=None
     elif pid==g['host']:g['host']=next(iter(g['members']))
    elif t=='back' and g['phase']=='finished' and pid==g['host']:game=None
    elif t=='replay' and g['phase']=='finished' and pid==g['host']:
     g['members']={i:{'name':players[i]['name'],'score':0,'shots':[]} for i in g['members'] if i in players};g['phase']='lobby';g['turn']=None;g['round']=0;g['queue']=[];g['winner']=[];g['last_shot']=None;g['animating']=False;g['reason']='';g['wind']=0
     if len(g['members'])>=2:archery.start(g,players)
    await update();continue
   if t=='create_ludo' and not g:
    game=ludo.create(pid,players[pid]['name']);await update();continue
   if g and g.get('kind')=='ludo':
    if t=='join_game':ludo.add(g,pid,players[pid]['name'])
    elif t=='start' and g['phase']=='lobby' and pid==g['host']:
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
     elif pid==g['host']:g['host']=next(iter(g['members']))
    elif t=='back' and g['phase']=='finished' and pid==g['host']:game=None
    elif t=='replay' and g['phase']=='finished' and pid==g['host']:
     g['members']={i:{'name':players[i]['name'],'color':p['color'],'tokens':[-1]*4} for i,p in g['members'].items() if i in players};g['phase']='lobby';g['turn']=None;g['dice']=None;g['last_dice']=None;g['winner']=None;g['legal']=[];g['consecutive_sixes']=0;g['notice']='Join karke game shuru karo.'
    await update();continue
   if t=='create_game' and not g:
    game={'host':pid,'phase':'lobby','rounds':2,'members':{pid:{'name':players[pid]['name'],'score':0}},'queue':[],'drawer':None,'deadline':None,'word':'','options':[],'guessed':set(),'used':set(),'strokes':[],'round':0,'generation':0};await event(players[pid]['name']+' created a game.');await update()
   elif t=='join_game' and g and g['phase']=='lobby' and pid not in g['members']:
    g['members'][pid]={'name':players[pid]['name'],'score':0};await update()
   elif t=='rounds' and g and g['phase']=='lobby' and pid==g['host'] and d.get('value') in (2,4,8):g['rounds']=d['value'];await update()
   elif t=='start' and g and g['phase']=='lobby' and pid==g['host']:
    connected=[i for i in g['members'] if i in players]
    if len(connected)<2:await send(players[pid],{'type':'error','message':'Game start karne ke liye 2 players chahiye.'});continue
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
    g['members']={i:{'name':players[i]['name'],'score':0} for i in g['members'] if i in players}; g['phase']='lobby';g['end_reason']='';g['queue']=[];g['round']=0;g['used']=set();g['word']='';g['strokes']=[];g['deadline']=None;g['drawer']=None;g['generation']+=1;await update()
   elif t=='back' and g and g['phase']=='finished' and pid==g['host']:
    g['generation']+=1;game=None;await update()
   elif t=='leave_game' and g and g['phase']=='lobby' and pid in g['members']:
    del g['members'][pid]
    if not g['members']:game=None
    elif pid==g['host']:g['host']=next(iter(g['members']))
    await update()
 finally:
  if pid and pid in players:
   del players[pid];g=game
   if g and g.get('kind')=='archery':
    if g['phase']=='lobby' and pid in g['members']:del g['members'][pid]
    if g['host']==pid:g['host']=next((i for i in g['members'] if i in players),next(iter(players),None))
    if not players or not g['host']:game=None
    elif g['phase']=='playing' and (pid==g['turn'] or len([i for i in g['members'] if i in players])<2):archery.advance(g,players)
    await update();return ws
   if g and g.get('kind') in ('pool','carrom'):
    if g['phase']=='lobby' and pid in g['members']:del g['members'][pid]
    if g['host']==pid:g['host']=next((i for i in g['members'] if i in players),next(iter(players),None))
    if not players or not g['host']:game=None
    elif g['phase']=='playing' and (len([i for i in g['members'] if i in players])<2 or (pid==g['turn'] and not g['animating'])):(carrom if g['kind']=='carrom' else pool).next_turn(g,players)
    await update();return ws
   if g and g.get('kind')=='ludo':
    if g['phase']=='lobby' and pid in g['members']:del g['members'][pid]
    if g['host']==pid:g['host']=next((i for i in g['members'] if i in players),next(iter(players),None))
    if not players or not g['host']:game=None
    elif g['phase']=='playing' and (pid==g['turn'] or len([i for i in g['members'] if i in players])<2):ludo.next_turn(g,players)
    await update();return ws
   if g and pid in g['members']:
    if g['phase']=='lobby':del g['members'][pid]
    if g['host']==pid:
     g['host']=next((i for i in g['members'] if i in players),next(iter(players),None))
    if not players or not g['host']:g['generation']+=1;game=None
    elif g['phase'] in ('drawing','choosing') and (pid==g['drawer'] or len([i for i in g['members'] if i in players])<2):await finish_turn()
    elif g['phase']=='drawing':
     eligible=[i for i in g['members'] if i in players and i!=g['drawer']]
     if eligible and all(i in g['guessed'] for i in eligible):await finish_turn()
   await update()
 return ws
app=web.Application();app.router.add_get('/',index);app.router.add_get('/ws',handler)
for asset in ('manifest.webmanifest','sw.js','icon-192.png','icon-512.png','gymnopedie.mp3','clair-de-lune.mp3','zara-zara.mp3','karz-theme.mp3','music-credits.txt'):
 async def serve_asset(req,filename=asset): return web.FileResponse(Path(__file__).with_name(filename),headers={'Cache-Control':'no-cache','Link':'</music-credits.txt>; rel="copyright"'})
 app.router.add_get('/'+asset,serve_asset)
if __name__=='__main__':web.run_app(app,host='0.0.0.0',port=int(os.environ.get('PORT','8770')))
