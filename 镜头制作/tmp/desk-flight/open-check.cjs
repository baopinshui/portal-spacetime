const fs=require('fs'),vm=require('vm'),w={};vm.runInNewContext(fs.readFileSync('tmp/desk-flight/scene.js','utf8'),{window:w,portalEmbedding:{renderFrame(){}}});
let min=Infinity;
for(let k=963;k<1124;k++){
 w.drawNext(k);let {fold,lift,downward}=w.paperState;
 if(!downward)throw Error('wrong hinge');
 let a=Math.PI*fold,h=.41,b=Math.PI*h,Y=2.32;
 for(let j=0;j<=64;j++){
  let s=-2*Y+(b+4*Y)*j/64,l=Math.max(0,Math.min(b,s)),ha=a*l/(2*b),z=-h+l*(ha<1e-6?1:Math.sin(ha)/ha)*Math.sin(ha)+(s-l)*Math.sin(2*ha);
  min=Math.min(min,lift+.045-z-(-h-.032+.026));
 }
}
let h=.41,plane=6.2+.045+h,lip=6.2+.045;
console.log('opening: lowest clearance over mat',min,'flat sheet / both lip heights',plane,lip);
if(min<.2||plane-lip<.40)throw Error('geometry check');
