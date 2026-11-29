import json, shutil
from pathlib import Path

base=Path(__file__).resolve().parent.parent
src=base/'la-thu-vong-quanh-the-gioi-v2'
dst=base/'la-thu-vong-quanh-the-gioi-v3'
dst.mkdir(exist_ok=True)
for n in ('voice.wav','script.txt','voice_script.txt','timing.json','lang.txt'):
    shutil.copy2(src/n,dst/n)
story=json.loads((src/'story.json').read_text(encoding='utf8'))
old=story['shots']
new=[
    dict(kind='letter_scene',s=[0],scene='exterior',action='',chars=[],whip=False,cam={'zoom':[1,1.12],'focus':[[1000,510],[1000,510]]}),
    dict(kind='letter_scene',s=[1],scene='workshop',action='tidy',chars=[],whip=False,cam={'zoom':[1.6,1.65],'focus':[[1370,580],[1370,580]]}),
    dict(kind='letter_scene',s=[2,3],scene='workshop',action='drawer_drop',chars=[],whip=False,sfx=[{'name':'paper','at':'kéo'},{'name':'thud','at':'cộp'}]),
]
new.extend(old[3:])
for i,s in enumerate(new):
    if s.get('s')==[67,68]:
        new[i]=dict(kind='letter_scene',s=[67],scene='exterior',action='',chars=[],whip=False)
        new.insert(i+1,dict(kind='letter_scene',s=[68],scene='desk',action='return',chars=[],whip=False))
        break
for s in new:
    if s.get('kind')=='letter_scene': s['revision']='physical-continuity-v3'
    if s.get('action') in ('tidy','drawer_drop','write','reply','handover','post','repair'):
        s['revision']='physical-continuity-v3-final'
    if s.get('action')=='post' and s.get('chars'): s['chars'][0]['x']=1100
    if s.get('action')=='stamp' or s.get('scene')=='exterior': s['revision']='physical-continuity-v3-final-labels'
story['shots']=new
story['title']='La Thu Vong Quanh The Gioi V3'
(dst/'story.json').write_text(json.dumps(story,ensure_ascii=False,indent=2),encoding='utf8')
print(dst)
