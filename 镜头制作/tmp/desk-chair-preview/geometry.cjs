const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const read=f=>fs.readFileSync(f,'utf8');
const old=read(__dirname+'/original-desk.txt'),updated=read('剪辑/场景模板/绿板桌面/desk.html');
function load(src){
 const ctx=vm.createContext({});
 for(const k of ['studio/core','embedding/desk']){
 const a='<script data-source="'+k+'.js">',start=src.indexOf(a)+a.length;
 vm.runInContext(src.slice(start,src.indexOf('</script>',start)),ctx);
 }
 return ctx.PortalDesk;
}
const before=load(old),after=load(updated);
const sc=[1,1.125,3.5];
for(const scale of sc){
const g={X:scale*3.6,Y:2.32,h:.45},a=before.build(g),b=after.build(g);
const [start,count]=b.casters,finish=a.casters[0]+b.count-a.count;
assert.deepEqual(Array.from(a.data.slice(a.casters[0]*12)),Array.from(b.data.slice(finish*12)));
for(let j=0;j<start*12;j++){
 if(a.data[j]!==b.data[j])assert(j%12===11&&a.data[j]===11&&b.data[j]===31);
}
assert.equal(JSON.stringify(a.contacts),JSON.stringify(b.contacts));
const c=.08/Math.hypot(.08,1.13),s=-1.13/Math.hypot(.08,1.13);
const points=[],feet=[[-3.7,-5.15],[3.7,-5.15],[-3.29,-11.55],[3.29,-11.55]],touch=[0,0,0,0];
let ground=Infinity,ceil=-Infinity,gap=Infinity,area=Infinity,normalError=0,inverted=0;
for(let j=start;j<finish;j++){
 const v=b.data.slice(j*12,j*12+12);assert(v.every(Number.isFinite));
 const [u,w,z]=[v[0]/scale,(v[1]-g.Y-.5*Math.PI*g.h)/scale,v[2]/scale],x=c*u+s*w,y=c*w-s*u;
 ground=Math.min(ground,z);ceil=Math.max(ceil,z);
 if(z>-.33)gap=Math.min(gap,-6.05-y);
 if(z< -8.83999){const index=feet.findIndex(([X,Y])=>Math.hypot(x-X,y-Y)<.24);assert(index>=0);touch[index]++}
 const n=v.slice(3,6);normalError=Math.max(normalError,Math.abs(Math.hypot(...n)-1));
 points.push(v);
 if(points.length===3){
 const [p,q,r]=points,v1=[0,1,2].map(i=>q[i]-p[i]),v2=[0,1,2].map(i=>r[i]-p[i]);
 const cross=[0,1,2].map(i=>v1[(i+1)%3]*v2[(i+2)%3]-v1[(i+2)%3]*v2[(i+1)%3]);
 area=Math.min(area,Math.hypot(...cross)/2);
 if([0,1,2].reduce((t,i)=>t+cross[i]*(p[3+i]+q[3+i]+r[3+i]),0)<=0)inverted++;
 points.length=0;
 }
}
console.log({scale,triangles:(finish-start)/3,total:b.count/3,ground,ceil,gap,touch,minArea:area,normalError,inverted});
assert(Math.abs(ground+8.84)<1e-5&&touch.every(n=>n>0)&&gap>0&&normalError<1e-5&&area>1e-9&&inverted===0);
}
