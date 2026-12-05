import pathlib,json
ROOT=pathlib.Path(__file__).resolve().parent.parent
OUT=ROOT/'视频输出'/'中心扫过三组'
OUT.mkdir(parents=True,exist_ok=True)
for case in ['rel','soft','hard']:
 for view in ['entry','exit']:
  s=json.loads((ROOT/'examples'/'elastic-results'/f'{case}_center.scene.json').read_text(encoding='utf8'))
  C=s['settings']['lightSpeed'];entry=view=='entry';T=-3 if entry or C>1 else 1.6
  s['settings'].update(fov=120,rayMode=0,rayMix=0,doppler=True,colorShift=True,timeScale=1,transferEnabled=False,dynamicScale=1)
  s['elasticResult'].update(color=1,section=True,axis=1,side=1,cut=0,opacity=.2)
  s['camera'].update(mode='free',state={'chart':0,'q':[3,.85,-1.65] if entry else [-10,1.1,6]},forward=[0,-.2,1] if entry else [0,-.5,-6],coordinateTime=T*C,properTime=T*C)
  (OUT/f'{case}_{view}.scene.json').write_text(json.dumps(s,ensure_ascii=False,indent=2),encoding='utf8')
print(OUT)
