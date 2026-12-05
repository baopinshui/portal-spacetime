const fs=require('fs'),vm=require('vm');const win={}, ctx={window:win,portalEmbedding:{renderFrame(){}}};vm.runInNewContext(fs.readFileSync('tmp/desk-flight/scene.js','utf8'),ctx);
let minBore=9,minDesk=100,wallGap=12,maxStep=0,lastEye;const h=.41,R=1.55;
for(let k=0;k<1124;k++){
 win.drawNext(k);const {fold,lift}=win.paperState,{eye}=win.filmCamera;
 let [x,y,z]=eye;z-=lift+.045;
 if(lastEye)maxStep=Math.max(maxStep,Math.hypot(...eye.map((v,j)=>v-lastEye[j])));lastEye=eye;
 minDesk=Math.min(minDesk,eye[2]+.41+.032-.026);
 if(fold>.99999){
  const r=Math.hypot(Math.max(0,Math.abs(x)-R),y);
  if(Math.abs(x)<3.6 && Math.abs(y)<2.32 && r>1 && Math.min(Math.abs(z+h),Math.abs(z-h))<.025)throw Error('sheet too close frame '+k);
  if(Math.abs(z)<h && r<1.6){const radius=1-Math.sqrt(h*h-z*z);wallGap=Math.min(wallGap,Math.abs(r-radius));if(k>=700 && k<876)minBore=Math.min(minBore,radius-r);}
 }
}
console.log({minBore,wallGap,minDesk,maxStep}); if(minBore<.12 || minDesk<.2 || wallGap<.1)throw Error('clearance');
