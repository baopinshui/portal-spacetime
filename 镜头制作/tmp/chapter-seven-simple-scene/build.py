from pathlib import Path
import json,re,math
import numpy as np
from scipy.spatial.transform import Rotation,Slerp
w=Path(__file__).resolve().parent
old=w.parent/'chapter-seven-manual-cue'
scene=Path('视频输出/新度规高精度/09_dust_rel_flip_overview.scene.json')
dst=json.loads(scene.read_text('utf8'))
base=(old/'shot.html').read_text('utf8')
cfg=json.loads(re.search(r'const shotCfg=(.*?);\s*window.beginCompound',base,re.S)[1])
physics=json.loads((old/'first.json').read_text('utf8'))['physics']
start=108571; end=108927
# The source shot used chart 1 for the visible A entrance, just like the dust simulation.
pose=json.loads((old/'poses.json').read_text('utf8'))[start-107400-20]
source=physics['mouths']; target=dst['mouths']
def smooth(x):
    x=np.clip(x,0,1);return x**3*(10+x*(-15+6*x))
def blend(a,b,t):return (1-t)*np.asarray(a)+t*np.asarray(b)
def rot(a,b,u):return Slerp([0,1],Rotation.from_matrix([a,b]))([u]).as_matrix()[0]
def xyz(x):return np.array(x)
ac0,ac1=(xyz(pair[1]['center']) for pair in [source,target])
ab0,ab1=(xyz(pair[1]['basis']) for pair in [source,target])
bc0,bc1=(xyz(pair[0]['center']) for pair in [source,target]);rel0=(bc0-ac0)@ab0.T;rel1=(bc1-ac1)@ab1.T
eq=(xyz(pose['q'])-ac0)@ab0.T;fw=(xyz(pose['aim'])-pose['q'])@ab0.T
bb0=xyz(source[0]['basis'])@ab0.T;bb1=xyz(target[0]['basis'])@ab1.T
frames=[]
for k in range(end-start):
 u=smooth((k-13)/302);settle=smooth((k-3)/146);morph=smooth((k-27)/266)
 a=blend(ac0,ac1,u);basis=rot(ab0,ab1,u)
 r=blend(np.hypot(rel0[0],rel0[2]),np.hypot(rel1[0],rel1[2]),u)
 th=blend(np.arctan2(rel0[2],rel0[0]),-2*np.pi,u)
 rel=np.array([r*np.cos(th),blend(rel0[1],0,u),r*np.sin(th)])
 b=a+rel@basis;bbase=rot(bb0,bb1,u)@basis
 if u>=1:b=bc1;bbase=xyz(target[0]['basis'])
 mouths=[dict(center=b.tolist(),basis=bbase.tolist(),velocity=[0,0,0],clock=0,gluing=target[0]['gluing']),dict(center=a.tolist(),basis=basis.tolist(),velocity=[0,0,0],clock=0)]
 ap=float(blend(.09,.3,morph));settings={**cfg['settings'],'timeScale':0,'fov':pose['fov'],'lightSpeed':float(np.exp((1-morph)*np.log(299792458))),'exposure':float(blend(cfg['settings']['exposure'],dst['settings']['exposure'],morph)),'fogDistance':0}
 objects=[]
 for o in cfg['objects']:
    if o['id']=='ground':objects.append(dst['objects'][0]);continue
    if settle>=1:continue
    cp=dict(o);cp['velocity']=[0,0,0];pos=xyz(o['position']);extent=2*max(o['size']);pos[1]-=settle*(pos[1]+3.7+extent);cp['position']=pos.tolist();objects.append(cp)
 # Full resolved camera state at every subshot, looking through the same point of A's face.
 frames.append(dict(params=dict(R=2,a=ap,h=2*ap/np.pi),mouths=mouths,settings=settings,objects=objects,eye=(a+eq@basis).tolist(),forward=(fw@basis).tolist()))
(w/'states.json').write_text(json.dumps(frames,separators=(',',':'),ensure_ascii=False),'utf8')
s=base[:base.index('const shotCfg=')]+"""window.beginCompound=async function(width){
 const states=await(await fetch('states.json')).json(),height=width*9/16,view={rect:[0,0,width,height],size:[width,height],origin:[0,0]};
 cancelAnimationFrame(raf);paused=true;studioExportSize=[width,height];resize();
 const film=document.createElement('canvas');film.width=width;film.height=height;const ctx=film.getContext('2d',{alpha:false});
 window.gelMounted=true;
 window.compoundFrame=async k=>{
   const p=states[k];window.staticVisual=p.mouths.slice().reverse();
   studioTransition=true;try{setScene(p);}finally{studioTransition=false;}
   camera.reset({chart:0,pair:0,q:p.eye},p.forward,[0,1,0]);camera.setMode('static');camera.coordinateTime=0;camera.properTime=0;
   await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();draw(view,true);ctx.drawImage(canvas,0,0);return film.toDataURL('image/png').split(',')[1];
 };
 return {renderer:getState().render.renderer,width};
};
syncParameters();syncCameraUI();initialize();
})();
</script></body></html>"""
(w/'shot.html').write_text(s,'utf8')
(w/'render.cjs').write_text((old/'render.cjs').read_text('utf8').replace('18720','18725').replace('range(0,541)','range(0,356)'),'utf8')
