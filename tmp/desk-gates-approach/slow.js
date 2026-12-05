function tableState(k){
  const C=PortalStudioCore, {unit,sub,add,mul,dot}=C;
  const ease=(a,b)=>{const t=Math.max(0,Math.min(1,(k-a)/(b-a)));return t*t*t*(10+t*(-15+6*t));};
  const open=ease(29,107),place=ease(1,118),radius=1.21*open;
  const nA=unit([-.17,-.985,0]),nB=unit([.22,-.976,0]);
  // Ramp up before the encounter, then sweep through at constant normal speed.
  const t=Math.max(0,k-105),v=.0165;
  const travel=t<36?v*t*t/72:v*(t-18);
  const gate=(n,c)=>({n,u:[-n[1],n[0],0],c});
  const cube=[-4.50,-.32,.70],h=.026+1.252*open;
  const gA=gate(nA,add([cube[0],cube[1],h],mul(nA,-2.03+travel)));
  const gB=gate(nB,[-1.35,.85,h]),gates=[gA,gB];
  function map(p,i){
    const a=gates[i],b=gates[1-i],q=sub(p,a.c);
    return add(b.c,add([0,0,q[2]],add(mul(b.u,-dot(q,a.u)),mul(b.n,-dot(q,a.n)))));
  }
  return {gates,map,cube,half:.46*ease(45,95),radius,open,group:[3.05*place,.30*place,1-.37*place]};
}

async function setupFilm(encoded,cam){
  window.introCam=cam;
  const images={};
  for(const [key,value] of Object.entries(encoded)){
    const im=new Image();im.src='data:image/png;base64,'+value;await im.decode();images[key]=im;
  }
  const film=document.createElement('canvas');film.width=1920;film.height=1080;
  const ctx=film.getContext('2d',{alpha:false});
  const story={params:portalEmbedding.document().params,local:0,shot:{duration:54}};
  function smooth(k,a,b){const t=Math.max(0,Math.min(1,(k-a)/(b-a)));return t*t*(3-2*t);}
  const geom=PortalStudioCore;
  // Smooth acceleration off the fixed incoming shot, with a soft landing at the end.
  function orbit(k){
    const span=52, total=698;
    const ramp=f=>f*f/(2*span);
    let distance;
    if(k<span)distance=ramp(k);
    else if(k>total-span)distance=total-span-ramp(total-k);
    else distance=k-span/2;
    const angle=21*Math.PI/180*distance/(total-span);
    const [x,y,z]=cam.eye;
    return {...cam,eye:[x*Math.cos(angle)-y*Math.sin(angle),x*Math.sin(angle)+y*Math.cos(angle),z]};
  }
  const initial=orbit(698),frames=190;
  const endEye=[-3.70,-9.5,3.05],endLook=[-3.27,-.9,1.25];
  function pointOnArc(start,end,bend,u){
    const bow=4*u*(1-u);
    return start.map((x,i)=>x+(end[i]-x)*u+bend[i]*bow);
  }
  window.renderFilm=f=>{
    const t=Math.min(1,f/(frames-1));
    const u=t*t*t*(10+t*(-15+6*t));
    const view={eye:pointOnArc(initial.eye,endEye,[.24,-.22,.16],u),
                target:pointOnArc(initial.target,endLook,[0,0,.06],u),fov:initial.fov};
    // Carry the sweep velocity over the cut, then settle the apparatus during the approach.
    const slowRate=0.028, rampFrames=36, x=Math.min(f/rampFrames,1);
    const j=382+slowRate*f+(1-slowRate)*rampFrames*(x-x*x*x+.5*x*x*x*x),layout=tableState(j);
    window.tableFrame=j;window.table=layout;window.abFrame=698;
    if(layout.open>.002){
      const f=geom.unit(geom.sub(view.target,view.eye)),r=geom.unit([f[1],-f[0],0]);
      const up=[r[1]*f[2],-r[0]*f[2],r[0]*f[1]-r[1]*f[0]],focal=540/Math.tan(view.fov*Math.PI/360);
      window.portalROI=layout.gates.map(g=>{
        const screen=[];
        for(const i of [-1,1])for(const l of [-1,1]){
          const p=geom.add(g.c,geom.add(geom.mul(g.u,i*(layout.radius+.08)),[0,0,l*(layout.radius+.08)]));
          const delta=geom.sub(p,view.eye),fac=focal/geom.dot(delta,f);
          screen.push([960+fac*geom.dot(delta,r),540+fac*geom.dot(delta,up)]);
        }
        const low=[0,1].map(j=>Math.max(0,Math.floor(Math.min(...screen.map(p=>p[j])))-3));
        const high=[0,1].map(j=>Math.min(j?1080:1920,Math.ceil(Math.max(...screen.map(p=>p[j])))+3));
        return [...low,high[0]-low[0],high[1]-low[1]];
      });
      for(let i=0;i<2;i++){
        const dest=layout.gates[1-i],n=dest.n;
        window.introCam={eye:layout.map(view.eye,i),target:layout.map(view.target,i),fov:view.fov};
        window.exitCut=[...n,-geom.dot(n,dest.c)];window.portalPass=i+1;
        PortalPaperRender.frame(1920,1080,story);
      }
    }
    window.exitCut=null;window.portalPass=0;window.introCam=view;
    ctx.globalAlpha=1;ctx.drawImage(PortalPaperRender.frame(1920,1080,story),0,0);
    return film.toDataURL('image/jpeg',.971).split(',')[1];
  };
}

