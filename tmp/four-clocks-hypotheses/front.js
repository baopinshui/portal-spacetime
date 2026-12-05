window.startReturn=async function(source,urls){
  cancelAnimationFrame(raf);paused=true;
  const W=1544,H=736;studioExportSize=[W,H];resize();
  const C=PortalStudioCore, {add,sub,mul,unit,mix}=C;
  const clamp=x=>Math.max(0,Math.min(1,x)),ease=x=>{x=clamp(x);return x*x*x*(10+x*(-15+6*x))};
  const ramp=(n,a,b)=>ease((n-a)/(b-a));
  const integrated=(x,L)=>{let u=clamp(x/L);return L*(u-2.5*u**4+3*u**5-u**6)};
  const artworks=await Promise.all(urls.map(async url=>{const im=new Image();im.src=url;await im.decode();return im}));
  const scene=structuredClone(source);scene.mouths=scene.mouths.slice(0,2);
  scene.objects=scene.objects.filter(o=>o.id==='ground');scene.params={R:2,a:.3,h:.12};
  Object.assign(scene.settings,{colorShift:true,doppler:true,fogDistance:0,transferEnabled:false,budget:512});
  const v=.22,rel=343,metric=556,step=.124,splitTime=rel*step-15;
  scene.mouths.forEach((m,i)=>{
    m.center=[i?-3.4:3.4,0,0];m.basis=[[-1,0,0],[0,1,0],[0,0,-1]];m.clock=0;m.velocity=[0,0,v];
  });
  const film=document.createElement('canvas');film.width=W;film.height=H;const ctx=film.getContext('2d');
  let previousSpeed=null;
  function caption(n,index,title,pixel,targetY,show,doubt){
    if(show<=0)return;
    const x=850,y=targetY,graphic=artworks[index],question=artworks[3];
    const fold=ramp(n,metric+275,metric+302);const boxW=mix(graphic.width+42,149,fold),boxH=index===2?mix(106,83,fold):83;
    ctx.save();ctx.globalAlpha=show;ctx.lineCap='round';ctx.lineJoin='round';
    const [px,py]=pixel,elbow=Math.min(x-60,Math.max(px+28,x-115-index*17));
    ctx.beginPath();ctx.moveTo(px,py);ctx.lineTo(elbow,py);ctx.lineTo(x-24,y+boxH/2);ctx.lineTo(x,y+boxH/2);
    ctx.strokeStyle='#17212a';ctx.lineWidth=5.4;ctx.stroke();ctx.strokeStyle='#ffe0a4';ctx.lineWidth=2.4;ctx.stroke();
    ctx.beginPath();ctx.arc(px,py,5.5,0,2*Math.PI);ctx.fillStyle='#ffe0a4';ctx.fill();ctx.lineWidth=2;ctx.strokeStyle='#2c2923';ctx.stroke();
    ctx.fillStyle='rgba(18,25,34,.88)';ctx.beginPath();ctx.roundRect(x,y,boxW,boxH,9);ctx.fill();
    ctx.font='600 23px "Microsoft YaHei"';ctx.fillStyle='#ffdda2';ctx.fillText(title,x+16,y+29);
    ctx.globalAlpha=show*(1-doubt);ctx.drawImage(graphic,x+16,y+40);
    if(index===2){ctx.font='italic 21px Cambria, Georgia';ctx.fillStyle='#edeae3';ctx.fillText('b = a − h cos θ',x+17,y+93);}
    ctx.globalAlpha=show*doubt;ctx.drawImage(question,x+16,y+40);ctx.restore();
  }
  function cross(amount){
    if(amount<=0)return;ctx.save();ctx.globalAlpha=amount;ctx.translate(W*.5,H*.48);ctx.scale(.89+.11*amount,.89+.11*amount);
    ctx.lineJoin='round';ctx.lineCap='round';ctx.beginPath();ctx.moveTo(-65,-65);ctx.lineTo(65,65);ctx.moveTo(65,-65);ctx.lineTo(-65,65);
    for(const [color,width] of [['#341f22',34],['#fffaf1',27],['#e54148',17]]){ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke()}ctx.restore();
  }
  window.returnFrame=n=>{
    const t=step*(Math.min(n,metric)+.10*Math.max(n-metric,0)+.90*integrated(n-metric,100));
    const vb=mix(v,-.15,ramp(n,rel,rel+31)),offset=(v-vb)*splitTime;
    if(vb!==previousSpeed){
      scene.mouths[1].velocity=[0,0,vb];scene.mouths[1].center[2]=offset;
      setScene(scene);previousSpeed=vb;
    }
    const push=ramp(n,metric,metric+110),az=-.46+.00142*(Math.min(n,metric)+integrated(n-metric,110));
    const ret=t-mix(14.2,8.2,push),a=[3.4,0,v*ret],b=[-3.4,0,offset+vb*ret];
    const mid=mix(a,b,.5);
    const eye=mix(add(mid,[Math.sin(az)*12,8.5,-Math.cos(az)*12]),add(a,[1.85,2.50,-8.25]),push);
    const focus=mix(add(mid,[0,.04,0]),add(a,[-2.05,.04,.45]),push);
    const fov=mix(65,57,push);
    camera.reset({chart:0,pair:0,q:eye},unit(sub(focus,eye)),[0,1,0]);camera.coordinateTime=t;camera.properTime=t;
    settings.fov=fov;draw({rect:[0,0,W,H],origin:[0,0],size:[W,H]},true);
    ctx.drawImage(canvas,0,0,W,H);
    cross(ramp(n,rel+75,rel+89)*(1-ramp(n,metric-8,metric+18)));
    if(n>metric+65){
      const axes=camera._restDirections(),zoom=W/2/Math.tan(fov*Math.PI/360),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
      function project(p){const q=sub(p,eye),f=zoom/dot(q,axes[2]);return [W/2+f*dot(q,axes[0]),H/2-f*dot(q,axes[1])];}
      function onA(x,y){
        const delta=sub([3.4+x,y,v*t],eye),dv=v*delta[2],iv=1-v*v;
        const delay=dot(delta,delta)/(Math.sqrt(dv*dv+iv*dot(delta,delta))+dv);
        return project([3.4+x,y,v*(t-delay)]);
      }
      const amounts=[0,1,2].map(i=>ramp(n,metric+66+i*26,metric+87+i*26));
      const doubt=ramp(n,metric+254,metric+277);
      caption(n,0,'外部空间',onA(-1.72,1.78),58,amounts[0],doubt);
      caption(n,1,'门面',onA(-.1,.12),285,amounts[1],doubt);
      caption(n,2,'门框',onA(-1.46,-1.46),519,amounts[2],doubt);
    }
    return film.toDataURL('image/jpeg',.965).split(',')[1];
  };
  return {frames:971,firstFrame:41537};
};
