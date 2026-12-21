function setupDeskWave({gl,loc,u1,u3,target,finish,ctx,baseTexture,camera,add,sub,dot,unit,cross}){
  const cfg=window.waveConfig, pair=pairFrame(476),home=[.25,.05,.027], side=pair.side;
  const centers=[add(home,pair.left),add(home,pair.right)];
  const mix=(a,b,t)=>a+(b-a)*t;
  const ease=(k,a,b)=>{const t=Math.max(0,Math.min(1,(k-a)/(b-a)));return t*t*t*(10+t*(-15+6*t));};
  const fieldTexture=gl.createTexture();
  gl.activeTexture(gl.TEXTURE7);gl.bindTexture(gl.TEXTURE_2D,fieldTexture);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
  gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
  for(const p of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,p,gl.CLAMP_TO_EDGE);
  gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,cfg.ncell,2,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
  gl.uniform1i(loc('fields'),7);
  const materialMesh=makeMaterialMesh(gl,cfg);
  const topTime=cfg.release,splitEnd=400,breakAt=cfg.breakFrame;
  const nfmt=(x,n=2)=>Number(x.toFixed(n)).toString();
  const fieldLabels=['应力幅值','竖直速度','竖直速度','应力幅值'];
  const spectral=['#091375','#09b3de','#ffda2e','#e81f0e'];
  function ink(txt,x,y,size,align='center',font='Microsoft YaHei',color='#fff'){
    ctx.save();ctx.textAlign=align;ctx.textBaseline='middle';ctx.lineJoin='round';
    ctx.font='bold '+size+'px "'+font+'",sans-serif';ctx.lineWidth=Math.max(2.5,size*.10);
    ctx.strokeStyle='rgba(10,18,22,.95)';ctx.fillStyle=color;ctx.strokeText(txt,x,y);ctx.fillText(txt,x,y);ctx.restore();
  }
  function closeCamera(common,which,g){
    const center=centers[which],focus=common.focus.map((x,i)=>mix(x,center[i]+(i===2?side*.50:0),g));
    const delta=sub(common.eye,common.focus),r=mix(Math.hypot(...delta),6.65,g);
    const theta=mix(Math.atan2(delta[0],-delta[1]),which===0?1:.48,g);
    const h=mix(Math.atan2(delta[2],Math.hypot(delta[0],delta[1])),0,g);
    const right=[Math.cos(theta),Math.sin(theta),0];
    const eye=add(focus,[r*Math.cos(h)*Math.sin(theta),-r*Math.cos(h)*Math.cos(theta),r*Math.sin(h)]);
    const front=unit(sub(focus,eye)),up=unit(cross(right,front));
    return {eye,focus,right,front,up,fov:common.fov};
  }
  function legends(i,k,alpha){
    if(alpha<=0)return;
    ctx.save();ctx.globalAlpha=alpha;
    const origin=960*i,mid=origin+480;
    ink(i===0?'凝胶':'砂岩',mid,45,39);
    const stressMax=i===0?nfmt(cfg.gelScale,0)+' Pa':nfmt(cfg.rockScale/1e6,3)+' MPa';
    for(let j=0;j<2;j++){
      const x=mid+(j-.5)*355;
      ink(fieldLabels[2*i+j],x,105,31);
      const left=x-113,right=x+113;
      const grad=ctx.createLinearGradient(left,0,right,0);
      [0,.36,.72,1].forEach((p,a)=>grad.addColorStop(p,spectral[a]));
      ctx.fillStyle=grad;ctx.fillRect(left,130,226,13);ctx.strokeStyle='#b7bbb9';ctx.lineWidth=1.4;ctx.strokeRect(left,130,226,13);
      ink('0',left,162,23);
      ink((i===j)?stressMax:nfmt(cfg.speed*100,0)+' cm/s',right,162,23);
    }
    const t=i?cfg.rockTime[k]:cfg.gelTime[k];
    const clock=i?nfmt(t*1e6,0)+' μs':nfmt(t*1000,1)+' ms';
    const subline=i?'拉裂阈值 '+nfmt(cfg.rockLimit/1e6,2)+' MPa　　 ':'';
    ink(subline+'t = '+clock,mid,936,28);
    if(k>=143&&k<topTime+9){
      ctx.globalAlpha=alpha*ease(k,143,151)*(1-ease(k,topTime-5,topTime+9));
      const vx=mid+(i===0?177:-177);
      ink('↑ '+nfmt(cfg.speed,2)+' m/s',vx,371,36);
      ink('0 m/s',vx,707,31);
    }
    ctx.restore();
  }
  window.deskWaveFrame=(k,cameraFrame=k)=>{
    const g=ease(k,3,94)*(1-ease(k,330,splitEnd)),cut=ease(k,9,78)*(1-ease(k,338,397));
    const orbitIndex=477+105*(1-Math.exp(-cameraFrame/105))+.35*Math.max(0,cameraFrame-335);
    const common=camera(orbitIndex,pair);

    gl.activeTexture(gl.TEXTURE7);gl.bindTexture(gl.TEXTURE_2D,fieldTexture);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,false);
    const stride=cfg.ncell*8;
    gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,cfg.ncell,2,gl.RGBA,gl.UNSIGNED_BYTE,window.waveData.subarray(k*stride,(k+1)*stride));
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
    u1('waveShot',1);u3('extent',[side,side,side]);u3('base',home);
    u3('leftBase',centers[0]);u3('rightBase',centers[1]);u1('azimuth',.48);u1('leftTurn',.52);
    u1('sway',0);u1('modelScale',3.16/1.57);u1('showBody',1);u1('gel',1);u1('materialMix',1);
    u1('section',cut);u1('backgroundDim',.72*g);u1('initialized',k>=149?1:0);u1('warning',.94);
    u1('drawGelMesh',k>=cfg.replay?1:0);u1('drawRockMesh',k>=breakAt-13?1:0);
    const views=g>0?2:1;
    for(let i=0;i<views;i++){
      const c=views===1?common:closeCamera(common,i,g);
      baseTexture(c,false);u3('eye',c.eye);u3('forward',c.front);u3('up',c.up);u3('rightDir',c.right);u1('lens',Math.tan(c.fov*Math.PI/360));
      gl.drawArrays(gl.TRIANGLES,0,3);
      materialMesh(k,c,centers,side);
      if(views===1)ctx.drawImage(target,0,0);
      else ctx.drawImage(target,mix(i*960,480,g),0,960,1080,i*960,0,960,1080);
    }
    if(g>0){ctx.fillStyle='rgba(235,239,237,'+g*.95+')';ctx.fillRect(960-2*g,0,4*g,1080);}
    const hud=ease(k,69,93)*(1-ease(k,329,352));legends(0,k,hud);legends(1,k,hud);
    if(gl.getError()!==gl.NO_ERROR)throw Error('WebGL section frame '+k);
    return finish.toDataURL('image/jpeg',.981).split(',')[1];
  };
}
