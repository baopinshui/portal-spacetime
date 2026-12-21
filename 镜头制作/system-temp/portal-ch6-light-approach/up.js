window.prepareReturn = function(route) {
  const {add,sub,mul,unit,dot} = PortalStudioCore;
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const mix=(a,b,u)=>add(mul(a,1-u),mul(b,u));
  const ease=(k,a,b)=>{const u=Math.max(0,Math.min(1,(k-a)/(b-a)));return u**3*(10+u*(-15+6*u));};
  const params={R:2,a:1,h:.45},opts={params,local:0,shot:{duration:54}};
  const g=PortalPaperFilm.geometry(params), deskScale=Math.max(1,g.X/3.6), deskCy=g.Y+Math.PI*g.h/2, dz=-g.h-.032;
  const theta=Math.atan2(-1.13,.08),cs=Math.cos(theta),sn=Math.sin(theta);
  const desk=([x,y,z])=>[deskScale*(cs*x-sn*y),deskCy+deskScale*(sn*x+cs*y),dz+deskScale*z];
  const paper={fold:1,cut:1,arc:1,sweep:1,lift:1.8,downward:true,softPaper:1,relief:.55,ink:0,guide:0};
  window.showPaper=true;window.paperCopies=[];window.exitCut=null;window.paperState=paper;
  const screen=document.createElement('canvas'),ctx=screen.getContext('2d',{alpha:false});
  const home=desk([.65,1,.5]),flatCenter=desk([.65,1,.056]);
  const sAngle=theta-.026,pixelScale=deskScale*5.76/(2*g.X*1.29);
  const sheetWorld=([x,y,z])=>add(flatCenter,[pixelScale*(Math.cos(sAngle)*x-Math.sin(sAngle)*y),pixelScale*(Math.sin(sAngle)*x+Math.cos(sAngle)*y),.90*(z-(paper.lift+.045-g.h))]);
  const finalAim=sheetWorld([0,0,.045+paper.lift+g.h*.52]);
  // The collar is stretched vertically. Measure the length of its actual meridian
  // in paper-plane units, using the same table on both sides of the material seam.
  const stretch=.90*1.95/pixelScale;
  const arcRate=t=>g.h*Math.hypot(Math.cos(t),stretch*Math.sin(t));
  const arc=new Float32Array(65),step=Math.PI/(arc.length-1);
  for(let i=1;i<arc.length;i++){
    const t=i*step;
    arc[i]=arc[i-1]+step*(arcRate(t-step)+4*arcRate(t-step/2)+arcRate(t))/6;
  }
  function cameraOnSurface(p,angle,opacity){
    const inside=p.state.chart!==0,[x,,z]=p.loc;
    const theta=inside?Math.PI*(z+.3)/.6:0;
    let cx=x,cy,nx=0,ny=-1,radius,t;
    if(inside){
      const index=64*theta/Math.PI,j=Math.floor(index);
      t=-(arc[j]+(arc[Math.min(j+1,64)]-arc[j])*(index-j));
      radius=1-g.h*Math.sin(theta);cy=-radius;
    }else{
      const d=Math.abs(x)-g.R,gap=Math.hypot(Math.max(0,d),z)-.3;
      // Move the stencil continuously across the straight/circular join on the outer flat leaf.
      // The small transition strip closes at the physical lip, preserving the seam exactly.
      const width=gap>0?.45*gap/(.20+gap):0;
      const excess=Math.abs(d)<width?(d+width)**2/(4*width):Math.max(d,0);
      const dx=Math.sign(x)*excess,axis=x-dx,r=Math.hypot(dx,z),scale=(1+(r-.3)*2.15)/r;
      cx=axis+dx*scale;cy=-z*scale;
      const spine=Math.max(-g.R,Math.min(g.R,cx));
      radius=Math.hypot(cx-spine,cy);nx=(cx-spine)/radius;ny=cy/radius;t=radius-1;
    }
    // Place the transported optical axis in the orthonormal material directions.
    // Stretching the illustrative aperture or changing its UV chart must not turn the camera.
    const fx=p.forward[0],fy=inside?p.forward[1]:-p.forward[1],length=Math.hypot(fx,fy);
    const height=.045-g.h+(g.h*(1+Math.cos(theta)))*1.95+paper.lift;
    const pos=sheetWorld([cx*Math.cos(angle)-cy*Math.sin(angle),cx*Math.sin(angle)+cy*Math.cos(angle),height]);
    return {pos,ink:{anchor:[cx,cy,radius,t],basis:[fx/length,fy/length,nx,ny],opacity,arc}};
  }
  return window.returnFrame=k=>{
    const m=1-ease(k,18,103), move=1-ease(k,0,110), p=route[0];
    const angle=window.phi[k]-.83;
    window.wind=[angle,angle,1,.82*m];
    window.opening=m;
    const a=1-ease(k,8,45),{pos,ink}=cameraOnSurface(p,angle,a);
    const el=(90-60*move)*Math.PI/180, az=.08*move;
    const approach=1-ease(k,0,88), escape=1;
    const wideDist=(10.4+(11.4-10.4)*move)*deskScale;
    const dist=wideDist*(1-approach*(.46-.065*escape));
    const wideCenter=mix(home,finalAim,move);
    const follow=mix(finalAim,pos,.46+.16*escape);
    follow[2]=finalAim[2]+.25*(pos[2]-finalAim[2])+.08;
    const center=mix(wideCenter,follow,approach),horizontal=[cs*Math.sin(az)+sn*Math.cos(az),sn*Math.sin(az)-cs*Math.cos(az),0];
    const eye=add(center,mul([horizontal[0]*Math.cos(el),horizontal[1]*Math.cos(el),Math.sin(el)],dist));
    const upHint=[-horizontal[0]*Math.sin(el),-horizontal[1]*Math.sin(el),Math.cos(el)];
    const fw=unit(sub(center,eye)),rt=unit(cross(fw,upHint)),up=cross(rt,fw);
    const W=960,H=1080,fov=40-3*move;
    const focal=540/Math.tan(fov*Math.PI/360);
    const proj=p=>{const v=sub(p,eye),scale=focal/dot(v,fw);return [W/2+dot(v,rt)*scale,540-dot(v,up)*scale];};
    window.filmCamera={eye,target:center,up:upHint,fov};
    window.paperCameraInk=ink;
    if(screen.width!==W||screen.height!==H){screen.width=W;screen.height=H;}
    ctx.drawImage(PortalPaperRender.frame(W,H,opts),0,0);
    const where=a>0?proj(pos):null;
    const tip=1-ease(k,0,40);
    if(tip>0){ctx.save();ctx.globalAlpha=tip;ctx.font='700 37px "Microsoft YaHei"';ctx.strokeStyle='#182029';ctx.lineWidth=5;ctx.lineJoin='round';
      ctx.textAlign='center';ctx.textBaseline='middle';ctx.strokeText('*此处嵌入仅为定性示意',W/2,899);ctx.fillStyle='white';ctx.fillText('*此处嵌入仅为定性示意',W/2,899);ctx.restore();}
    const zPlane=flatCenter[2],oldEye=desk([.65,1,10.9]),scale=(oldEye[2]-zPlane)/(540/Math.tan(20*Math.PI/180));
    const warp=[[0,0],[1920,0],[1920,1080],[0,1080]].map(([x,y])=>proj(add(flatCenter,[(cs*(x-960)+sn*(y-540))*scale,(sn*(x-960)-cs*(y-540))*scale,0])));
    return {jpg:screen.toDataURL('image/jpeg',.977).split(',')[1],warp,where};
  };
};
