const fs=require('fs'),vm=require('vm'),w={};vm.runInNewContext(fs.readFileSync('tmp/desk-develop/scene.js','utf8'),{window:w,portalEmbedding:{renderFrame(){}}});
const h=.41,Y=2.32,b=Math.PI*h,A=[0,Y+b/2,.045-h];let prev,angles=[],hits=[],inside=100;
for(let k=0;k<1945;k++){
 w.drawNext(k);const c=w.filmCamera,s=w.paperState,vec=c.eye.map((v,i)=>v-c.target[i]),mag=Math.hypot(...vec),dir=vec.map(x=>x/mag);
 if(prev)angles.push([Math.acos(Math.min(1,dir.reduce((sum,x,i)=>sum+x*prev[i],0)))*180/Math.PI,k]);prev=dir;
 const [x,y,z]=c.eye.map((v,i)=>2*v-A[i]-(i===2?s.lift+.045:0)),r=Math.hypot(Math.max(0,Math.abs(x)-1.55),y);
 if(s.fold>.99999 && (s.ghost??1)>.5 && Math.abs(x)<3.6 && Math.abs(y)<Y && r>1 && Math.min(Math.abs(z+h),Math.abs(z-h))<.035)hits.push(k);
 if(s.ink>.001&&s.ink<.999&&Math.abs(z)<h)inside=Math.min(inside,.5*(1-Math.sqrt(h*h-z*z)-r));
}console.log('max view angle per frame',angles.sort((a,b)=>b[0]-a[0]).slice(0,4),'sheet hits',hits,'ink interior clearance',inside);
