function drawEncounter(ctx,project,sheet,k){
  const W=800,H=900,co=Math.cos(sheet.angle),si=Math.sin(sheet.angle);
  function xy(u,v){
    const x=(u/W-.5)*sheet.w,y=(.5-v/H)*sheet.h;
    return project([sheet.x+co*x-si*y,sheet.y+si*x+co*y,.056]);
  }
  const p=xy(0,0),rx=xy(W,0),dy=xy(0,H);
  ctx.save();ctx.setTransform((rx[0]-p[0])/W,(rx[1]-p[1])/W,(dy[0]-p[0])/H,(dy[1]-p[1])/H,p[0],p[1]);
  const unit=a=>[Math.cos(a),Math.sin(a)],at=(p,d,s)=>[p[0]+d[0]*s,p[1]+d[1]*s];
  const fade=(a,b)=>{const u=Math.min(1,Math.max(0,(k-a)/(b-a)));return u*u*(3-2*u);};
  const A=[403,267],B=[468,646],impact=222,omega=.0030,speed=.68,radius=124;
  const alpha=.90,angle=alpha-omega*(k-impact),beta=Math.PI/2-.052;
  const ta=unit(angle),na=unit(angle+Math.PI/2),tb=unit(beta),nb=unit(beta+Math.PI/2);
  const dirA=unit(sheet.angle),dirB=[.725*tb[0]+Math.sqrt(1-.725**2)*nb[0],.725*tb[1]+Math.sqrt(1-.725**2)*nb[1]];
  const eyeA=at(at(A,unit(alpha),-radius),dirA,speed*(k-impact)),eyeB=at(at(B,tb,-radius),dirB,speed*(k-impact));
  const gold='#ae6a0b',blue='#16779d',ink='#202d31';
  function line(a,b,color,width,pen=ctx){
    pen.beginPath();pen.moveTo(...a);pen.lineTo(...b);pen.strokeStyle=color;pen.lineWidth=width;pen.lineCap='round';pen.stroke();
  }
  function head(tip,d,color,len,wide){
    const n=[-d[1],d[0]],base=at(tip,d,-len);
    ctx.beginPath();ctx.moveTo(...tip);ctx.lineTo(...at(base,n,wide));ctx.lineTo(...at(base,n,-wide));ctx.closePath();
    ctx.fillStyle=color;ctx.fill();
  }
  function gate(c,t,color,pen=ctx){
    line(at(c,t,-162),at(c,t,162),color,8.5,pen);
  }
  function axle(c,color,pen=ctx){
    pen.beginPath();pen.arc(...c,6.5,0,2*Math.PI);pen.fillStyle='#faf1d9';pen.fill();
    pen.strokeStyle=color;pen.lineWidth=3.1;pen.stroke();
  }
  function curved(a){
    const from=a+.34,to=a-.27;
    ctx.beginPath();ctx.arc(...A,178,from,to,true);ctx.strokeStyle=gold;ctx.lineWidth=4.6;ctx.stroke();
    head(at(A,unit(to),178),unit(to-Math.PI/2),gold,15,7);
  }
  function connector(c,e,color,opacity){
    if(opacity<=0)return;
    ctx.save();ctx.globalAlpha=opacity;ctx.setLineDash([8,7]);line(c,e,color,3.5);ctx.restore();
  }
  function arrow(base,d,color,opacity,labelSide){
    if(opacity<=0)return;
    ctx.save();ctx.globalAlpha=opacity;
    const n=[-d[1],d[0]],tip=at(base,d,57);
    line(base,at(tip,d,-11),color,5);head(tip,d,color,14,7);
    const label=at(at(base,d,30),n,labelSide*25);
    ctx.font='italic 48px "Cambria Math",Cambria,serif';ctx.textAlign='center';ctx.textBaseline='middle';
    ctx.lineWidth=4;ctx.lineJoin='round';ctx.strokeStyle='#fcf6e6';ctx.strokeText('v',...label);
    ctx.fillStyle=ink;ctx.fillText('v',...label);ctx.restore();
  }
  function half(c,t,n,sgn){
    const lo=at(c,t,-1500),hi=at(c,t,1500);
    ctx.beginPath();ctx.moveTo(...lo);ctx.lineTo(...hi);ctx.lineTo(...at(hi,n,sgn*1800));ctx.lineTo(...at(lo,n,sgn*1800));ctx.closePath();ctx.clip();
  }
  const size=110*W/Math.hypot(rx[0]-p[0],rx[1]-p[1]);
  const outer=[[0,0],[-.21,.18],[.21,.18]],inner=[[0,.04],[-.143,.155],[.143,.155]];
  function camera(e,d){
    const side=[-d[1],d[0]];
    function contour(pts){
      pts.forEach(([x,y],i)=>{const v=at(at(e,d,size*y),side,size*x);if(!i)ctx.moveTo(...v);else ctx.lineTo(...v);});ctx.closePath();
    }
    ctx.beginPath();contour(outer);contour(inner);ctx.fillStyle='rgb(14,18,20)';ctx.fill('evenodd');
    ctx.beginPath();contour(inner);ctx.fillStyle='rgba(250,237,199,.88)';ctx.fill();
  }
  const frame = k - 660;
  const progress = (begin, end) => fade(660 + begin, 660 + end);
  const oldOpacity = 1 - progress(0, 48);
  const newOpacity = progress(43, 88);
  const crossing = 257;
  const contactAngle = alpha - omega * (660 + crossing - impact) + Math.PI;
  const retreat = unit(contactAngle - Math.PI / 2);
  const facing = [-retreat[0], -retreat[1]];
  const strike = at(A, unit(contactAngle), 135);
  const observer = at(strike, retreat, .14 * (frame - crossing));

  function blueGate() {
    // Chapter three's 86-frame ramp, with its midpoint at the sweep.
    const u = Math.max(0, Math.min(1, (frame - crossing + 43) / 86));
    const block = 1 + Math.round(73 * u**3 * (10 + u * (-15 + 6*u)));
    if (block === 1) {
      gate(B, tb, blue);
      axle(B, blue);
      return;
    }
    // Sample only the gate ink, on the same full-frame grid as chapter three.
    const layer = drawEncounter.blueLayer ??= document.createElement('canvas');
    const {width, height} = ctx.canvas;
    if (layer.width !== width) layer.width = width;
    if (layer.height !== height) layer.height = height;
    const ink = layer.getContext('2d');
    ink.resetTransform();
    ink.clearRect(0, 0, width, height);
    ink.setTransform(ctx.getTransform());
    gate(B, tb, blue, ink);
    axle(B, blue, ink);
    const pixels = drawEncounter.mosaicPixels ??= document.createElement('canvas');
    pixels.width = Math.max(1, Math.round(width/block));
    pixels.height = Math.max(1, Math.round(height/block));
    const small = pixels.getContext('2d');
    small.imageSmoothingEnabled = true;
    small.imageSmoothingQuality = 'high';
    small.drawImage(layer, 0, 0, pixels.width, pixels.height);
    ctx.save();
    ctx.resetTransform();
    ctx.imageSmoothingEnabled = false;
    ctx.drawImage(pixels, 0, 0, width, height);
    ctx.restore();
  }

  connector(B, eyeB, '#196383', oldOpacity);
  blueGate();
  gate(A, ta, gold);
  curved(angle);
  curved(angle + Math.PI);
  axle(A, gold);
  if (oldOpacity > 0) {
    ctx.save();
    ctx.globalAlpha = oldOpacity;
    camera(eyeB, dirB);
    ctx.restore();
    const side = [-dirB[1], dirB[0]];
    arrow(at(eyeB, side, 30), dirB, '#125c7a', oldOpacity, 1);
  }
  if (newOpacity > 0 && frame < crossing + 48) {
    ctx.save();
    ctx.globalAlpha = newOpacity;
    half(A, ta, na, 1);
    camera(observer, facing);
    ctx.restore();
    const velocityOpacity = newOpacity * (1 - progress(crossing - 42, crossing));
    arrow(at(observer, retreat, 12), retreat, '#854d06', velocityOpacity, -1);
  }
  const question = progress(265, 316);
  if (question > 0) {
    ctx.save();
    ctx.globalAlpha = question;
    ctx.translate(...B);
    // Keep the mark upright to the viewer while the raster sits on the blue gate.
    ctx.rotate(sheet.angle);
    // The chapter-three mosaic marker uses this 305px glyph and 12px stroke together.
    const scale = 139 / 305 * (.91 + .09 * question);
    ctx.scale(scale, scale);
    ctx.font = 'bold 305px Arial';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    const bounds = ctx.measureText('?');
    const baseline = (bounds.actualBoundingBoxAscent - bounds.actualBoundingBoxDescent) / 2;
    ctx.strokeStyle = '#182029';
    ctx.lineJoin = 'round';
    ctx.lineCap = 'round';
    ctx.lineWidth = 12;
    ctx.strokeText('?', 0, baseline);
    ctx.fillStyle = 'white';
    ctx.fillText('?', 0, baseline);
    ctx.restore();
  }
  ctx.restore();
}

async function setupDesk(assets){
 const {add,sub,mul,dot,unit}=PortalStudioCore;
 const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
 const mix=(a,b,h)=>a.map((v,i)=>v+(b[i]-v)*h);
 const ease=(x,a,b)=>{let u=Math.max(0,Math.min(1,(x-a)/(b-a)));return u*u*u*(10+u*(-15+6*u));};
 const integrated=u=>u**6-3*u**5+2.5*u**4;
 const integral=u=>u**6-3*u**5+2.5*u**4;
 const readImage=async src=>{const im=new Image();im.src=src;await im.decode();return im;};
 const flat=await readImage(assets.flat),acc=await readImage(assets.acc),force=await readImage(assets.force);
 const options={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
 const g=PortalPaperFilm.geometry(options.params),scale=Math.max(1,g.X/3.6),theta=Math.atan2(-1.13,.08);
 const world=([x,y,z])=>[scale*(x*Math.cos(theta)-y*Math.sin(theta)),g.Y+Math.PI*g.h/2+scale*(x*Math.sin(theta)+y*Math.cos(theta)),-g.h-.032+scale*z];
 const W=1920,H=1080,canvas=()=>{const c=document.createElement('canvas');c.width=W;c.height=H;return c};
 const desk=canvas(),film=canvas(),ctx=desk.getContext('2d',{alpha:false}),final=film.getContext('2d',{alpha:false});

 window.showPaper=false;window.blockScale=0;window.blockState=[[0,0,1],[0,0,1]];
 const home=[.65,1,.50],center=home,eye=add(center,[0,0,10.4]);
 const sheet={x:home[0],y:home[1],w:5.76,h:6.48,angle:-.026};window.diagramSheet=sheet;
   const fw=unit(sub(center,eye)),rt=unit(cross(fw,[0,1,0])),up=cross(rt,fw);
   const fov=40,focal=540/Math.tan(fov*Math.PI/360);
   const project=p=>{const d=sub(p,eye),n=focal/dot(d,fw);return [960+n*dot(d,rt),540-n*dot(d,up)];};
   window.filmCamera={eye:world(eye),target:world(center),up:[-Math.sin(theta),Math.cos(theta),0],fov};

 ctx.drawImage(PortalPaperRender.frame(W,H,options),0,0);
 const backdrop=canvas();backdrop.getContext('2d').drawImage(desk,0,0);
 window.splitDesk=async k=>{ctx.drawImage(backdrop,0,0);drawEncounter(ctx,project,sheet,k);return desk.toDataURL('image/jpeg',.978).split(',')[1];};
}
