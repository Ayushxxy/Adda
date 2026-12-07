"""Private collaborative drawing layers; reveal only when all are ready or time expires."""
import random,time,math
PROMPTS=[
 ('Shaadi wala superhero','Sir aur body banao: superhero, gale mein phoolon ki mala.','Kamar se neeche banao: superhero suit aur ek chappal.','Shaadi ka funny stage aur decoration banao.'),
 ('Gym wala baba','Sir aur body banao: baba, daadhi aur muscles.','Kamar se neeche banao: dhoti aur giant sneakers.','Gym ka background aur ek chhota dumbbell banao.'),
 ('Interview dene aaya alien','Alien ka sir aur body: teen aankhein aur tie.','Alien ki do ajeeb taangein aur formal shoes banao.','Office ki kursi aur interviewer ka desk banao.'),
 ('Party mein gaya samosa','Samosa ka upper half: aankhein, smile aur party hat.','Samosa ke neeche taangein aur dancing shoes banao.','Party lights aur cake banao.'),
 ('Police wala bandar','Bandar ka sir aur body: police cap aur mooch.','Kamar se neeche: police uniform aur bade boots.','Traffic signal aur ek chhota auto banao.'),
 ('School ka dinosaur','Dinosaur ka sir aur body: school bag aur chashma.','Neeche do dinosaur legs aur school shoes banao.','Classroom aur blackboard banao.'),
 ('DJ waali billi','Billi ka sir aur body: headphones aur goggles.','Neeche do legs aur dance shoes banao.','DJ desk aur disco lights banao.'),
 ('Chai wala astronaut','Astronaut ka helmet aur body: haath mein chai.','Neeche space suit aur bade space boots banao.','Chaand aur kuch funny stars banao.'),
 ('Raja of traffic jam','Raja ka sir aur body: crown aur gusse wala face.','Neeche royal pajama aur hawaai chappal banao.','Traffic aur do funny horns banao.'),
 ('Sone wala robot','Robot ka sir aur body: sleepy eyes aur nightcap.','Neeche robot legs aur fluffy slippers banao.','Bed aur alarm clock banao.'),
]
COLORS=['#17212f','#f04770','#ff9b42','#f5c542','#36b78b','#4787eb','#9263d6','#ffffff']
def create(host,name):return {'kind':'halfdraw','host':host,'phase':'lobby','members':{host:{'name':name,'score':0}},'duration':90,'prompt':None,'roles':{},'strokes':{},'tagline':'','ready':set(),'deadline':None,'winner':[]}
def add(g,pid,name):
 if g['phase']!='lobby' or pid in g['members'] or len(g['members'])>=4:return False
 g['members'][pid]={'name':name,'score':0};return True
def start(g,players):
 ids=[i for i in g['members'] if i in players]
 if len(ids)<2:return False
 random.shuffle(ids);g.update(phase='playing',prompt=random.choice(PROMPTS),roles={p:i for i,p in enumerate(ids)},strokes={p:[] for p in ids},ready=set(),deadline=time.time()+90,tagline='',winner=[],reason='');return True
def stroke(g,pid,a,b,color,width):
 if g['phase']!='playing' or pid not in g['roles'] or g['roles'][pid]>2 or pid in g['ready'] or time.time()>=g['deadline']:return False
 if not isinstance(a,list) or not isinstance(b,list) or len(a)!=2 or len(b)!=2 or not all(type(v) in (int,float) and math.isfinite(v) and 0<=v<=1 for v in a+b) or color not in COLORS or type(width) not in (int,float) or not 1<=width<=25:return False
 if len(g['strokes'][pid])>=1200:return False
 g['strokes'][pid].append({'a':a,'b':b,'color':color,'width':width});return True
def done(g,pid,text=''):
 if g['phase']!='playing' or pid not in g['roles'] or pid in g['ready']:return False
 if g['roles'][pid]==3:
  if not isinstance(text,str):return False
  g['tagline']=' '.join(text.split())[:80] or 'Bina naam ka superstar'
 g['ready'].add(pid)
 if len(g['ready'])==len(g['roles']):finish(g)
 return True
def finish(g):g.update(phase='finished',deadline=None,reason='Masterpiece ready!')
def public(g,players,pid):
 role=g['roles'].get(pid);playing=g['phase']=='playing';finished=g['phase']=='finished';prompt=g['prompt'];instructions=[prompt[1],prompt[2],prompt[3],'Is character ka funny naam ya tagline likho.'] if prompt else []
 layers={}
 if playing and role is not None and role<3:layers[str(role)]=g['strokes'].get(pid,[])
 if finished:layers={str(r):g['strokes'].get(i,[]) for i,r in g['roles'].items() if r<3}
 return {'kind':'halfdraw','host':g['host'],'phase':g['phase'],'members':[{'id':i,'name':p['name'],'score':0,'connected':i in players,'ready':i in g['ready']} for i,p in g['members'].items()],'active':pid in g['members'],'deadline':g['deadline'],'prompt':prompt[0] if prompt else '', 'role':role,'instruction':instructions[role] if role is not None else '', 'layers':layers,'tagline':g['tagline'] if finished else '', 'winner':[],'reason':g.get('reason','')}
