const fs=require('fs'),vm=require('vm'),w={};vm.runInNewContext(fs.readFileSync('tmp/desk-half/scene.js','utf8'),{window:w,portalEmbedding:{renderFrame(){}}});
const h=.41,Y=2.32,b=Math.PI*h,A=[0,Y+b/2,.045-h],mat=-h-.032+.026;
let minR=Infinity,minStock=Infinity,minEye=Infinity, above=Infinity, minTip=Infinity;
for(let k=0;k<1124;k++){
 w.drawNext(k);const {fold,lift,downward}=w.paperState,cam=w.filmCamera;
 const e=cam.eye.map((v,i)=>2*v-A[i]);e[2]-=lift+.045;
 const [x,y,z]=e;const r=Math.hypot(Math.max(0,Math.abs(x)-1.55),y);minEye=Math.min(minEye,cam.eye[2]-mat);
 if(fold>.99999){
   if(Math.abs(x)<3.6 && Math.abs(y)<Y && r>1 && Math.min(Math.abs(z+h),Math.abs(z-h))<.035)throw Error('sheet hit '+k);
   if(Math.abs(z)<h && k>698 && k<=871)minR=Math.min(minR,(1-Math.sqrt(h*h-z*z)-r)*.5);
 }
 if(downward){
   const ang=fold*Math.PI,sa=Math.sin(ang),ca=Math.cos(ang),arc=b*(ang>1e-10?(1-ca)/ang:0);
   let lowest=Math.min(0,h-arc-2*Y*sa);
   for(let i=0;i<=128;i++){let v=Math.PI/2+i*Math.PI/256;lowest=Math.min(lowest,h-arc+sa*(-1+h*Math.sin(v)-Y)-ca*(h+h*Math.cos(v)));}
   minStock=Math.min(minStock,(A[2]+.045+lift+lowest)/2-mat);
   if(k>=963)above=Math.min(above,z-h);
   minTip=Math.min(minTip,(A[2]+.045+lift)/2-mat);
 }
}
console.log({minR,minEye,minStock,above,minTip});if(minR<.1||minEye<.1||minStock<.006||above<=0)throw Error('clearance');
