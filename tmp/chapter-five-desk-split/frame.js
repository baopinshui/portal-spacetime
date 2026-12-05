window.drawDeskDoors=(()=>{
  const pi=Math.PI,rad=pi/180,Z=[0,0,1];
  const {add,sub,mul,dot,unit}=PortalStudioCore;
  /* ORIGINAL_EMBEDDING_GATE */
  const out=document.createElement('canvas');out.width=960;out.height=1080;
  const ctx=out.getContext('2d',{alpha:false}),Wout=960,Hout=1080;
  const params={R:2,a:1,h:.45},geom=PortalPaperFilm.geometry(params);
  const scale=Math.max(1,geom.X/3.6),deskZ=-geom.h-.032;
  const theta=Math.atan2(-1.13,.08);
  function rot(p,a){const co=Math.cos(a),si=Math.sin(a);return [co*p[0]-si*p[1],si*p[0]+co*p[1],p[2]];}
  function world(p){return add([0,geom.Y+pi*geom.h/2,deskZ],mul(rot(p,theta),scale));}
  const height=1.13/scale+.32, eye=[4.94,-8.32,7.40],target=[4.75,.53,.65];
  const radius=1.13,deskTop=deskZ+.026*scale;
  const f=unit(sub(world(target),world(eye))), right=unit([f[1],-f[0],0]);
  const up=[right[1]*f[2],-right[0]*f[2],right[0]*f[1]-right[1]*f[0]],focal=Hout*.5*2.8239129;
  function project(p){const v=sub(p,world(eye)),s=focal/dot(v,f);return [Wout*.5+dot(v,right)*s,Hout*.5-dot(v,up)*s];}
  const staticOpts={params,local:0,shot:{duration:54}};
  function deskAt(e,g,cut){
    window.filmCamera={eye:world(e),target:world(g),fov:39};window.showPaper=false;window.exitCut=cut;
    return PortalPaperRender.frame(Wout,Hout,staticOpts);
  }
  function remote(i,centers,yaw){
    const j=1-i,a=pi+yaw[j]-yaw[i],warp=p=>add(centers[j],rot(sub(p,centers[i]),a));
    const view=warp(eye),look=warp(target),normal=[-Math.sin(yaw[j]),Math.cos(yaw[j]),0];
    const keep=mul(normal,-Math.sign(dot(sub(view,centers[j]),normal)));
    return deskAt(view,look,[...keep,-dot(keep,centers[j])]);
  }
  function rimShadow(c,axis){
    ctx.save();ctx.beginPath();
    for(let j=0;j<=96;j++){
      const a=2*pi*j/96,p=add(c,add(mul(axis,radius*Math.cos(a)),mul(Z,radius*Math.sin(a))));
      const h=p[2]-deskTop;const xy=project(add(p,[.27*h,-.38*h,-h]));
      if(j===0)ctx.moveTo(...xy);else ctx.lineTo(...xy);
    }
    ctx.closePath();ctx.filter='blur(4px)';ctx.lineWidth=6;ctx.strokeStyle='rgba(15,31,31,.32)';ctx.stroke();ctx.restore();
  }
  return k=>{
    const motionTime=.60*(k-140)/60;
    const orbitTurn=2*pi*motionTime/2.22;
    const p=.40+orbitTurn,q=2*pi*motionTime/1.78-.28;
    const yaw=[-.48+orbitTurn,.51];
    const centers=[[4.05+1.22*Math.cos(p),2.85+1.22*Math.sin(p),height],[5.35+1.42*Math.sin(q),-1.55,height]];
    const axes=yaw.map(a=>rot([1,0,0],a+theta));
    ctx.drawImage(deskAt(eye,target,null),0,0);
    for(let i=0;i<2;i++)rimShadow(world(centers[i]),axes[i]);
    gl.viewport(0,0,Wout,Hout);gl.clearColor(0,0,0,0);gl.depthMask(true);gl.enable(gl.DEPTH_TEST);
    gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
    gl.uniform1f(loc.aspect,Wout/Hout);gl.uniform1f(loc.morph,1);gl.uniform1f(loc.open,1);
    gl.uniform1f(loc.spread,0);
    for(const [key,val] of Object.entries({eye:world(eye),camRight:right,camUp:up,camF:f,X:[1,0,0],Y:[0,1,0],axisZ:Z,W:Z}))
      gl.uniform3fv(loc[key],val);
    for(let i=0;i<2;i++){
      gl.bindTexture(gl.TEXTURE_2D,tex);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,remote(i,centers,yaw));
      gl.uniform3fv(loc.center,world(centers[i]));gl.uniform3fv(loc.rimAxis,axes[i]);
      draw(plane,0,0,1);draw(lip,1,0,1);
    }
    window.exitCut=null;ctx.drawImage(surfaceCanvas,0,0);
    return out.toDataURL('image/jpeg',.975).split(',')[1];
  };
})();
