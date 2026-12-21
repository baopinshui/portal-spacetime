const output=document.createElement('canvas');
output.width=1920;output.height=1080;
const ctx=output.getContext('2d',{alpha:false});
const divider=document.createElement('canvas');
divider.width=4;divider.height=1080;
const dividerInk=divider.getContext('2d');
const images={};
window.wind=[0,0,0,0];
window.paperState=sheet;
Promise.all(['lapse','spatial','mixed','time','zero','metric'].map(async name=>{
  const im=new Image();im.src=name+'.png';await im.decode();images[name]=im;
})).then(()=>window.readyToRender=true).catch(e=>window.failReason=String(e));

const lockStart=265,lockLength=56,baseFrame=1333;
const rate=2*Math.PI*.60/(60*2.22);
const first=frameGeometry(baseFrame);
const baseAz=Math.atan2(first.eye[0]-first.target[0],first.target[1]-first.eye[1]);
const orbitalYaw=first.yaw[0]+rate*(lockStart+lockLength/2);
const gridStart=[orbitalYaw,.48];
function blend(a,b,t){return a+(b-a)*t;}
function rampAngle(k){
  const u=(k-lockStart)/lockLength;
  if(u<=0)return 0;
  if(u>=1)return rate*(k-lockStart-lockLength/2);
  return rate*lockLength*(u**6-3*u**5+2.5*u**4);
}
function shortestLine(a){return a-Math.PI*Math.round(a/Math.PI);}

// This lattice lives on the mat, at a fixed offset below its gate centre.
function gridPlane(ink,project,p,angle,alpha){
  if(alpha<=0)return;
  const c=Math.cos(angle),s=Math.sin(angle);
  const at=(x,y)=>project([p[0]+c*x-s*y,p[1]+s*x+c*y,.028]);
  const step=.65,N=6,half=step*N;
  ink.save();ink.lineWidth=2;ink.lineCap='round';
  for(let i=-N+1;i<N;i++){
    const strength=(1-ease(Math.abs(i),3,6))*.76*alpha;
    for(let axis=0;axis<2;axis++){
      const a=i*step,p0=axis?at(-half,a):at(a,-half),p1=axis?at(half,a):at(a,half);
      const line=ink.createLinearGradient(...p0,...p1);
      line.addColorStop(0,'rgba(242,254,250,0)');line.addColorStop(.17,'rgba(242,254,250,'+strength+')');
      line.addColorStop(.83,'rgba(242,254,250,'+strength+')');line.addColorStop(1,'rgba(242,254,250,0)');
      ink.strokeStyle=line;ink.beginPath();ink.moveTo(...p0);ink.lineTo(...p1);ink.stroke();
    }
  }
  ink.restore();
}
function glyph(name,x,y,opacity,scale){
  if(opacity<=0)return;
  const im=images[name],w=im.width*scale,h=im.height*scale;
  ctx.save();ctx.globalAlpha=opacity;ctx.drawImage(im,x-w/2,y-h/2,w,h);ctx.restore();
}
function leaders(side,amount,cx){
  if(!amount)return;
  const flip=side===0?1:-1, textX=side===0?505:1415;
  const points=[[textX-80*flip,222],[textX+85*flip,222],[cx,447]];
  ctx.save();ctx.globalAlpha=amount;ctx.lineWidth=3.4;ctx.strokeStyle=side===0?'#cff06d':'#ff817a';
  ctx.lineJoin='round';ctx.lineCap='round';ctx.beginPath();ctx.moveTo(...points[0]);
  ctx.lineTo(...points[1]);ctx.lineTo(...points[2]);ctx.stroke();
  ctx.beginPath();ctx.arc(...points[2],4.1,0,Math.PI*2);ctx.fillStyle=ctx.strokeStyle;ctx.fill();ctx.restore();
  glyph('metric',textX,163,amount,.73);
}
window.shotFrame=k=>{
  const previous=frameGeometry(baseFrame+k),e=ease(k,0,110);
  const align=ease(k,629,842),travel=ease(k,651,895);
  const gridAlpha=ease(k,35,107),form=ease(k,72,108)*(1-ease(k,645,704));
  const linking=ease(k,930,985);
  const split=ease(k,0,45);
  dividerInk.clearRect(0,0,4,1080);
  dividerInk.fillStyle='rgba(252,255,254,'+split+')';
  dividerInk.fillRect(0,0,4,1080);
  const yawExtra=rampAngle(k);
  const oldAz=Math.atan2(previous.eye[0]-previous.target[0],previous.target[1]-previous.eye[1]);
  const highAlpha=Math.max(form,linking);
  for(let side=0;side<2;side++){
    const turn=side===0?yawExtra:0,door=previous.centers[side],gridYaw=gridStart[side]+turn;
    const adjust=shortestLine(gridStart[side]-Math.PI/2-baseAz);
    const az=blend(oldAz,baseAz,e)+turn+align*adjust;
    const r=blend(15.7,9.3,e),el=blend(32*rad,Math.PI/2-.000008,e);
    const target=previous.target.map((v,j)=>blend(v,door[j],e));
    const eye=add(target,[r*Math.cos(el)*Math.sin(az),-r*Math.cos(el)*Math.cos(az),r*Math.sin(el)]);
    // Both film windows start on the exact preceding image; the final offset brings the two edge-on gates to the seam.
    const dx=(side===0?1:-1)*480*travel;
    const crop=blend(side*960,480,e)-dx;
    window.chartOpacity=[0,1].map(i=>i===side?1:1-ease(k,43,99));
    window.chartCrop=[crop,crop+960];
    window.chartGrid=(ink,project)=>gridPlane(ink,project,door,gridYaw,gridAlpha);
    const frame=drawDeskDoors(previous.centers,previous.yaw,eye,target,0);
    if(travel>.96){
      // Occlude each half of the divider with the actual rendered gate silhouette.
      const sx=crop+(side===0?958:0);
      dividerInk.globalCompositeOperation='destination-out';
      dividerInk.drawImage(window.chartDoorLayer,sx,0,2,1080,side*2,0,2,1080);
      dividerInk.globalCompositeOperation='source-over';
    }
    ctx.drawImage(frame,crop,0,960,1080,side*960,0,960,1080);
    if(highAlpha){
      const depth=form>0?405:330;
      const glow=ctx.createLinearGradient(0,0,0,depth);
      glow.addColorStop(0,'rgba(8,18,19,'+(.46*highAlpha)+')');glow.addColorStop(.66,'rgba(8,18,19,'+(.28*highAlpha)+')');glow.addColorStop(1,'rgba(8,18,19,0)');
      ctx.fillStyle=glow;ctx.fillRect(side*960,0,960,depth);
    }
    const x=480+side*960,scale=Math.min(.62,864/images.lapse.width);
    glyph('lapse',x,83,form,scale);
    glyph('spatial',x,185,form,scale);
    if(side===0){
      glyph('mixed',x,261,form*ease(k,lockStart+4,lockStart+30),scale);
      glyph('time',x,335,form*ease(k,lockStart+25,lockStart+51),scale);
    }else glyph('zero',x,261,form*ease(k,lockStart+4,lockStart+30),scale);
    leaders(side,linking,x+dx+(side===0?-3:3));
  }
  if(split)ctx.drawImage(divider,958,0);
  return output.toDataURL('image/jpeg',.974).split(',')[1];
};

