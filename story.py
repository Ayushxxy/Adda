"""Cooperative, timed 2–4 player Adda storytelling. All times are server-authoritative."""
import random,time
OPENINGS=[
 'Raat ke do baje phone par principal ka message aaya...',
 'Subah fridge khola toh andar se awaaz aayi...',
 'Shaadi mein dulha stage par aaya, lekin uske haath mein...',
 'Mohalle ke WhatsApp group mein achanak ek photo aayi...',
 'Interview shuru hote hi boss ne ek ajeeb sawaal poocha...',
 'Train chali aur saamne wali seat par baitha insaan bola...',
 'School ki chhutti hui, par gate par khada tha...',
 'Chai ki dukaan par aaj udhaar ke badle mil raha tha...',
 'Ek din hamare group ko achanak celebrity bana diya gaya...',
 'Lift ruki aur andar ghuste hi sabne dekha...',
 'Delivery wale ne bell bajayi aur bola, parcel toh hai lekin...',
 'Ek bandar ne phone uthaya aur pehla message bheja...',
 'Exam mein question paper khola toh sabse upar likha tha...',
 'Ghar ki chhat par ek spaceship utari aur usmein se nikla...',
 'Raat ki party mein kisi ne mic uthaya aur announce kiya...',
 'Mummy ne mere room se ek mystery box nikala...',
 'Ek shaam dost ne bola, bhai ek chhota sa kaam hai...',
 'Alarm baja, aankh khuli aur main seedha TV par tha...',
 'Police ne roka aur mere bag se nikal aaya...',
 'Aaj society ki meeting mein sabse bada mudda tha...',
]
OPENINGS += ['Aaj gali mein ek bakra mayor ban gaya...', 'Dost ne ek purani chaabi di aur kaha...', 'Auto wala bola meter se chalunga lekin...', 'Phone ne khud se group mein message bhej diya...', 'Nani ke purse mein ek anokha button mila...', 'Station par announcement hui ki agli train seedha...', 'School ke annual function mein mic kiske haath laga...', 'Aaj subah ghar ke darwaze par likha tha...', 'Dost ne kaha usne ek secret business shuru kiya hai...', 'Shaadi mein DJ ne achanak music band karke kaha...', 'Ek billi roz meri balcony mein meeting karti thi...', 'Sab doston ko ek mystery envelope mila...', 'Bijli gayi toh poori building ne dekha...', 'Principal ne assembly mein sabko ek surprise diya...', 'Chaat wale ne aaj menu par naya item likha...', 'Ek galat parcel ne poore mohalla ko hila diya...', 'Padosi ne ek din balcony se awaaz lagai...', 'Hum picnic pe nikle par bus ka driver nikla...', 'Ek purane phone mein future se photo aayi...', 'Sabzi mandi mein aaj auction chal raha tha...', 'Ek robot ne ghar ka kaam karne se pehle condition rakhi...', 'Kisi ne dosti ke group ka naam badal kar rakha...', 'Exam ke beech achanak ceiling se gira...', 'Birthday cake kaatne gaye toh cake bola...', 'Ek aadmi ne chai mein biscuit duboya aur phir...', 'Ghar ke bahar ek ghoda delivery lekar aaya...', 'Dost ka naya hairstyle dekhte hi dadi boli...', 'Remote dabaya aur TV se koi bahar aa gaya...', 'Sabko free vacation mila, lekin destination tha...', 'Raat ko ek unknown number ne location bheji...']
TWISTS=['Agli line mein ek unexpected guest lao.','Kisi ka secret achanak saamne lao.','Ek phone call se sab ulta kar do.','Ek jaanwar ko story mein ghusa do.','Scene shaadi mein pahunchao.','Kisi ko galat pehchaan liya jaaye.','Ek ajeeb cheez achanak bolne lage.','Ab ek dost ki entry karao.','Sabko achanak bhaagna pade.','Ek chhoti si cheez bada lafda bana de.']
TWISTS += ['Ek ajeeb delivery aa jaaye.', 'Sabko apna naam badalna pade.', 'Achanak bijli chali jaaye.', 'Ek purana dost wapas aa jaaye.', 'Ek galat message group mein bhej do.', 'Koi secret darwaza khul jaaye.', 'Sabko ek naya rule maanna pade.', 'Ek dramatic announcement ho.', 'Ek bandar kuch important utha le.', 'Scene ko school pahunchao.', 'Ek auto driver entry kare.', 'Koi galat costume pehen ke aa jaaye.', 'Ek cheez gayab ho jaaye.', 'Kisi ki mummy phone kar de.', 'Kisi ko award mil jaaye.', 'Ek sach galti se nikal jaaye.', 'Sabko dance karna pade.', 'Ek talking phone introduce karo.', 'Achanak mausam badal jaaye.', 'Kisi ko wrong number se call aaye.', 'Ek celebrity achanak dikhe.', 'Ek purani photo mil jaaye.', 'Ek secret competition shuru karo.', 'Kisi ko stage par bulao.', 'Ek pet ka role badha do.', 'Ab story train mein pahunchao.', 'Ek naya suspect introduce karo.', 'Sabka plan ulta ho jaaye.', 'Ek surprise gift aa jaaye.', 'Koi dramatic entry maar de.', 'Ek chhota jhooth bada ho jaaye.', 'Scene ko chai ki dukaan par le jao.', 'Ek strange poster dikhe.', 'Achanak countdown shuru ho.', 'Kisi ko invisible bana do.', 'Ek random question poochha jaaye.', 'Koi khud ko boss announce kare.', 'Ek funny misunderstanding lao.', 'Ek khaane ki cheez hero ban jaaye.', 'Ek mysterious awaaz sunai de.']
LIMIT={2:100,4:220,8:380}; TURN={2:25,4:40,8:65}
def create(host,name):
 return {'kind':'story','host':host,'phase':'lobby','members':{host:{'name':name,'score':0}},'minutes':2,'turn':None,'deadline':None,'turn_deadline':None,'lines':[],'twist':'','winner':[]}
def add(g,pid,name):
 if g['phase']!='lobby' or pid in g['members'] or len(g['members'])>=4:return False
 g['members'][pid]={'name':name,'score':0};return True
def start(g,players):
 ids=[i for i in g['members'] if i in players]
 if len(ids)<2:return False
 now=time.time();g.update(phase='playing',turn=ids[0],deadline=now+g['minutes']*60,turn_deadline=now+TURN[g['minutes']],lines=[{'name':'Adda','text':random.choice(OPENINGS)}],twist='',winner=[]);return True
def advance(g,players):
 ids=[i for i in g['members'] if i in players]
 if len(ids)<2:g.update(phase='finished',turn=None,turn_deadline=None,reason='Dost chala gaya — kahani yahin khatam.');return
 allids=list(g['members']);old=allids.index(g['turn']) if g['turn'] in allids else -1
 g['turn']=next(allids[(old+j)%len(allids)] for j in range(1,len(allids)+1) if allids[(old+j)%len(allids)] in ids)
 g['turn_deadline']=min(g['deadline'],time.time()+TURN[g['minutes']]);g['twist']=random.choice(TWISTS) if len(g['lines'])%3==0 else ''
def submit(g,pid,text,players):
 if g['phase']!='playing' or g['turn']!=pid or time.time()>=g['deadline'] or time.time()>=g['turn_deadline']:return False
 if not isinstance(text,str):return False
 text=' '.join(text.split())
 if not text or len(text)>LIMIT[g['minutes']]:return False
 g['lines'].append({'name':g['members'][pid]['name'],'text':text});advance(g,players);return True
def public(g,players,pid):
 return {k:g.get(k) for k in ('kind','host','phase','minutes','turn','deadline','turn_deadline','lines','twist','winner','reason')} | {'members':[{'id':i,'name':p['name'],'score':0,'connected':i in players} for i,p in g['members'].items()],'active':pid in g['members'],'limit':LIMIT[g['minutes']]}
