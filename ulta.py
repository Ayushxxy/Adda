"""Server-side clue/guess game; secrets are sent only to the current explainer."""
import random,re,time
CARDS=[
 ('Maggie',['noodles','noodle','2 minute','two minute','packet','instant']),('Chai',['tea','patti','doodh','milk','cup']),('Samosa',['aloo','potato','triangle','samosay']),('Pankha',['fan','hawa','ceiling','bijli']),('School',['teacher','school','student','class','padhai']),('Barish',['rain','paani','water','cloud','baarish']),('Mobile',['phone','call','mobile','screen','smartphone']),('Shaadi',['wedding','dulha','dulhan','marriage','marriage']),('Train',['rail','station','track','platform','railway']),('Machhar',['mosquito','bite','kaat','insect','machar']),('Chappal',['slipper','footwear','pair','shoe','chapal']),('Dost',['friend','yaar','buddy','dosti','dost']),('Mirror',['aaina','sheesha','reflection','glass','aayina']),('Exam',['paper','test','marks','pariksha','exam']),('Biryani',['rice','chawal','biryanee','chicken','pulao']),('Cricket',['bat','ball','wicket','virat','cricketer']),('Bus',['driver','ticket','bus','stop','vehicle']),('Mummy',['maa','mother','mom','mama','mummy']),('Toothbrush',['daant','teeth','brush','paste','tooth']),('Internet',['wifi','network','online','web','data']),('Kela',['banana','fruit','peela','yellow','kela']),('Pillow',['takia','takya','sir','head','sleep']),('Chashma',['glasses','spectacles','aankh','eye','lens']),('Cycle',['bicycle','pedal','wheel','bike','cycle']),('Doctor',['hospital','medicine','patient','dawai','doctor']),('Guitar',['music','strings','instrument','gitar','song']),('Camera',['photo','picture','selfie','lens','camera']),('Kutta',['dog','puppy','bark','bhau','kutta']),('Billi',['cat','meow','kitten','billi','mouse']),('Aam',['mango','fruit','summer','peela','aam']),('Taj Mahal',['agra','shahjahan','mumtaz','marble','taj']),('Ice Cream',['cold','ice','cream','cone','thanda']),('Laptop',['computer','keyboard','screen','pc','laptop']),('Police',['cop','thana','chor','uniform','police']),('Joota',['shoe','foot','pair','chappal','juta']),('TV',['television','remote','screen','channel','tv']),('Dhol',['drum','music','shaadi','baja','dhol']),('Rocket',['space','rocket','aasmaan','launch','nasa']),('Jalebi',['sweet','meetha','orange','mithai','jalebi']),('Baal',['hair','sir','head','kanga','baal'])]

def norm(s):
 s=re.sub(r'[^a-z0-9]+',' ',s.casefold()).strip()
 return ' '.join({'two':'2','minutes':'minute','mins':'minute','min':'minute','noodles':'noodle'}.get(w,w) for w in s.split())
def create(host,name):return {'kind':'ulta','host':host,'phase':'lobby','members':{host:{'name':name,'score':0}},'rounds':2,'turn':None,'round':0,'queue':[],'word':'','banned':[],'deadline':None,'messages':[],'guessed':set(),'winner':[],'used':[]}
def add(g,pid,name):
 if g['phase']!='lobby' or pid in g['members'] or len(g['members'])>=4:return False
 g['members'][pid]={'name':name,'score':0};return True
def start(g,players):
 ids=[i for i in g['members'] if i in players]
 if len(ids)<2:return False
 for p in g['members'].values():p['score']=0
 g.update(phase='playing',queue=[(r,i) for r in range(1,g['rounds']+1) for i in ids],winner=[],used=[],messages=[]);advance(g,players);return True
def advance(g,players):
 if sum(i in players for i in g['members'])<2:g.update(phase='finished',turn=None,deadline=None,winner=[],reason='Dost chala gaya.');return
 while g['queue'] and g['queue'][0][1] not in players:g['queue'].pop(0)
 if not g['queue']:
  best=max(p['score'] for p in g['members'].values());g.update(phase='finished',turn=None,deadline=None,winner=[i for i,p in g['members'].items() if p['score']==best],reason='Game complete!');return
 g['round'],g['turn']=g['queue'].pop(0);cards=[c for c in CARDS if c[0] not in g['used']];word,banned=random.choice(cards or CARDS);g['word']=word;g['banned']=banned;g['used'].append(word);g['deadline']=time.time()+60;g['guessed']=set();g['messages']=[]
def clue(g,pid,text):
 if g['phase']!='playing' or pid!=g['turn'] or not isinstance(text,str) or time.time()>=g['deadline']:return 'Not your turn.'
 text=' '.join(text.split())[:180];n=' '+norm(text)+' '
 if not text:return 'Kuch likho.'
 for term in [g['word']]+g['banned']:
  if ' '+norm(term)+' ' in n:return 'Banned clue use hua: '+term
 g['messages'].append({'name':g['members'][pid]['name'],'text':text,'clue':True});return ''
def guess(g,pid,text):
 if g['phase']!='playing' or pid==g['turn'] or pid not in g['members'] or pid in g['guessed'] or not isinstance(text,str) or time.time()>=g['deadline']:return False
 text=' '.join(text.split())[:180]
 if not text:return False
 if norm(text)==norm(g['word']):
  g['guessed'].add(pid);g['members'][pid]['score']+=100;g['members'][g['turn']]['score']+=50;g['messages'].append({'name':'Adda','text':g['members'][pid]['name']+' ne guess kar liya!','clue':False})
 elif ' '+norm(g['word'])+' ' in ' '+norm(text)+' ':return False
 else:g['messages'].append({'name':g['members'][pid]['name'],'text':text,'clue':False})
 return True
def public(g,players,pid):
 return {'kind':'ulta','host':g['host'],'phase':g['phase'],'rounds':g['rounds'],'round':g['round'],'turn':g['turn'],'deadline':g['deadline'],'members':[{'id':i,'name':p['name'],'score':p['score'],'connected':i in players,'guessed':i in g['guessed']} for i,p in g['members'].items()],'active':pid in g['members'],'word':g['word'] if pid==g['turn'] and g['phase']=='playing' else '', 'banned':g['banned'] if pid==g['turn'] and g['phase']=='playing' else [],'messages':g['messages'][-60:],'winner':g['winner'],'reason':g.get('reason','')}
