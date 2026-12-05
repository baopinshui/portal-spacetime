const reflectionScene=SCENE_DATA;
let reflectionKey='',reflectionView;
window.reflectSample=async function(s,width){
  const {add,sub,mul}=ProperPortal;
  const height=width*9/16;
  cancelAnimationFrame(raf);paused=true;
  studioExportSize=[width,height]; resize();
  const key=[s.a,s.omega].join('/');
  if(reflectionKey!==key){
    const cfg=structuredClone(reflectionScene);
    cfg.params={R:2,a:s.a,h:2*s.a/Math.PI};
    cfg.mouths[0].motion.keys.forEach((k,i)=>{k.tau=i*2*Math.PI/s.omega;k.omega=[0,s.omega,0];});
    cfg.settings={...settings,lightSpeed:1,rayMode:0,rayMix:0,doppler:true,colorShift:true,
      transferEnabled:false,dynamicScale:1,brightnessMin:.25,brightnessMax:4,budget:1024,step:.08,fogDistance:0,exposure:1.5,debug:0};
    setScene(cfg);await prepareProperRenderer();cancelAnimationFrame(raf);paused=true;resize();reflectionKey=key;
  }
  const incidence=s.angle*Math.PI/180,theta=s.pitch*Math.PI/180;
  const dir0=[s.side*Math.cos(incidence)*Math.cos(theta),Math.cos(incidence)*Math.sin(theta),Math.sin(incidence)];
  const P=(s.phase||0)*Math.PI/180,c=Math.cos(P),n=Math.sin(P);
  const spin=([x,y,z])=>[x*c+z*n,y,-x*n+z*c];
  const target=add(reflectionScene.mouths[0].center,spin([s.x,s.y||0,s.face*s.a]));
  const dir=spin(dir0),eye=sub(target,mul(dir,s.dist)),time=(2*Math.PI+P)/s.omega+s.dist;
  const T=time+(s.dt||0), shifted=geometry.localEvent(0,T,eye).q;
  if(Math.hypot(Math.max(0,Math.hypot(...shifted.slice(0,2))-2),shifted[2])<s.a)return {inside:true};
  camera.reset({chart:0,pair:0,q:eye},dir,[0,1,0]);camera.setMode('static');camera.coordinateTime=T;camera.properTime=T;settings.fov=s.fov;
  const view={rect:[0,0,width,height],origin:[0,0],size:[width,height]};
  const film=document.createElement('canvas');film.width=width;film.height=height;
  const ctx=film.getContext('2d',{alpha:false});
  const shoot=(debug,type)=>{settings.debug=debug;draw(view,true);ctx.drawImage(canvas,0,0);return film.toDataURL(type,.97).split(',')[1];};
  const mask=shoot(60,'image/png'),pic=shoot(0,'image/jpeg');
  const st=getState();
  const scene={params:st.params,mouths:st.mouths,objects:st.objects,settings:st.settings,camera:st.camera};
  return {mask,pic,eye,dir,T,target,scene:width>=960?scene:null};
};
