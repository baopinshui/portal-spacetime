from pathlib import Path
import json,sys,math
here=Path(__file__).resolve().parent
prev=here.parent/'chapter-eight-clock-test'
tmp=Path(Path('scratch.txt').read_text())
old=Path((prev/'scratch.txt').read_text())
def layout(x,z,angle,sphere,pillar):
 obj=json.loads((prev/'stock.json').read_text())['stock']
 c,s=math.cos(math.radians(angle)),math.sin(math.radians(angle))
 px,py,pz=next(o['position'] for o in obj if o['id']=='platformB')
 group=[]
 for o in obj:
  key=o['id']
  if key in ('sphere1','sphere3','box2','platformB'):
   xx,yy,zz=o['position']
   o['position']=[x+c*(xx-px)+s*(zz-pz),yy-.21,z-s*(xx-px)+c*(zz-pz)]
   o['angles'][0]+=angle
  elif key=='sphere2':
   o['position']=list(sphere)
  elif key=='box1':
   o['position']=[pillar[0],-1.30,pillar[1]]
   o['angles'][0]+=pillar[2]
  else:continue
  o['id']='backdrop'+key
  group.append(o)
 Path('scenery.json').write_text(json.dumps(group,indent=1,ensure_ascii=False),'utf8')
def job(name,frames,w=864,ss=1,empty=False):
 assert not Path('job.json').exists() and not Path(name+'.job').exists()
 Path('send.tmp').write_text(json.dumps(dict(id=name,frames=list(frames),w=w,ss=ss,empty=empty)),'utf8')
 Path('send.tmp').rename('job.json')
if __name__=='__main__':
 layout(8.2,-19,-11,(-13,2.0,-12.5),(-11,-9.6,20))
 job('layout1',[0,232,470,726,940,1022,1064,1876])
