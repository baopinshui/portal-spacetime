from pathlib import Path
import json, numpy as np

w=Path(__file__).resolve().parent
root=w.parents[1]
prev=w.parent/'chapter-seven-dust-speed'
old=json.loads((prev/'states.json').read_text('utf8'))
offset=630
switch=920
cue=1291
count=2034
def smooth(x):
    x=np.clip(x,0,1); return x**3*(10+x*(-15+6*x))
def layouts():
    C=np.array([3.,0,0])
    rows=[]
    # End directly above a dust label near the leading side, inside the swept disc.
    for k in range(offset,count):
        p=old[min(k,cue-1)]
        eye=np.asarray(p['eye'])-C
        theta=np.arctan2(eye[2],eye[0]); r=np.linalg.norm(eye[[0,2]])
        f=smooth((k-offset)/(cue-1-offset))
        r += (.64-r)*f
        theta+=(1.22-theta)*f
        eye=C+[r*np.cos(theta),eye[1]+(1.77-eye[1])*f,r*np.sin(theta)]
        aim=C+[-.032*f,-.008*(1-f),-.09*f]
        fw=(aim-eye)/np.linalg.norm(aim-eye)
        rows.append(dict(eye=eye.tolist(),forward=fw.tolist()))
    return rows

if __name__=='__main__':
    rows=layouts();(w/'poses.json').write_text(json.dumps(rows,separators=(',',':')),'utf8')
    cfg=old[offset];(w/'old.json').write_text(json.dumps(cfg,ensure_ascii=False),'utf8')
    scene=json.loads((root/'examples/material-results/dust_rel_flip.scene.json').read_text('utf8'))
    scene['settings'].update(cfg['settings']);scene['objects']=cfg['objects'][:1];scene['elasticResult']['color']=2
    (w/'scene.json').write_text(json.dumps(scene,ensure_ascii=False),'utf8')
    native=(root/'portal_realtime_v3_3.html').read_text('utf8').replace('style:label?i%2:2','style:label?(1-i)%2:2')
    head=native.index('syncParameters();syncCameraUI();initialize();',native.rindex('/* STUDIO_HOST_END */'))
    fn=(w/'film.js').read_text('utf8')
    (w/'dynamic.html').write_text(native[:head]+fn+native[head:],'utf8')
    frozen=(prev/'shot.html').read_text('utf8')
    lo=frozen.index('window.beginCompound=');hi=frozen.index('syncParameters();syncCameraUI();initialize();',lo)
    fn=frozen[lo:hi].replace("const states=await(await fetch('states.json')).json(),","const p=await(await fetch('old.json')).json(), poses=await(await fetch('poses.json')).json(),").replace("const p=states[k];","Object.assign(p,poses[k-630]);")
    # Ease the *physical portal* into the moving solution. At the handoff this
    # has the solver's radius, velocity, orientation and retarded marker motion.
    fn=fn.replace('if(!window.dustSceneLoaded){', '''
   const u=Math.max(0,Math.min(1,(k-640)/260)),blend=u**3*(10+u*(-15+6*u));
   const R=3,v=.4*blend,g=1/Math.sqrt(1-v*v),om=v/R,a=-.8728715609439696*(1-blend),cs=Math.cos(a),sn=Math.sin(a);
   const gate=p.mouths[1];
   gate.center=[R*cs,0,-R*sn];gate.basis=[[-cs,0,sn],[0,1,0],[-sn,0,-cs]];gate.velocity=[-v*sn,0,-v*cs];
   window.motionLive=v>1e-8;
   if(window.motionLive)gate.motion={mode:'once',reference:0,keys:[-22,-21,-15,0,6,9,10].map((tau,i)=>{const f=i===0||i===6?0:1;return {tau,a:[f*g*g*v*v/R,0,0],omega:[0,f*g*g*om,0]};})};
   else delete gate.motion;
   if(k<901||!window.dustSceneLoaded||window.previousBlend!==blend){window.previousBlend=blend;''')
    fn=fn.replace('camera.coordinateTime=0;camera.properTime=0;', 'camera.coordinateTime=-2.955+.305*Math.pow(Math.max(0,(k-1246)/45),3);camera.properTime=0;')
    frozen=frozen[:lo]+fn+frozen[hi:]
    frozen=frozen.replace('original=window.gelMounted?window.staticVisual[owner]:null','original=window.gelMounted&&!window.motionLive?window.staticVisual[owner]:null')
    frozen=frozen.replace('ProperPortal.checkBody(geometry,o,r);','if(o.id!=="dust"||!studioTransition)ProperPortal.checkBody(geometry,o,r);')
    (w/'frozen.html').write_text(frozen,'utf8')
    script=(prev/'render.cjs').read_text('utf8').replace("18731/shot.html","18732/tmp/chapter-seven-dust-sweep/'+(process.argv.includes('--dynamic')?'dynamic':'frozen')+'.html")
    script=script.replace('range(0,1291)',"range(Number(process.env.FIRST),Number(process.env.LAST))").replace("JSON.stringify(false)","JSON.stringify(process.argv.includes('--hq'))")
    script=script.replace("console.log('frame',i,Date.now());","console.log('frame',i,Date.now());")
    (w/'render.cjs').write_text(script,'utf8')
