import pathlib,json,math,sys,re
from PIL import Image
ROOT=pathlib.Path(__file__).resolve().parent.parent;OUT=pathlib.Path(next((s.split('=',1)[1] for s in sys.argv if s.startswith('--output-dir=')),str(ROOT/'视频输出'/'中心扫过三组')))
report=[];collection=[]
for case in ['rel','soft','hard']:
 for view in ['entry','exit']:
  scene=json.loads((OUT/f'{case}_{view}.scene.json').read_text(encoding='utf8'))
  frames=json.loads((ROOT/'elastic-view'/f'video-{case}-{view}'/'frames.json').read_text(encoding='utf8'))
  C=scene['settings']['lightSpeed'];assert len(frames)==600
  initial=frames[0]['camera'];maxerror=0;charts=set()
  for i,f in enumerate(frames):
   cam=f['camera'];charts.add(cam['state']['chart']);u=f['uniforms']
   err=abs((cam['properTime']-initial['properTime'])/C-i/60);maxerror=max(maxerror,err)
   assert cam['mode']=='free';assert all(math.isfinite(x) for x in cam['state']['q']+cam['U']+sum(cam['E'],[]))
   assert u['uDoppler']['args']==[1] and u['uColorShift']['args']==[1]
   assert abs(u['uTanHalfFov']['args'][0]-math.sqrt(3))<1e-12
   assert u['uSolidColor']['args']==[1] and u['uSolidAxis']['args']==[1]
   assert u['uSolidCut']['args'][0][0]==0 and u['uSolidCut']['args'][0][3]==1
   if view=='exit':assert cam['state']==initial['state'] and cam['U']==[1,0,0,0]
  assert maxerror<1e-8,(case,view,maxerror)
  assert scene['settings']['rayMode']==scene['settings']['rayMix']==0
  report.append({'case':case,'view':view,'frames':600,'fps':60,'cameraProperDuration':10,'maxProperTimeErrorSeconds':maxerror,'startCoordinateSeconds':initial['coordinateTime']/C,'lastCoordinateSeconds':frames[-1]['camera']['coordinateTime']/C,'charts':sorted(charts),'renderSize':[1920,1080]})
  collection.append({'name':case+' · '+('随动入射' if view=='entry' else '静止出射'),'scene':scene})
for case in ['rel','soft','hard']:
 bbox=Image.open(OUT/f'{case}_label.png').getbbox();assert bbox[2]-bbox[0]<=384
(OUT/'场景与时钟核对.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
(OUT/'六个视角.scenes.json').write_text(json.dumps({'version':'portal-scene-collection-1','scenes':collection},ensure_ascii=False,indent=2),encoding='utf8')
(OUT/'制作说明.txt').write_text('''中心扫过三组对照
最终文件：中心扫过_三组对照_30s.mp4
顺序：相对论组 → SI 软材料组 → SI 硬材料组，各 10 秒。
左侧：随动入射；右侧：静止出射。两个原画面都从 1920×1080 居中裁到 960×1080，再左右拼接。
所有视频 60 fps。单段对应相机 10 个固有秒；600 帧按 k/60 采样，k=0…599。
相机均为飞行模式、初始静止、无后续输入。入射相机在方块后上方，随后按完整时空联络输运；出射相机在静止门外保持静止。
入射起始坐标时刻 -3 s；相对论出射起始时刻 1.6 s，用于补偿不同观察距离的光行时；SI 出射起始时刻 -3 s。
两个画面各自按相机固有时间播放，并非同一全局坐标时间的同步切片。
渲染使用 v3.9.5 的真实 GLSL、完整含时零测地线、CPU 相机输运以及已保存的高精度材料世界管。
原生 OpenGL 离屏逐帧渲染，1920×1080 原生计算，无图像放大或帧插值。
FOV 120°；场景红蓝移和亮度效应开启；应力/应变配色自身不参与相对论颜色和亮度变换；材料 Y=0 剖面；Y 正半侧外表面透明度 0.2。
应力色标沿用各数据集自己的最大应力，不将三组不同量级的应力强行共用一个色标。
R=2 m，轴距=3 m=1.5R，门心线速度=0.4 m/s；方块半宽0.44 m、边长0.88 m。
文字中的 ρ 是参考密度，使用比剪切模量和比黏度，避免为相对论归一化数据虚构绝对密度。
相对论组：c=1 m/s，μ/ρ=0.18 m²/s²，η/ρ=0.10 m²/s，松弛时间0.40 s。
SI 软材料：c=299792458 m/s，ρ=1000 kg/m³，μ=180 Pa，η=100 Pa·s，松弛时间0.40 s。
SI 硬材料：c=299792458 m/s，ρ=1000 kg/m³，μ=4.5 GPa，η=2.5 GPa·s，松弛时间0.40 s。
Lamé 第一参数 λ=0。上述参数取自各数据集原始计算元数据，没有修改光速或重算材料。
六段 WebM 保留为渲染原件；先转为六段 MP4，再裁切、配对、加字、顺序拼接。
对应场景 JSON 和六个视角.scenes.json 可与 examples/elastic-results 中的原始数据一起载入 v3.3。
''',encoding='utf8')
version=re.search(r"const VERSION='disc-portal-proper-time-([^']+)'",(ROOT/'portal_realtime_v3_3.html').read_text(encoding='utf8')).group(1)
notes=OUT/'制作说明.txt';notes.write_text(notes.read_text(encoding='utf8').replace('v3.9.5',f'v{version}'),encoding='utf8')
print('PASS six physical camera tracks, 600 frames each, fixed exit, free entry, radiometry, FOV, Y=0 stress cut, original c, annotation width')
