const output=document.createElement('canvas');output.width=1920;output.height=1080;
const mixCtx=output.getContext('2d',{alpha:false});
const plate=document.createElement('canvas');plate.width=1920;plate.height=1080;
const ink=plate.getContext('2d',{alpha:false});
const rad=Math.PI/180,params={R:2,a:1,h:.45},opts={params,local:0,shot:{duration:54}};
const geom=PortalPaperFilm.geometry(params),size=Math.max(1,geom.X/3.6);
const centerY=geom.Y+Math.PI*geom.h/2,deskZ=-geom.h-.032;
const orientation=Math.atan2(-1.13,.08),cs=Math.cos(orientation),sn=Math.sin(orientation);
const {add,sub,mul,dot,unit}=PortalStudioCore;
const world=([x,y,z])=>[size*(cs*x-sn*y),centerY+size*(sn*x+cs*y),deskZ+size*z];
const sheet={fold:1,cut:1,arc:1,sweep:1,lift:1.8,downward:true,softPaper:1,relief:.55,ink:0,guide:0};
// The mesh first contracts by 1/2 about the fold, then expands by 1.8 about the lifted pivot.
const bottom=.045-geom.h,midHeight=bottom+1.95*geom.h+sheet.lift;
const mat=deskZ+.026*size;
const paperAnchor=world([.11,-2.21,.026]);
paperAnchor[2]=mat+.64*(.9*(bottom+midHeight)-.4*(.09-geom.h+sheet.lift)-mat);
const beltAnchor=world([4.64,1.51,.026+1.05*2.1]);
const rightVector=[.65,.759934,0],depthVector=[-.759934,.65,0],middle=[2.65,-.20,1.13/size+.32];
const orbit=add(add(middle,mul(rightVector,-2.28)),mul(depthVector,.25));
const rail=add(add(middle,mul(rightVector,2.12)),mul(depthVector,-.30));
const old=new Image(),symbol=new Image();
old.src='../chapter-five-dirac-gates/delivery/f1032.jpg';symbol.src='../paper-collapse/cross.png';
Promise.all([old.decode(),symbol.decode()]).then(()=>window.readyToRender=true).catch(e=>window.failReason=String(e));
function ease(k,a,b){const u=Math.min(1,Math.max(0,(k-a)/(b-a)));return u*u*u*(10+u*(-15+6*u));}
function frameGeometry(k){
  const t=k/60,az=(360+.64*3547/60+.64*t+.76*(t-1.35*(1-Math.exp(-t/1.35))))*rad;
  const focus=ease(k,175,315);
  const target=[2.65,-.20,1.93-.47*focus],el=(34.-2.*focus)*rad,r=15.7;
  const eye=add(target,[r*Math.cos(el)*Math.sin(az),-r*Math.cos(el)*Math.cos(az),r*Math.sin(el)]);
  const pos=world(eye),f=unit(sub(world(target),pos)),right=unit([f[1],-f[0],0]);
  const up=[right[1]*f[2],-right[0]*f[2],right[0]*f[1]-right[1]*f[0]];
  function project(p){const v=sub(p,pos),s=540/Math.tan(18.5*rad)/dot(v,f);return [960+dot(v,right)*s,540-dot(v,up)*s];}
  // The earlier tabletop pair used a rotating orbital frame and a fixed-yaw harmonic slider.
  const motionTime=.60*(k-224)/60, turn=2*Math.PI*motionTime/2.22;
  const theta=turn+.4,q=2*Math.PI*motionTime/1.78-.28;
  const centers=[add(orbit,add(mul(rightVector,1.02*Math.cos(theta)),mul(depthVector,1.02*Math.sin(theta)))),
                 add(rail,mul(rightVector,1.14*Math.sin(q)))];
  return {eye,target,project,centers,yaw:[.59+turn,.48]};
}
function desk(cam,visible){
  window.filmCamera={eye:world(cam.eye),target:world(cam.target),fov:37};
  window.showPaper=visible;window.paperState=sheet;window.paperCopies=[];window.exitCut=null;
  return PortalPaperRender.frame(1920,1080,opts);
}
function question(k){
  const strength=ease(k,407,426)*(1-ease(k,530,554));if(!strength)return;
  ink.save();ink.translate(plate.width/2,plate.height/2);ink.scale(.77,.77);
  ink.globalAlpha=strength;ink.textAlign='left';ink.textBaseline='alphabetic';ink.lineJoin='round';
  ink.font='bold 305px Arial';ink.strokeStyle='#182029';ink.lineWidth=12;
  const m=ink.measureText('?');
  const x=(m.actualBoundingBoxLeft-m.actualBoundingBoxRight)/2;
  const y=(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2;
  ink.strokeText('?',x,y);ink.fillStyle='white';ink.fillText('?',x,y);ink.restore();
}
window.shotFrame=k=>{
  const shift=Math.round(1920*ease(k,0,52));
  if(k===0){mixCtx.drawImage(old,0,0);return output.toDataURL('image/jpeg',.974).split(',')[1];}
  const cam=frameGeometry(k),paper=1-ease(k,204,241),doors=ease(k,235,270);
  window.shotSpin=4*Math.PI;window.wind=[12.8025,25.1775,1,1];window.paperState=sheet;window.paperCopies=[];window.exitCut=null;
  if(doors<1){
    if(paper>0){
      ink.drawImage(desk(cam,true),0,0);
      if(paper<1){ink.globalAlpha=1-paper;ink.drawImage(desk(cam,false),0,0);ink.globalAlpha=1;}
    }else ink.drawImage(desk(cam,false),0,0);
  }
  if(doors>0){
    ink.globalAlpha=doors;ink.drawImage(drawDeskDoors(cam.centers,cam.yaw,cam.eye,cam.target,0),0,0);ink.globalAlpha=1;
  }
  const fadeCross=1-ease(k,200,218);
  function mark(anchor,on){
    const strength=on*fadeCross;
    if(!strength)return;
    const [x,y]=cam.project(anchor),w=224*(.92+.08*strength);
    ink.globalAlpha=strength;ink.drawImage(symbol,x-w/2,y-w/2,w,w);ink.globalAlpha=1;
  }
  mark(paperAnchor,ease(k,87,104));
  mark(beltAnchor,ease(k,106,123));
  question(k);
  if(shift<1920)mixCtx.drawImage(old,-shift,0);
  mixCtx.drawImage(plate,1920-shift,0);
  if(shift>0 && shift<1920){
    const alpha=ease(shift,0,55)*(1-ease(shift,1865,1920));
    mixCtx.fillStyle='rgba(255,255,255,'+alpha+')';mixCtx.fillRect(1918-shift,0,4,1080);
  }
  return output.toDataURL('image/jpeg',.974).split(',')[1];
};
