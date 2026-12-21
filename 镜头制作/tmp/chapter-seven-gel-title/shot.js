window.beginCompound=async function(width){
 const height=width*9/16,view={rect:[0,0,width,height],size:[width,height],origin:[0,0]};
 cancelAnimationFrame(raf);paused=true;studioExportSize=[width,height];setScene(shotCfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();
 const film=document.createElement('canvas');film.width=width;film.height=height;const ctx=film.getContext('2d',{alpha:false});
 const poses=await (await fetch('poses.json')).json(),meta=await(await fetch('manifest.json')).json(),img=new Image();img.src='ink.png';await img.decode();
 window.chapterTexture=gl.createTexture();gl.activeTexture(gl.TEXTURE0+15);gl.bindTexture(gl.TEXTURE_2D,window.chapterTexture);
 gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,img);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
 gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.activeTexture(gl.TEXTURE0);
 for(const {file} of meta.packets)sceneAssets.set(file,{arrayBuffer:async()=>{const r=await fetch('cutfaces/'+file);if(!r.ok)throw Error(file);return r.arrayBuffer()}});
 let active=false;
 window.compoundFrame=async k=>{
   const p=poses[k];
   if(k>=193&&!active&&!window.cleanPlate){
     const d=await rimLoadManifest(new Blob([JSON.stringify(meta)]));
     const cfg={...shotCfg,params:meta.physics.params,mouths:meta.physics.mouths,settings:{...shotCfg.settings,lightSpeed:meta.c,timeScale:0},elasticResult:{asset:'result.material.json',color:1}};
     camera.coordinateTime=p.t*meta.c;
     window.gelMounted=true;await rimLoadScene(cfg,d);active=true;cancelAnimationFrame(raf);paused=true;resize();
   }
   if(!active&&Math.abs(params.a-p.a)>1e-10)setParameters({R:2,a:p.a,h:2*p.a/Math.PI},false);
   const delta=ProperPortal.sub(p.aim,p.q);camera.reset({chart:0,pair:0,q:p.q},ProperPortal.mul(delta,1/ProperPortal.norm(delta)),p.up);
   camera.setMode('static');settings.fov=p.fov;camera.coordinateTime=active?p.t*meta.c:708.569481724912+(426+k)/60;window.chapterAmount=p.ink;
   if(active){const d=elasticState.dataset;for(let j=0;!rimReady();j++){if(d.error||j>4000)throw Error(d.error||'Material wait');await new Promise(r=>setTimeout(r,12));}}
   draw(view,true);ctx.drawImage(canvas,0,0);return film.toDataURL('image/png').split(',')[1];
 };
 return {renderer:getState().render.renderer,width,maxStress:meta.maxStress};
};
