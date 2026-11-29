"""Create an independent physical-scene revision, retaining the approved narration."""
import json, shutil
from pathlib import Path

root=Path(__file__).resolve().parent
dest=root.parent/'la-thu-vong-quanh-the-gioi-v2'
dest.mkdir(exist_ok=True)
for name in ('lang.txt','script.txt','voice.wav','voice_script.txt','timing.json'):
    shutil.copy2(root/name,dest/name)
old=json.loads((root/'story.json').read_text(encoding='utf-8'))
cast=old['cast']
cast['postal']={'skin':'olive','outfit':'suit','color':'#4D6377','hair':'short','hat':'cap','hair_col':'#3B3029'}
cast['baker']={'skin':'tan','outfit':'dress','color':'#AD6B58','hair':'curly','hair_col':'#584236'}
cast['lan']={'skin':'tan','outfit':'dress','color':'#BB7D80','hair':'long','hair_col':'#352C2B'}

def actor(name,x=650,emotion='thinking',pose='idle',**kw):
    return dict(id=name,x=x,emotion=emotion,pose=pose,**kw)

shots=[]
def shot(s,scene,action='',chars=None,**kw):
    shots.append(dict(kind='letter_scene',s=s,scene=scene,action=action,chars=chars or [],whip=False,**kw))

shot([0,1],'workshop',chars=[actor('an',680,'calm')])
shot([2],'workshop','drawer',[actor('an',880,'thinking','hold')],sfx=[{'name':'paper','at':'kéo'}])
shot([3],'workshop','fall',[actor('an',650,'shocked','hold')],sfx=[{'name':'thud','at':'rơi'}])
shot([4,6],'desk','address')
shot([7,8],'desk','stamp')
shot([9,10],'post',chars=[actor('an',650),actor('postal',1260,pose='think')])
shot([11,13],'post','handover',[actor('an',860),actor('postal',1370,pose='shrug',talk=[11,12])])
shot([14,15],'post','vanish',[actor('an',650,'shocked')])
shot([16,17],'desk','return')
shot([18,19],'desk','address',destination='Bến Cạn')
shot([20,21],'bakery',chars=[actor('an',650),actor('baker',1050,'smile','point')])
shot([22,23],'mailbox','post',[actor('an',1050,'thinking','hold')],motion_at='bỏ',sfx=[{'name':'paper','at':'bỏ'},{'name':'tick','at':'lách cách'}])
shot([24,25],'desk','mountain')
shot([26,27],'workshop','reply',[actor('an',700,'thinking','think')])
shots.extend([dict(s=s['s'],kind='map',places=s['places'],vehicle=s['vehicle'],at=0,whip=False) for s in old['shots'] if s['kind']=='map'])
shot([30],'station',chars=[actor('an',640),actor('minh',1230,'tired')])
shot([31,32],'station','handover',[actor('an',860),actor('minh',1370,'shocked','hold')])
shot([33,34],'coast',chars=[actor('lan',650,'calm','wave')])
shot([35],'storm','storm')
shot([36],'station','train')
shot([37,38],'station',chars=[actor('an',650,'worried','present',talk=[37]),actor('minh',1200,'sad','think',talk=[38])])
shot([39,41],'station',chars=[actor('an',620),actor('minh',1200,'sad','present',talk=[40,41])])
shot([42],'station','train')
shot([43,44],'lighthouse',chars=[actor('an',430,'tired'),actor('minh',780,'calm','point')])
shot([45,46],'radio','repair',[actor('hai',940,'thinking','hold')])
shot([47,48],'radio','handover',[actor('an',860,'calm','present'),actor('hai',1370,'shocked','hold')])
shot([49,50],'radio','reply',[actor('hai',950,'sad','hold')])
shot([51],'letter','open')
shot([52,53],'letter','read',letter_lines=['Hải,','Nếu cậu nhận được thư này,','nghĩa là tớ đã không kịp trở lại.','Đừng chờ dưới ngọn đèn nữa.'])
shot([54],'letter','read',letter_lines=['Hãy sống một cuộc đời thật rộng,','rồi kể cho tớ nghe','bằng những lá thư.','Lan'])
shot([55,57],'radio','reply',[actor('hai',730,'sad','hold'),actor('minh',1230,'sad')])
shot([58,59],'radio',chars=[actor('hai',800,'sad','think'),actor('an',1320,'sad')])
shot([60,63],'coast',chars=[actor('minh',680,'calm','present'),actor('hai',1000,'sad','present_left')])
shot([64,66],'coast',chars=[actor('an',620,'thinking','present',talk=[64]),actor('minh',1030,'smile','explain',talk=[65,66])])
shot([67,68],'workshop','reply',[actor('an',650,'thinking')])
shot([69],'desk','photo')
shot([70],'mailbox',chars=[actor('an',650,'smile')])
shot([71],'desk','write')
shot([72],'mailbox','post',[actor('an',1050,'smile','hold')],motion_at=0,sfx=[{'name':'tick','at':0.5}])
shot([73,74],'mailbox',chars=[actor('an',650,'calm','think')])
shot([75],'street',chars=[actor('an',650,'smile',walk=[650,1050])])
for s in shots:
    if s.get('kind')!='letter_scene': continue
    if s['action'] in ('drawer','post','receive','handover','repair'): s['revision']='bounded-single-arm-v2'
    if s['action'] in ('address','stamp','mountain','return','read','open','photo','write'):
        s['cam']={'zoom':[1.25,1.33],'focus':[[960,540],[960,540]]}
    if s['action'] in ('drawer','fall'):
        s['cam']={'zoom':[1.3,1.4],'focus':[[1050,740],[1050,740]]}
    if s['action']=='repair': s['cam']={'zoom':[1.3,1.38],'focus':[[1120,670],[1120,670]]}
(dest/'story.json').write_text(json.dumps(dict(title='La Thu Vong Quanh The Gioi V2',mood='calm',cast=cast,shots=shots),ensure_ascii=False,indent=2),encoding='utf-8')
print(dest)
