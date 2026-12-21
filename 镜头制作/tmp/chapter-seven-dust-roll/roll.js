window.beginCompound=async function(width,hq){
  const scene=await(await fetch('roll.json')).json();
  const stem='dust_rel_roll';
  cancelAnimationFrame(raf);paused=true;
  const files=await Promise.all(['.lod.gz','.psolid.gz'].map(async suffix=>{
    const name=stem+suffix,res=await fetch('/examples/material-results/'+name);
    if(!res.ok)throw Error(name+' '+res.status);
    return new File([await res.blob()],name);
  }));
  for(const f of files)sceneAssets.set(f.name,f);
  const data=await elasticLoadAsset(files[1]);
  await elasticLoadScene(scene,data);
  const height=width*9/16;
  studioExportSize=[width,height];resize();cancelAnimationFrame(raf);paused=true;
  const view={rect:[0,0,width,height],size:[width,height],origin:[0,0]};
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ctx=film.getContext('2d',{alpha:false});
  const eye=[3.57,1.32,.83],forward=[-.57,-1.32,-.39];
  const gamma=2/Math.sqrt(3),beta=-.5;
  function init(f){
    f.reset({chart:0,pair:0,q:eye},forward,[0,1,0]);f.setMode('free');f.coordinateTime=-.95;
    f.E=f.E.map(e=>[gamma*beta*e[3],e[1],e[2],gamma*e[3]]);
    f.U=[gamma,0,0,gamma*beta];
  }
  const free=new PortalCamera(geometry,{chart:0,pair:0,q:eye},{forward,up:[0,1,0]});
  init(free);
  const track=[];
  for(let k=0;k<163;k++){
    track.push({state:JSON.parse(JSON.stringify(free.state)),t:free.coordinateTime,
      tau:free.properTime,U:free.U.slice(),E:free.E.map(e=>e.slice())});
    const dt=.024+.013*Math.max(0,Math.min(1,(k-95)/45));
    for(let s=0;s<4;s++)free.update(dt/4);
    if(free.frozen||free.lastError)throw Error('滚转入射 '+k+' '+free.lastError);
  }
  window.compoundFrame=async k=>{
    const p=track[k];camera.state=JSON.parse(JSON.stringify(p.state));camera.setMode('free');
    camera.coordinateTime=p.t;camera.properTime=p.tau;camera.U=p.U.slice();camera.E=p.E.map(e=>e.slice());
    if(k>96){
      const u=Math.min(1,(k-96)/58),s=u*u*u*(10+u*(-15+6*u));
      const center=[-3,0,.5*p.t],offset=[-1.18,1.02,1.18];
      camera.state.q=camera.state.q.map((v,j)=>v+s*(center[j]+offset[j]-v));
      const [right,up,front]=camera._restDirections();
      const dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0);
      const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
      const normalized=a=>a.map(x=>x/Math.hypot(...a));
      const end=normalized([-offset[0],-offset[1],-gamma*offset[2]]);
      const target=normalized(front.map((v,i)=>v+s*(end[i]-v))),rot=cross(front,target);
      camera.E=[right,up,front].map(axis=>{
        const a=cross(rot,axis),b=cross(rot,a);
        const e=axis.map((v,i)=>v+a[i]+b[i]/(1+dot(front,target)));
        return [gamma*.5*e[2],e[0],e[1],gamma*e[2]];
      });
    }
    const samples=hq?[[-.25,-.25],[.25,.25]]:[[0,0]];
    for(let i=0;i<samples.length;i++){view.origin=samples[i];draw(view,true);ctx.globalAlpha=1/(i+1);ctx.drawImage(canvas,0,0);}
    ctx.globalAlpha=1;return film.toDataURL('image/png').split(',')[1];
  };
  return {width,range:data.meta.maxStrain,track:track.filter((s,i)=>i%10===0||i===162)};
};
