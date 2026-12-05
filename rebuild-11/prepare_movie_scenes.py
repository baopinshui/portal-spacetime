from pathlib import Path
import json,math
O=Path(__file__).resolve().parent;R=O.parent;recipes=O/'recipes/视频输出';dest=R/'视频输出/新度规高精度';dest.mkdir(parents=True,exist_ok=True)
shots=[]
def add(id,name,p,group,view):
    scene=json.loads(p.read_text(encoding='utf8'));scene['params'].update(a=.3,h=.6/math.pi)
    scene['elasticResult']['asset']=name+'.psolid.gz'
    if id=='00_rel_center_overview':scene['offlineIncomingIsometry']={'rotation':[-1,1,-1],'translation':[-1,0,0]}
    target=dest/(id+'.scene.json');target.write_text(json.dumps(scene,ensure_ascii=False,indent=2),encoding='utf8')
    shots.append(dict(id=id,name=name,asset=name+'.psolid.gz',scene=str(target),capture='newmetric-'+id,group=group,view=view))
add('00_rel_center_overview','rel_center',recipes/'双门同框/camera.scene.json','40','overview')
for kind in ['rel','soft','hard']:
    for view in ['entry','exit']:add(kind+'_'+view,kind+'_center',recipes/'中心扫过三组'/(kind+'_'+view+'.scene.json'),'40',view)
old=json.loads((recipes/'滚转与翻转_十一段/manifest.json').read_text(encoding='utf8'))
for shot in old['shots']:add(shot['id'],shot['name'],recipes/'滚转与翻转_十一段'/(shot['id']+'.scene.json'),'110',shot['view'])
(dest/'manifest.json').write_text(json.dumps(dict(metric='common-motion-flat',width=1920,height=1080,fps=60,shots=shots,segments110=old['segments']),ensure_ascii=False,indent=2),encoding='utf8')
print('Prepared',len(shots),'shots at',dest)
