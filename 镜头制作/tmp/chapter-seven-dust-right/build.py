from pathlib import Path
import json, shutil
import numpy as np

w=Path(__file__).resolve().parent
src=w.parent
cube=np.array([3.,0.,0.])
def load(folder,name):
    return json.loads((folder/name).read_text('utf8'))
def save(name,rows):
    (w/name).write_text(json.dumps(rows,ensure_ascii=False,separators=(',',':')),'utf8')
def smooth(x):
    x=np.clip(x,0,1)
    return x**3*(10+x*(-15+6*x))
def opposite(state):
    eye=np.array(state['eye']);eye[[0,2]]=2*cube[[0,2]]-eye[[0,2]]
    f=np.array(state['forward']);f[[0,2]]*=-1
    state.update(eye=eye.tolist(),forward=f.tolist())

a=src/'chapter-seven-dust-lattice';b=src/'chapter-seven-dust-speed';c=src/'chapter-seven-dust-sweep'
states=load(a,'states.json');base=states[0]
eye0=np.asarray(base['eye']);off=eye0-cube
az0=np.arctan2(off[2],off[0]);r0=np.hypot(off[0],off[2])
aim0=eye0+np.asarray(base['forward'])*np.linalg.norm(off)
az1=.67-np.pi
for k,state in enumerate(states):
    pan=smooth(k/110);push=smooth(k/249);yaw=smooth((k-15)/292)
    az=az0+(az1-az0)*yaw;r=r0+(1.83-r0)*push
    eye=cube+[r*np.cos(az),off[1]+(.85-off[1])*push,r*np.sin(az)]
    aim=aim0+pan*(cube+[0.,-.008,0.]-aim0)
    f=aim-eye
    state.update(eye=eye.tolist(),forward=(f/np.linalg.norm(f)).tolist())
save('lattice.json',states)
speed=load(b,'states.json')[:630]
for p in speed:opposite(p)
save('speed.json',speed)
poses=load(c,'poses.json')
for j,p in enumerate(poses):
    opposite(p)
    blend=smooth(j/660.)
    eye=np.array(p['eye']);forward=np.array(p['forward'])
    target_y=-.008*(1-blend)
    aim=eye+(target_y-eye[1])/forward[1]*forward
    eye[[0,2]]=cube[[0,2]]+(eye[[0,2]]-cube[[0,2]])*(1+(.24/.64-1)*blend)
    direction=aim-eye
    angle=np.deg2rad(-10.)*blend
    x,z=direction[[0,2]]
    direction[[0,2]]=[x*np.cos(angle)-z*np.sin(angle),x*np.sin(angle)+z*np.cos(angle)]
    p.update(eye=eye.tolist(),forward=(direction/np.linalg.norm(direction)).tolist())
save('poses.json',poses)
for n in ['old.json','scene.json','strain-legend.png']:
    shutil.copyfile(c/n,w/n)
for shot,folder,filename in [('lattice',a,'shot.html'),('speed',b,'shot.html'),('rise',c,'frozen.html'),('flight',c,'dynamic.html')]:
    s=(folder/filename).read_text('utf8').replace("fetch('states.json')","fetch('"+shot+".json')")
    (w/(shot+'.html')).write_text(s,'utf8')
s=(c/'render.cjs').read_text('utf8')
lo=s.index("await send('Page.navigate'");hi=s.index('let state;',lo)
s=s[:lo]+"""const shot=process.argv[3];
await send('Page.navigate',{url:'http://127.0.0.1:18734/tmp/chapter-seven-dust-right/'+shot+'.html'});
"""+s[hi:]
(w/'render.cjs').write_text(s,'utf8')
edits=[[108927,109404,'第七节_蓝色质点阵逐级加密为尘埃方块.mp4','第七节_向右环绕至尘埃点阵.mp4'],
       [109404,110695,'第七节_尘埃推导环绕至翻转预位.mp4','第七节_对侧环绕尘埃至翻转预位.mp4'],
       [110695,111438,'第七节_A门扫过尘埃共速出射_局部应变.mp4','第七节_A门从右上扫过尘埃共速出射.mp4']]
save('edits.json',edits)
(w/'relink.jsx').write_text((src/'chapter-seven-dust-arrival/relink.jsx').read_text('utf8').replace('chapter-seven-dust-arrival','chapter-seven-dust-right'),'utf8')
print('lattice rightward azimuth', np.rad2deg(az1-az0),'seam',np.linalg.norm(np.array(states[-1]['eye'])-speed[0]['eye']),'free camera',poses[661]['eye'])
