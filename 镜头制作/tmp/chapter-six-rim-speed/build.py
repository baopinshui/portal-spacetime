from course import *
import re

times,vel,states,Q=course(-1,.0095,40)
assert np.min(np.diff(states[:,3]))>.0075
cfg=payload['cfg'];m=cfg['mouths'][0]
def key(t,w=0.,ay=0.):return dict(tau=float(t),omega=[0,float(w),0],a=[0,float(ay),0])
# Keep the complete previous worldline, including the positive-thickness retarded optical history.
# After uniform flip has begun, all keys before the first new one have the same angular velocity.
m['motion']['keys']=[k for k in m['motion']['keys'] if k['tau']<times[0]-1.1]+[key(t,v) for t,v in zip(times,vel)]+[key(860,1.16),key(865),key(867,0,.012),key(869)]
cfg['params']={'R':2,'a':.3,'h':.6/math.pi}
assert states[343,2]<.5<states[344,2] or 330<np.searchsorted(states[:,2],.5)<360
shot=(w.parent/'chapter-six-compound-motion/shot.js').read_text('utf8')
a=shot.index('  const {cfg,');b=shot.index('  // The original fixed pedestal')
shot=shot[:a]+'''  const {cfg,route,aim}=/* CONFIG */;
  const P=ProperPortal,{add,sub,mul,norm}=P,unit=x=>mul(x,1/norm(x)),cross=P.cross;
  const height=width*9/16,view={rect:[0,0,width,height],size:[width,height],origin:[0,0]};
  cfg.settings={...settings,...cfg.settings};
'''+shot[b:]
a=shot.index('  function pose(k)')
shot=shot[:a]+'''  const tr=geometry.proper.tracks[0];
  function geometryAt(k){
    const {T,q,tau,expect,omega}=route[k+1],s=tr.at(tau);
    camera.reset({chart:0,pair:0,q},unit(sub(aim,q)),[0,1,0]);camera.setMode('static');
    camera.coordinateTime=T;settings.fov=360/Math.PI*Math.atan(960/1164);
    const basis=camera._restDirections(),dot=(a,b)=>a.reduce((v,n,i)=>v+n*b[i],0);
    function project(p){
      const z=sub(p,q),d=dot(z,basis[2]);
      return [960+1164*dot(z,basis[0])/d,540-1164*dot(z,basis[1])/d];
    }
    const cen=s.z.slice(1),up=s.F[2].slice(1),x=mul(s.F[1].slice(1),-1),z=s.F[3].slice(1);
    const w=tr.controls(tau).w[1],r=params.R;
    const sector=.55+.25*w/1.16;
    const points=Array.from({length:33},(_,j)=>{const a=sector*j/32;
      return add(cen,mul(add(mul(x,Math.cos(a)),mul(z,Math.sin(a))),r));});
    const hit=points[0],via=T-s.z[0]-norm(sub(hit,q));
    const tip=add(cen,mul(up,2.82*w/1.16));
    return {k,T,q,tau,actual:w,speed:r*w/cfg.settings.lightSpeed,
      axis:[project(cen),project(tip)],arc:points.map(project),end:project(tip),delayError:via,
      frameError:norm(sub(hit,expect)),omegaError:Math.abs(w-omega)};
  }
  window.compoundFrame=k=>{
    const geom=geometryAt(k);draw(view,true);ctx.drawImage(canvas,0,0);
    return film.toDataURL('image/jpeg',.977).split(',')[1];
  };
  const frames=route.map((_,i)=>geometryAt(i-1));
  return {frames,sizes:geometry.proper.tracks.map(t=>t.samples.length),renderer:getState().render.renderer};
};
'''
route=[dict(tau=float(t),q=q.tolist(),T=float(Tobs),expect=pos.tolist(),omega=float(om)) for (t,angle,om,Tobs,_),q,pos in zip(states,Q,rim(states[:,1]))]
shot=shot.replace('/* CONFIG */',json.dumps(dict(cfg=cfg,route=route,aim=aim.tolist()),ensure_ascii=False))
html=(root/'portal_realtime_v3_3.html').read_text('utf-8-sig')
entry='syncParameters();syncCameraUI();initialize();'
# Offline only: longer exact prehistory needs more rows. Lay four time samples side-by-side
# without changing the data consumed by any ray or altering the production v3.3 file.
html=html.replace("if(n>30000)throw Error('一个周期的运动表超过 30000 个样本", "if(n>65536)throw Error('一个周期的运动表超过 65536 个样本")
assert html.count('texelFetch(uProperTable,ivec2(col,row),0)')>=6
html=html.replace('texelFetch(uProperTable,ivec2(col,row),0)','texelFetch(uProperTable,ivec2(col+20*(row&3),row>>2),0)')
html=html.replace('new Float32Array(Math.max(1,rows)*80)','new Float32Array(Math.ceil(Math.max(1,rows)/4)*320)')
html=html.replace('if(p.rows>gl.getParameter(gl.MAX_TEXTURE_SIZE))','if(Math.ceil(p.rows/4)>gl.getParameter(gl.MAX_TEXTURE_SIZE))')
html=html.replace('gl.RGBA32F,20,p.rows,0,gl.RGBA,gl.FLOAT,p.data','gl.RGBA32F,80,Math.ceil(p.rows/4),0,gl.RGBA,gl.FLOAT,p.data')
html=html.replace('0,0,0,20,src.rows,gl.RGBA,gl.FLOAT,data','0,0,0,80,Math.ceil(src.rows/4),gl.RGBA,gl.FLOAT,data')
(w/'scene.html').write_text(html.replace(entry,'(()=>{'+shot+'})();\n'+entry),'utf8')
(w/'render.cjs').write_text((w.parent/'chapter-six-compound-motion/render.cjs').read_text('utf8').replace('range(0,647)','range(0,550)'),'utf8')
print('light-speed frame',int(np.searchsorted(states[:,2],.5))-1,'plateau frame',np.searchsorted(states[:,2],1.16-1e-10)-1)

