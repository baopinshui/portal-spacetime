window.beginCompound=async function(width,hq){
  const json=async name=>(await fetch(name)).json();
  const poses=await json('poses.json'),scene=await json('scene.json');
  const base='/examples/material-results/',stem='dust_rel_flip';
  cancelAnimationFrame(raf);paused=true;
  const files=await Promise.all(['.lod.gz','.psolid.gz'].map(async suffix=>{
    const name=stem+suffix,res=await fetch(base+name);
    if(!res.ok) throw Error(name+' '+res.status);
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
  const anchor=poses[1291-630];
  const free=new PortalCamera(geometry,{chart:0,pair:0,q:anchor.eye},{forward:anchor.forward,up:[0,1,0]});
  free.reset({chart:0,pair:0,q:anchor.eye},anchor.forward,[0,1,0]);
  free.coordinateTime=-2.65;free.properTime=0;free.setMode('free');
  const track=[];
  for(let i=0;i<743;i++){
    track.push({state:JSON.parse(JSON.stringify(free.state)),t:free.coordinateTime,tau:free.properTime,
                U:free.U.slice(),E:free.E.map(v=>v.slice())});
    const dt=1.22/60;
    free.update(dt/2);free.update(dt/2);
    if(free.frozen||free.lastError)throw Error('Camera transport '+i+' '+free.lastError);
  }
  window.compoundFrame=async k=>{
    if(k<1291){
      const p=poses[k-630];
      camera.reset({chart:0,pair:0,q:p.eye},p.forward,[0,1,0]);camera.setMode('static');
      const rise=45,u=Math.max(0,(k-1291+rise)/rise);
      camera.coordinateTime=-2.65-(1-u**3)*1.22*(rise/60)/3;camera.properTime=0;
    } else {
      const s=track[k-1291];camera.state=JSON.parse(JSON.stringify(s.state));camera.setMode('free');
      camera.coordinateTime=s.t;camera.properTime=s.tau;camera.U=s.U.slice();camera.E=s.E.map(v=>v.slice());
    }
    const samples=hq?[[-.25,-.25],[.25,.25]]:[[0,0]];
    for(let j=0;j<samples.length;j++){
      view.origin=samples[j];draw(view,true);ctx.globalAlpha=1/(j+1);ctx.drawImage(canvas,0,0);
    }
    ctx.globalAlpha=1;
    return film.toDataURL('image/png').split(',')[1];
  };
  return {width,range:data.meta.maxStrain,worldline:track.filter((s,j)=>j%30===0||j===742)};
};
