{ const layer=()=>{const c=document.createElement('canvas');c.width=1920;c.height=1080;return c};
 const paperLayer=layer(),doorLayer=layer(),tear=layer(),islands=layer();
 const Z=[0,0,1], deskRight=unit([.08,-1.13,0]),deskAway=[-deskRight[1],deskRight[0],0];
 const deskZ=-h-.032;
 const onDesk=(x,y,z)=>add([0,Y+bend/2,deskZ],add(mul(deskRight,x),add(mul(deskAway,y),[0,0,z])));
 const source=add(wideAim,[0,0,deskZ+.026+1.20-wideAim[2]]);
 const gateYaw=243*rad, normal=[Math.sin(gateYaw),-Math.cos(gateYaw),0],axis=[-normal[1],normal[0],0];
 const exit=onDesk(7.9,3.9,1.65), direction=unit(add(mul(deskRight,.49),mul(deskAway,.87)));
 const twist=Math.atan2(-direction[1],-direction[0])-Math.atan2(normal[1],normal[0]);
 const rotate=v=>[Math.cos(twist)*v[0]-Math.sin(twist)*v[1],Math.sin(twist)*v[0]+Math.cos(twist)*v[1],v[2]];
 const warp=p=>add(exit,rotate(sub(p,source)));
 const radius=1.13, tube=.032;
 const circle=Array.from({length:153},(_,i)=>{const a=2*pi*i/152;return add(source,add(mul(axis,radius*Math.cos(a)),[0,0,radius*Math.sin(a)]))});
 function projector(cam){
   const f=unit(sub(cam.target,cam.eye)),r=unit([f[1],-f[0],0]),u=[r[1]*f[2],-r[0]*f[2],r[0]*f[1]-r[1]*f[0]],fl=540/Math.tan(cam.fov*rad/2);
   return p=>{const d=sub(p,cam.eye),z=dot(d,f);return [960+fl*dot(d,r)/z,540-fl*dot(d,u)/z,z]};
 }
 function path(g,ps){g.beginPath();ps.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath()}
 function render(cam,pass,w=1920,hh=1080){
    window.filmCamera=cam;window.chPass=pass;
    return PortalPaperRender.frame(w,hh,window.chapterFrame);
 }
 function door(cam){
    const g=doorLayer.getContext('2d'),P=projector(cam),outline=circle.map(P);
    g.clearRect(0,0,1920,1080);
    const shadow=circle.map(p=>{const dz=p[2]-deskZ-.026;return P(add(p,[.27*dz,-.38*dz,-dz]))});
    g.save();g.filter='blur(6px)';path(g,shadow);g.strokeStyle='rgba(16,25,28,.42)';g.lineWidth=9;g.stroke();g.restore();
    const remote=shot(warp(cam.eye),warp(cam.target),cam.fov);
    const dx=dot(direction,deskRight),dy=dot(direction,deskAway);
    window.exitCut=[dx,dy,0,-dx*7.9-dy*3.9];
    g.save();path(g,outline);g.clip();g.drawImage(render(remote,'bare'),0,0);g.restore();window.exitCut=null;
    const Pn=window._rim||(window._rim=(()=>{
      const tris=[];
      const point=(a,b)=>{const v=add(mul(axis,Math.cos(a)),mul(Z,Math.sin(a)));
        const n=add(mul(v,Math.cos(b)),mul(normal,Math.sin(b)));
        return [add(source,add(mul(v,radius),mul(n,tube))),n];};
      for(let i=0;i<136;i++)for(let j=0;j<10;j++){
        const a=i*2*pi/136,b=j*2*pi/10,A=(i+1)*2*pi/136,B=(j+1)*2*pi/10;
        tris.push([point(a,b),point(A,b),point(A,B),point(a,B)]);
      }return tris;
    })());
    const patches=Pn.map(quad=>{const ps=quad.map(q=>P(q[0]));return [ps.reduce((v,q)=>v+q[2],0),ps,unit(add(quad[0][1],quad[2][1]))]}).sort((a,b)=>b[0]-a[0]);
    for(const [,ps,n] of patches){
      const key=.5+.5*dot(n,[-.45,-.28,.85]), shine=Math.pow(Math.max(key,0),5);
      const dye=[166+88*key,90+105*key+45*shine,26+50*key+110*shine].map(Math.round);
      path(g,ps);g.strokeStyle=g.fillStyle='rgb('+dye.join(',')+')';g.lineWidth=.7;g.fill();g.stroke();
    }
    return doorLayer;
 }
 const seed=(a,b)=>{const q=Math.sin(a*38.273+b*71.716)*43758.5453;return q-Math.floor(q)};
 function glitches(obj,f,level){
    const g=tear.getContext('2d'),tint=islands.getContext('2d');g.clearRect(0,0,1920,1080);
    g.drawImage(obj,0,0);
    tint.clearRect(0,0,1920,1080);tint.drawImage(obj,0,0);tint.globalCompositeOperation='source-atop';
    const tones=['#ec268c','#42dacd','#6365f4','#efb640'];
    const phase=Math.floor(f/2);
    for(let j=0;j<14;j++){
      const y=250+Math.floor(seed(phase,j)*570),bh=8+Math.floor(seed(phase+1,j)*68);
      const dx=Math.round((seed(phase+4,j)-.5)*155*level);
      g.clearRect(0,y,1920,bh);g.drawImage(obj,0,y,1920,bh,dx,y,1920,bh);
      const x=120+Math.floor(seed(phase+12,j)*850),width=90+Math.floor(seed(phase+8,j)*370);
      tint.globalAlpha=.40+.40*level;tint.fillStyle=tones[j%4];tint.fillRect(x,y,width,bh);
    }
    tint.globalAlpha=1;tint.globalCompositeOperation='source-over';g.globalAlpha=Math.min(.82,level);g.drawImage(islands,Math.round(15*level),0);g.globalAlpha=1;
    return tear;
 }
 function heading(amount){
    if(amount<=0)return;ctx.save();
    const wash=ctx.createLinearGradient(850,0,1850,0);
    wash.addColorStop(0,'rgba(8,13,15,0)');wash.addColorStop(.65,'rgba(8,13,15,.72)');wash.addColorStop(1,'rgba(8,13,15,.81)');
    ctx.globalAlpha=amount;ctx.fillStyle=wash;ctx.fillRect(0,0,1920,1080);
    ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.fillStyle='#e2e1d9';ctx.font='43px Microsoft YaHei';ctx.fillText('第二节',1450,430);
    ctx.fillStyle='#faf8f1';ctx.font='bold 91px Microsoft YaHei';ctx.fillText('从二维到三维',1450,553+7*(1-amount));ctx.restore();
 }
 window.drawNext=f=>{
    const k=f-14923,drift=ease(0,1066,k),orb=ease(737,1291,k),elapsed=Math.max(0,k-737);
    const flow=(elapsed-16*(1-Math.exp(-elapsed/16)))/112;
    const turn=ease(15872,16585,f);
    const az=(166+7*drift+4.5*orb+94.2*turn+1.65*ease(16585,16900,f))*rad;
    const elev=(38+3.5*orb-12.5*turn+2*ease(16532,16900,f))*rad;
    const approach=ease(16080,16300,f);
    const d=12.15-5.70*approach+.25*ease(16473,16609,f);
    const framing=ease(16130,16288,f)*(1-ease(16437,16534,f));
    const target=add(add(wideAim,[0,0,.62-.26*orb+.10*framing]),mul([Math.cos(az),Math.sin(az),0],1.40*framing));
    const cam=shot(polar(target,az,elev,d),target,39);
    const grid=1-ease(16183,16230,f);
    window.showPaper=true;window.filmCamera=cam;window.paperState={fold:1,lift,downward:true,cut:1,arc:1,sweep:1,guide:0,ink:0,softPaper:1,diagram:[1,0,1,0],relief:1,strokeFade:0,trails:[-1,-1,-1,0],cage:[flow,grid]};
    if(!window.chapterFrame)portalEmbedding.renderFrame(0,1920,1080);
    const start=16277,back=16418,len=29;
    const part=f>=back?f-back:f-start,inBurst=part>=0&&part<len;
    const atDoor=f>=start+len&&f<back;
    if(!inBurst&&!atDoor){
      ctx.drawImage(render(cam,'normal'),0,0);
    }else{
      const changingToDoor=f<back;
      const isNew=(part>=13 && part!==16 && part!==17) || part===8 || part===9;
      const useDoor=atDoor || (changingToDoor?isNew:!isNew);
      window.showPaper=!useDoor;
      ctx.drawImage(render(cam,'bare'),0,0);
      let obj;
      if(useDoor)obj=door(cam);
      else{const pg=paperLayer.getContext('2d');pg.clearRect(0,0,1920,1080);pg.drawImage(render(cam,'subject'),0,0);obj=paperLayer;}
      const pulse=inBurst?Math.sin(pi*(part+.5)/len)*(.56+.44*seed(Math.floor(part/2),2)):0;
      ctx.drawImage(pulse>.08?glitches(obj,f,pulse):obj,0,0);
    }
    const red=1-ease(16179,16216,f);
    if(red>0){ctx.globalAlpha=red;ctx.drawImage(mark,1030,360);ctx.globalAlpha=1;}
    heading(ease(16216,16251,f)*(1-ease(16475,16510,f)));
    return composite;
 };
}})();


