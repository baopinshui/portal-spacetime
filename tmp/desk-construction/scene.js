(() => {
 const rad=Math.PI/180,h=.41,Y=2.32,bend=Math.PI*h;
 const ease=(from,to,k)=>{const u=Math.max(0,Math.min(1,(k-from)/(to-from)));return u*u*(3-2*u);};
 const mix=(a,b,w)=>a.map((v,j)=>v+(b[j]-v)*w);
 function polar(center,az,alt,d){
   return center.map((v,j)=>v+d*[Math.sin(az)*Math.cos(alt),-Math.cos(az)*Math.cos(alt),Math.sin(alt)][j]);
 }
 window.drawNext=k=>{
   const fold=ease(14,215,k)*(1-ease(937,1103,k));
   window.showPaper=true;
   window.paperState={fold,cut:ease(240,330,k),arc:ease(335,393,k),sweep:ease(394,575,k),guide:1-ease(561,592,k),ink:ease(620,844,k)};
   const t=(3735+k)/60, az=(-4+2.15*716/60+.64*t+1.51*1.8*(1-Math.exp(-t/1.8)))*rad+Math.atan2(-1.13,.08);
   const flat=[0,Y+bend/2,-h-.032-.08],wideEye=polar(flat,az,45*rad,17.8);
   const during=ease(6,215,k),approach=ease(220,395,k),low=ease(534,677,k),back=ease(851,926,k),open=ease(937,1103,k);
   const closeTarget=[0,-.23,.15],closeEye=[-1.65,-6.85,2.7];
   let target=mix(flat,[0,.65,1.2],during),eye=mix(wideEye,polar([0,.65,1.2],az,32*rad,12.7),during);
   target=mix(target,closeTarget,approach);eye=mix(eye,closeEye,approach);
   target=mix(target,[0,-.97,.05],low);eye=mix(eye,[-.40,-4.92,.19],low);
   const wideTarget=mix([0,.58,.74],flat,open),wide=polar(wideTarget,az,(32+13*open)*rad,17.0+.8*open);
   target=mix(target,wideTarget,back);eye=mix(eye,wide,back);
   // Follow the free edge while it rises. Leave room above the whole sheet at vertical.
   const rise=Math.sin(Math.PI*fold),shift=[0,.34*rise,2.48*rise];
   eye=eye.map((a,i)=>a+shift[i]);target=target.map((a,i)=>a+shift[i]);
   const fit=ease(1,34,k)*(1-ease(182,221,k))+ease(851,926,k)*(1-ease(1099,1123,k));
   if(fit>0){
     const sub=(a,b)=>a.map((x,i)=>x-b[i]),dot=(a,b)=>a.reduce((v,x,i)=>v+x*b[i],0);
     const unit=a=>a.map(x=>x/Math.hypot(...a));
     const f=unit(sub(target,eye)),r=unit([f[1],-f[0],0]),u=[-r[1]*f[2],r[0]*f[2],r[1]*f[0]-r[0]*f[1]];
     const dist=Math.hypot(...sub(eye,target)),slope=Math.tan(18.5*rad),angle=Math.PI*fold;
     let required=dist;
     for(const station of [-2*Y,...Array.from({length:17},(_,i)=>bend*i/16),bend+2*Y]){
       const arc=Math.max(0,Math.min(bend,station)),half=angle*arc/(2*bend);
       const length=arc*(half<1e-6?1:Math.sin(half)/half);
       const y=Y+length*Math.cos(half)+(station-arc)*Math.cos(2*half);
       const z=-h+.045+length*Math.sin(half)+(station-arc)*Math.sin(2*half);
       for(const x of [-3.6,3.6]){
         const d=sub([x,y,z],target),near=dot(d,f);
         required=Math.max(required,Math.abs(dot(d,r))/(slope*16/9*.93)-near,Math.abs(dot(d,u))/(slope*.88)-near);
       }
     }
     eye=eye.map((v,i)=>v-f[i]*(required-dist)*fit);
   }
   window.filmCamera={eye,target,fov:37};
   return portalEmbedding.renderFrame(0,1920,1080);
 };
})();
