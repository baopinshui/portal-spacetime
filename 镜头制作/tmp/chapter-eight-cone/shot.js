(function(){
'use strict';
const {add,sub,mul,unit,dot,mix}=PortalStudioCore;
const {sin,cos,PI,abs,sqrt}=Math;
const rad=PI/180,cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const ease=(t,l=0,h=1)=>{const x=Math.max(0,Math.min(1,(t-l)/(h-l)));return x*x*x*(10+x*(-15+6*x));},lin=(a,b,t)=>a+(b-a)*t;
const cfg={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
const g=PortalPaperFilm.geometry(cfg.params),sc=Math.max(1,g.X/3.6),cy=g.Y+PI*g.h/2,deskZ=-g.h-.032;
const angle=Math.atan2(-1.13,.08),ax=cos(angle),ay=sin(angle);
const basis=([x,y,z])=>[ax*x-ay*y,ay*x+ax*y,z],world=p=>add([0,cy,deskZ],mul(basis(p),sc));
const A=2.16,B=.96,L=.9*PI,a=1.62,small=.72,bend=.155,S=L-PI*bend,
 theta0=Math.acos((a-small)/S),t0=theta0-PI/2,H=bend+.5*S*sin(theta0),X=4.48,Y=2.74,Z=.055+H,warm=[.91,.885,.80],tint=[.87,.855,.783];
const home=[.65,1.,0],sinc=t=>Math.abs(t)<1e-6?1-t*t/6:sin(t)/t;
// s measures material arclength. Keep it fixed while reducing the curvature of each fillet.
function profile(u,flatten=0,turn=0){
 const length=L*u,first=theta0*bend;
 const ang=phi=>lin(phi-PI/2,t0,flatten)+turn;
 let r=0,z=0;
 function section(ds,alpha,beta){
    let m=(alpha+beta)*.5,t=ds*sinc(.5*(beta-alpha));
    r+=t*sin(m);z-=t*cos(m);
 }
 let len=Math.min(first,length),q=ang(len/bend);
 section(len,ang(0),q);
 if(length>first){
   const straight=Math.min(S,length-first);section(straight,q,q);
   if(length>first+S){const tail=length-first-S;let e=ang(theta0+tail/bend);section(tail,q,e);q=e;}
 }
 return {r,z,q};
}
const mx=1288/276,my=936/276;
const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d',{alpha:false});
let frozen=null;
function asset(k,all,show,ma,mb,pos){
 const flat=ease(k,196,281),leave=ease(k,181,249),land=ease(k,228,289),morph=ease(k,462,550);
 const held=all&&k<180;
 if(held&&frozen)return frozen;
 const data=[],id=held?'base':k+'-'+all+'-'+show;
 function put(p,n,u,v){return [mul(basis(add(home,p)),sc),basis(n),u,v];}
 function mesh(f,nu,nv,color,material){
  let rows=[];
  for(let j=0;j<=nv;j++){const row=[];for(let i=0;i<=nu;i++)row.push(f(i/nu,j/nv));rows.push(row);}
  function vertex(t){data.push(t[0][0],cy+t[0][1],t[0][2],...t[1],t[2],t[3],...color,material);}
  for(let j=0;j<nv;j++)for(let i=0;i<nu;i++){
   const o=rows[j][i],q=rows[j][i+1],r=rows[j+1][i+1],s=rows[j+1][i];
   vertex(o);vertex(q);vertex(r);vertex(o);vertex(r);vertex(s);
  }
 }
 if(all){
  // The outer sheet is one continuous half-turn, independent of the two throat fillets.
  // The 40 intervals along the hinge match the 40 boundary segments of each cut leaf.
  for(const high of [true,false]){
   const z=high?Z+H:Z-H;
   const w=high?A:B,r=high?a:small,mat=high?13:14;
   const leaf=(x,y)=>put([x,y,z],[0,0,high?1:-1],x,y);
   // Join the opening and its wall at shared vertices, including in the shadow atlas.
   for (const sign of [-1,1]){
     mesh((u,v)=>leaf(w*(2*u-1),sign*lin(r,Y,v)),1,1,warm,mat);
     mesh((u,v)=>{
       const t=(u-.5)*PI;
       const x=w+(X-w)*Math.min(1,4*u,4-4*u),y=Y*Math.max(-1,Math.min(1,4*u-2));
       return leaf(sign*lin(w+r*cos(t),x,v),lin(r*sin(t),y,v));
     },80,1,warm,mat);
   }
  }
  mesh((u,v)=>{
    const theta=PI*v,y=Y*(2*u-1),nx=(v===0||v===1)?0:-sin(theta),nz=cos(theta);
    return put([-X+H*nx,y,Z+H*nz],[nx,0,nz],y,H*theta);
  },40,144,warm,18);
  // End patches are the two halves of a single rim, translated to the tapered strip ends.
  for(let sign of [-1,1]){
   mesh((u,v)=>{
    let t=(u-.5)*PI,P=profile(v),r=a+P.r,w=lin(A,B,v),dr=L*sin(P.q),dz=-L*cos(P.q);
    const pos=[sign*(w+r*cos(t)),r*sin(t),Z+H+P.z];
    const du=[-sign*sin(t),cos(t),0],dv=[sign*(B-A+dr*cos(t)),dr*sin(t),dz];
    return put(pos,unit(mul(cross(du,dv),sign)),2*u-1,v);
   },80,144,tint,15);
  }
  mesh((u,v)=>{let P=profile(v);return put([lin(A,B,v)*(2*u-1),-a-P.r,Z+H+P.z],[0,cos(P.q),-sin(P.q)],2*u-1,v)},1,144,warm,16);
 }
 if(k<290){
  const turn=(PI/2-t0)*ease(k,201,278);
  const mid0=profile(.5),mid1=profile(.5,flat,turn);
  const y0=(a+mid0.r)*(1-flat),z0=Z+H+mid0.z;
  mesh((u,v)=>{
   const P=profile(v,flat,turn),w=lin(A,B,v);
   const y=y0+P.r-mid1.r;
   const z=z0+1.04*leave-(z0+1.04-.055)*land+P.z-mid1.z;
   return put([w*(2*u-1),y,z],[0,-cos(P.q),-sin(P.q)],2*u-1,v);
  },1,144,warm,17);
 }else{
  const hh=lin(L/2,my,morph);
  mesh((u,v)=>put([(2*u-1)*lin(lin(A,B,v),mx,morph),hh*(2*v-1),.055],[0,0,1],2*u-1,v),1,1,warm,19);
  for(let sig of [-1,1]){
   mesh((u,v)=>{let y=.5+.5*sig;return put([(2*u-1)*lin(lin(A,B,y),mx,morph),sig*hh,.055-.025*v],[0,sig,0],u,v)},1,1,tint,18);
   mesh((u,v)=>put([sig*lin(lin(A,B,u),mx,morph),hh*(2*u-1),.055-.025*v],[sig,0,0],u,v),1,1,tint,18);
  }
 }
// Independent scene meshes for the demonstration. Coordinates relative to the sheet centre.
 function diagrams(){
   const z=.055;
   const HH=lin(L/2,my,morph),w0=lin(A,mx,morph),w1=lin(B,mx,morph);
   const yieldPaper=1-ease(k,447,514);
   const half=.50;
   function rect(x1,y1,x2,y2,z,col) {
     if(y1>=y2||x1>=x2)return;
     mesh((u,v)=>put([lin(x1,x2,u),lin(y1,y2,v),z],[0,0,1],u,v),1,1,col,20);
   }
   if(yieldPaper>0){
     const q=warm,ink=[0,112/255,146/255],weight=ease(k,290,312);
     const center=pos-L/2;
     const t=.032,blended=(c,strength=1)=>mix(q,c,yieldPaper*weight*strength);
     function onSheet(x1,y1,x2,y2,z,color){
       rect(x1,Math.max(-HH,y1),x2,Math.min(HH,y2),z,color);
     }
     // The same 9% wash and fine outline as the size comparison on the next desk sheet.
     onSheet(-half,center-half,half,center+half,z+.001,blended(ink,.09));
     for(const side of [-1,1]){
       const x=side*half;
       onSheet(x-.5*t,center-half,x+.5*t,center+half,z+.002,blended(ink));
       const y=center+side*half;
       onSheet(-half-.5*t,y-.5*t,half+.5*t,y+.5*t,z+.002,blended(ink));
     }
     for(const [sg,r,c] of [[-1,w0,[209/255,129/255,4/255]],[1,w1,[0.,135/255,191/255]]]){
       const width=.051*yieldPaper*weight;
       if(width>.00001)rect(-r,sg*HH-.5*width,r,sg*HH+.5*width,z+.003,blended(c));
     }
   }
 }
 function portals(){
   const R=[A,B],gates=[ma,mb].map(p=>sub(p,home)),colors=[[.98,.53,.17],[.16,.78,.91]];
   for(let i=0;i<2;i++){
     const g=gates[i],r=R[i];
     // The disk is rasterized at its scene depth. The radiance of each ray is looked up at its projection.
     mesh((u,v)=>{let t=2*PI*u;return put(add(g,[v*r*cos(t),0,v*r*sin(t)]),[0,-1,0],u,v)},160,1,[1,1,1],21+i);
     function ring(radius,minor,depth,material){
       mesh((u,v)=>{let t=2*PI*u,b=2*PI*v,normal=[cos(t)*cos(b),-sin(b),sin(t)*cos(b)];
        return put(add(add(g,[radius*cos(t),-depth,radius*sin(t)]),mul(normal,minor)),normal,u,v);
       },128,12,colors[i],material);
     }
     ring(r,.052,0,4);ring(r*.976,.021,.029,7);
     // Intersect each of the actual 4 x 4 checker faces with the mouth plane; there is no cap at the cut.
     const N=4,half=.50;
     const toDesk=([x,h,s])=>i===0?[x,s,h]:[-x,-s,h];
     const mapped=p=>add(g,toDesk(sub(p,[0,0,i===0?0:L])));
     for(let axis=0;axis<3;axis++)for(let sign of [-1,1]){
       const normal=[0,0,0];normal[axis]=sign;
       for(let j=0;j<N;j++)for(let l=0;l<N;l++){
         const col=(j+l)%2?[.99,.79,.35]:[.57,.37,.115];
         const lo=mul(normal,half),hi=lo.slice();
         for(const [q,o] of [[(axis+1)%3,j],[(axis+2)%3,l]]){
           lo[q]=half*(2*o/N-1);hi[q]=half*(2*(o+1)/N-1);
         }
         lo[2]+=pos;hi[2]+=pos;
         if(i===0){if(lo[2]>=0)continue;hi[2]=Math.min(hi[2],0);}
         else{if(hi[2]<=L)continue;lo[2]=Math.max(lo[2],L);}
         mesh((u,v)=>{let p=lo.slice();
           for(let [q,t] of [[(axis+1)%3,u],[(axis+2)%3,v]])p[q]=lin(lo[q],hi[q],t);
           return put(mapped(p),toDesk(normal),u,v);
         },1,1,col,23);
       }
     }
   }
 }
 if(k>=290) diagrams();
 if(show) portals();
 const geom={key:id,data:new Float32Array(data)};
 if(held)frozen=geom;
 return geom;
}
function camera(k){
 const orbit=ease(k,-50,214),take=ease(k,171,302),push=ease(k,441,554);
 const theta=rad*(32-57*orbit+25*take);
 const phi=rad*(40+38*ease(k,-6,151)-43*take+55*push);
 const fov=40,final=540/Math.tan(fov*rad/2)/138;
 const d=15.40-4.13*ease(k,-12,157)+2.03*take+(final-13.30)*push;
 const outward=[sin(theta)*cos(phi),-cos(theta)*cos(phi),sin(phi)],up=[-sin(theta)*sin(phi),cos(theta)*sin(phi),cos(phi)];
 const focus=add(home,[-.48*(1-orbit),-.18*(1-orbit),1.05+.33*orbit+.48*ease(k,152,222)-.39*take+(.055-1.47)*push]);
 const eye=add(focus,mul(outward,d));
 return {eye:world(eye),target:world(focus),up:basis(up),fov,origin:eye,forward:mul(outward,-1),right:[cos(theta),sin(theta),0],zenith:up};
}
const left=[.65-4.42,1.32,2.26],right=[.65+4.42,1.32,2.26];
const morphK=k=>ease(k,462,550);
function shot(k,W){
 const cam=camera(k),hide=ease(k,194,248),pass=ease(k,262,305)*(1-ease(k,466,515));
 const spread=ease(k,445,515),dx=spread*4.6;
 const ma=add(left,[-dx,0,0]),mb=add(right,[dx,0,0]);
 const easeSpeed=t=>t*t*t*(1.-.5*t);
 const dist=Math.abs(k-379);
 const walk=dist<70?dist:dist<98?dist-28*easeSpeed((dist-70)/28):84;
 const pos=L/2+Math.sign(k-379)*walk*.038;
 const sh=pos<0?add(ma,[0,pos,-ma[2]]):add(mb,[0,L-pos,-mb[2]]);
 const highlight=ease(k,124,180),lineOpacity=1-ease(k,453,530);
 window.showPaper=false;window.filmCamera=cam;
 window.castState=[[...ma,0],[...mb,0],[pass*.86,0,A,0]];
 window.sheetStock=[X,Y,H,L];
 window.paperState={fold:1,softPaper:1,relief:1,cut:1,arc:1,sweep:1,lift:0,guide:ease(k,8,69),ink:0,observer:[lineOpacity,pos,ease(k,246,289),morphK(k)],
 diagram:[sh[0],sh[1],highlight,pass*(1-ease(pos,-.42,.38)+ease(pos,L-.38,L+.42))]};
 if(canvas.width!==W){canvas.width=W;canvas.height=W*9/16;}
 function layer(all,alpha,show=false){
   window.asset=asset(k,all,show,ma,mb,pos);
   window.passage=show?layerCanvas:null;
   const surface=PortalPaperRender.frame(W,W*9/16,cfg);
   ctx.globalAlpha=alpha;ctx.drawImage(surface,0,0);
 }
 if(hide<1)layer(true,1);
 if(hide>0&&pass<1)layer(false,hide);
 if(pass>0){
   if(!window.lamp)layer(false,1);
   renderRays(cam,ma,mb,pass,pos,W);
   layer(false,pass,true);
 }
 ctx.globalAlpha=1;
}
function renderRays(cam,ma,mb,pass,pos,W){/*OPTICS*/}
const job=/*FRAME_LIST*/;
async function send(path,body){await fetch('/'+path,{method:'POST',body});}
async function main(){
 const [w,seq]=job;
 for(const k of seq){
   shot(k,w);
   if(k===seq[0])await send('meta',JSON.stringify({k,w,sc,cy,gpu:window.adapter}));
   const payload=canvas.toDataURL('image/png').split(',')[1];
   await send(k,payload);
 }
}
main().catch(e=>send('error',String(e)+' '+e.stack));
})();