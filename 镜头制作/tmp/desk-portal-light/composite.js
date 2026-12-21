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
  function text(label,x,y,font,color,width){
    ctx.font=font;ctx.lineJoin='round';ctx.strokeStyle='#172534';ctx.lineWidth=width;ctx.strokeText(label,x,y);
    ctx.fillStyle=color;ctx.fillText(label,x,y);
  }
  function image(key,x,y,scale,a){
    if(a<.001)return;ctx.globalAlpha=a;
    const im=images[key];ctx.drawImage(im,x,y,im.width*scale,im.height*scale);
  }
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
  function project(original){
    const [dx,dy,size]=window.table.group;
    const p=[dx+original[0]*size,dy+original[1]*size,.026+(original[2]-.026)*size];
    const view=window.introCam;
    const forward=geom.unit(geom.sub(view.target,view.eye)),right=geom.unit([forward[1],-forward[0],0]);
    const up=[right[1]*forward[2],-right[0]*forward[2],right[0]*forward[1]-right[1]*forward[0]];
    const focal=540/Math.tan(view.fov*Math.PI/360);
    const delta=geom.sub(p,view.eye), scale=focal/geom.dot(delta,forward);
    return [960+scale*geom.dot(delta,right),540-scale*geom.dot(delta,up)];
  }
  function tag(x,y,phase,color,alpha){
    if(alpha<.001)return;
    ctx.globalAlpha=alpha;
    text('e',x-57,y+19,'italic 51px Georgia',color,4.5);
    const number=(phase<-.0005?'−':phase>.0005?'+':'')+Math.abs(phase).toFixed(3);
    text(number+'i',x-29,y-4,'bold 34px Cambria',color,4);
  }
  window.renderFilm=j=>{
    const k=698,view=orbit(k),layout=tableState(j),fade=1-smooth(j,0,43);
    window.tableFrame=j;window.table=layout;window.abFrame=k;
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
    if(fade===0)return film.toDataURL('image/jpeg',.971).split(',')[1];
    const state=window.abReadings,front=project(state.front),rear=project(state.rear);
    const numeric=fade;
    const show=0;
    if(show>0){
      const factor=smooth(k,122,148),rest=1-smooth(k,200,255),s=.92;
      const split=smooth(k,210,267),w=640-508*split;
      const x=front[0]-w/2,y=front[1]-146;

      image('initial',x+23,y+17,s,show*(1-factor));
      const fx=x+22+(images.prefix.width*s+6)*(1-split);
      image('prefix',x+21,y+27,s,show*factor*rest);
      image('factor',fx,y+21-4*split,s+.34*split,show*factor);
      image('rest',fx+images.factor.width*s+9,y+17,s,show*factor*rest);
    }
    const branch=smooth(k,300,352);
    tag(front[0],front[1]-97+188*branch,state.increment,'#BEF2FF',numeric);
    tag(rear[0],rear[1]-97,-state.increment,'#F0D9FF',branch*fade);
    const fieldAlpha=fade;
    if(fieldAlpha>0){
      ctx.globalAlpha=fieldAlpha;ctx.fillStyle='#97F5C6';ctx.font='italic bold 39px Georgia';
      ctx.strokeStyle='#152C26';ctx.lineWidth=4;const [bx,by]=project([1.1,.35,6.17]);text('B',bx+13,by-1,'italic bold 39px Georgia','#97F5C6',4);
    }
    const result=fade;
    if(result>0){
      const x=1220,y=85;

      ctx.globalAlpha=result;
      image('delta',x+22,y+56,.80,result);
      const dx=x+505,dy=y+83,r=43;
      const coast=Math.min(40,Math.max(0,k-558));
      const angle=.27+.035*(578-Math.min(k,558)-coast+coast*coast/80)-state.increment;
      ctx.lineWidth=2;ctx.strokeStyle='#8998a4';ctx.beginPath();ctx.arc(dx,dy,r+7,0,2*Math.PI);ctx.stroke();
      ctx.strokeStyle='#E9F1F2';ctx.beginPath();ctx.arc(dx,dy,18,-angle-Math.PI/2,-angle);ctx.stroke();
      for(const [a,c] of [[angle,'#D6A1FF'],[angle+2*state.increment,'#55DFFF']]){
        ctx.save();ctx.translate(dx,dy);ctx.rotate(-a);ctx.fillStyle=c;ctx.strokeStyle=c;ctx.lineWidth=4;
        ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(r-4,0);ctx.stroke();
        ctx.beginPath();ctx.moveTo(r+1,0);ctx.lineTo(r-10,-5);ctx.lineTo(r-10,5);ctx.closePath();ctx.fill();ctx.restore();
      }
    }
    ctx.globalAlpha=1;
    return film.toDataURL('image/jpeg',.971).split(',')[1];
  };
}
