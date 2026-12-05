const fs=require('fs'),path=require('path'),{c,P}=require('../tests/proper-runtime.cjs')();
const cfg=JSON.parse(fs.readFileSync(path.join(__dirname,'config.json'),'utf8'));
const {R,a,h}=cfg.geometry;
const mouths=[{center:[-4,0,0],basis:[[1,0,0],[0,1,0],[0,0,1]],velocity:[0,0,0]},
 {center:[4,0,0],basis:[[-1,0,0],[0,1,0],[0,0,-1]],velocity:[0,0,0]}];
const g=new c.PortalGeometry({R,a,h,mouths});P.setup(g);
let worst=0,count=0;
for(const s of [-.089,-.04,0,.027,.089])for(const theta of [-1.4,-.2,.8])for(const phi of [0,.7,2.9]){
 const b=a-h*Math.cos(s/h),bp=Math.sin(s/h),wp=Math.cos(s/h),r=R+b*Math.cos(theta),cb=Math.cos(theta),sb=Math.sin(theta),cp=Math.cos(phi),sp=Math.sin(phi);
 const J=[[bp*cb*cp,bp*cb*sp,bp*sb,wp],[-b*sb*cp,-b*sb*sp,b*cb,0],[-r*sp,r*cp,0,0]];
 const actual=P.metric(g,{chart:3,q:[s,theta,phi],pair:0},0).g;
 for(let i=0;i<3;i++)for(let j=0;j<3;j++)worst=Math.max(worst,Math.abs(J[i].reduce((v,x,k)=>v+x*J[j][k],0)-actual[i+1][j+1]));
 if(actual[0][0]!==-1||actual[0].slice(1).some(x=>x!==0))throw Error('Static lapse/shift mismatch');count++;
}
if(worst>1e-12)throw Error(`New metric mismatch ${worst}`);
console.log(JSON.stringify({status:'passed',samples:count,max_abs_error:worst,geometry:{R,a,h},reference:'proper-portal/core.js via current portal_realtime_v3_3.html runtime'}));
