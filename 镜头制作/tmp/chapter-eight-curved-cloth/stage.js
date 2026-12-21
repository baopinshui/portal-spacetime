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

const canvas=document.createElement('canvas'),ctx=canvas.getContext('2d',{alpha:false});
const home=[.65,1.,0];
const verts=new Float32Array(12*6*(128*64+128*50+48*48*2+2560));
function model(k,cloth,progress){
 let used=0;
 function mesh(f,n,m,c,mat){
   const store=[];
   let row=n+1;
   for(let j=0;j<=m;j++)for(let i=0;i<=n;i++){
     const u=i/n,v=j/m,[pt,nor,U=u,V=v]=f(u,v,i,j);
     const p=mul(basis(add(home,pt)),sc),q=basis(nor);
     store.push([p[0],p[1]+cy,p[2],q[0],q[1],q[2],U,V,c[0],c[1],c[2],mat]);
   }
   const emit=id=>{verts.set(store[id],used);used+=12};
   for(let j=0;j<m;j++)for(let i=0;i<n;i++){
     const a=j*row+i,b=a+row;
     emit(a);emit(a+1);emit(b);emit(a+1);emit(b+1);emit(b);
   }
 }
 if(progress>0){
    const R=1.43*progress,Z=1.58,r=2.26*progress,ang=.70;
    mesh((u,v)=>{
      const t=u*PI*2,f=(v-.5)*PI,a=[cos(t)*cos(f),sin(t)*cos(f),sin(f)];
      return [add([-2.55,0,Z],mul(a,R)),a];
    },128,64,[.143,.434,.655],42);
    function saddle(t,s){
      let x=r*s*cos(t),y=r*s*sin(t);
      let X=cos(ang)*x+sin(ang)*y,Y=sin(ang)*x-cos(ang)*y;
      return [[2.55+x,y,1.84+.276*(x*X+y*Y)],unit([-.552*X,-.552*Y,1]),.5+.5*s*cos(t),.5+.5*s*sin(t)];
    }
    mesh((u,v)=>saddle(u*PI*2,v),128,50,[.12,.445,.661],43);
    mesh((u,v)=>{
      const t=u*PI*2,[p,n]=saddle(t,1),q=[cos(t),sin(t),0];
      return [add(p,add(mul(n,.026*cos(2*PI*v)*progress),mul(q,.026*sin(2*PI*v)*progress))),add(mul(n,cos(2*PI*v)),mul(q,sin(2*PI*v)))];
    },128,10,[.19,.57,.74],45);
 }
 if(cloth)for(let j=0;j<2;j++){
   const n=49;
   let q=(i,l)=>{
     let at=(j*n*n+Math.max(0,Math.min(n-1,l))*n+Math.max(0,Math.min(n-1,i)))*3;
     return [(j?2.55:-2.55)+cloth[at],cloth[at+1],cloth[at+2]];
   };
   mesh((u,v,i,l)=>{
     const X=sub(q(i+1,l),q(i-1,l)),Y=sub(q(i,l+1),q(i,l-1));
     return [q(i,l),unit(cross(X,Y))];
   },48,48,[.963,.819,.548],44);
 }
 return {data:verts.subarray(0,used),key:k};
}
function camera(k){
 const pull=ease(k,0,211),later=ease(k,266,694);
 const theta=rad*(-9*ease(k,20,238)+17*ease(k,235,765));
 const phi=rad*(90-68*pull+12*later);
 const fov=40,r0=540/Math.tan(fov*rad/2)/138;
 const d=r0+(11.87-r0)*pull-1.28*ease(k,290,742);
 const outward=[sin(theta)*cos(phi),-cos(theta)*cos(phi),sin(phi)],up=[-sin(theta)*sin(phi),cos(theta)*sin(phi),cos(phi)];
 const focus=add(home,[.29*pull,0,.055+2.16*pull-.93*ease(k,255,480)]);
 const eye=add(focus,mul(outward,d));
 return {eye:world(eye),target:world(focus),up:basis(up),fov,origin:eye,forward:mul(outward,-1),right:[cos(theta),sin(theta),0],zenith:up};
}
function project(cam,x,y){
 const vec=sub(add(home,[x/138,-y/138,.055]),cam.origin);
 const t=540/Math.tan(cam.fov*PI/360)/dot(cam.forward,vec);
 return [960+t*dot(cam.right,vec),540-t*dot(cam.zenith,vec)];
}
window.capture=({k,w,ss,cloth})=>{
 const cam=camera(k);
 if(canvas.width!==w){canvas.width=w;canvas.height=w*9/16}
 ctx.imageSmoothingQuality='high';
 window.showPaper=false;window.filmCamera=cam;
 const progress=ease(k,71,156);
 const clothOpacity=ease(k,175,205);
 const data=cloth?new Float32Array(Uint8Array.from(atob(cloth),c=>c.charCodeAt(0)).buffer):null;
 window.paperState={cut:0,fold:0,ink:0,arc:0,sweep:0,guide:0,diagram:[0,0,0,progress]};
 function draw(fabric,a,idx){
    window.asset=model(idx,fabric,progress);
    const surface=PortalPaperRender.frame(w*ss,canvas.height*ss,cfg);
    ctx.globalAlpha=a;ctx.drawImage(surface,0,0,w,canvas.height);
 }
 if(clothOpacity<1)draw(null,1,progress===0?-1:progress===1?-2:k);
 if(clothOpacity>0)draw(data,clothOpacity,k);
 return {img:canvas.toDataURL('image/png').split(',')[1],gpu:window.adapter,
 corners:[[-644,-468],[644,-468],[644,468],[-644,468]].map(p=>project(cam,...p))};
};
})();
