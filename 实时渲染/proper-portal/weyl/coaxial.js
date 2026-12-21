// Ordinary inertial scene in the same chart and units as passagePreset.
function coaxialScene(){
 const doc=passagePreset('weyl'),R=2,a=.04,y=-R-a-.62;
 doc.params={R,a,h:2*a/Math.PI};
 doc.mouths.forEach((m,i)=>{
  m.marker={color:i?'#ff923b':'#37ded7',side:.095,top:.18,radius:.061,label:[.125,.15,.045]};
 });
 doc.objects=[];
 function put(id,type,position,size,color,style=0){
  doc.objects.push({id,name:id,type,chart:0,position,size:Array.isArray(size)?size:[size,size,size],
   color:sceneMath.rgb(color),angles:[0,0,0],time:0,proper:0,velocity:[0,0,0],style});
 }
 put('地板','plane',[0,y,0],.54*R,'#ffffff');
 put('橙球','sphere',[-3.45,y+.94,4.5],.94,'#ff7627',1);
 put('蓝球','sphere',[3.72,y+1.10,5.8],1.10,'#308ede',1);
 put('立柱','box',[5.1,y+1.15,-2.45],[.45,1.15,.45],'#41cba4');
 put('紫球','sphere',[-3.6,y+1.15,-4.2],1.15,'#a471fa',1);
 put('远钟','clock',[.35,y+.28,5],.28,'#ffe28b');
 put('近钟','clock',[-3.15,y+.63,-.35],.63,'#9bf2ed');
 const views=[
  ['斜前方',[4.4,1.15,-5.6],[-.91,.12,-.06],79],
  ['沿轴看',[0,.08,-6.8],[-.88,.16,0],78],
  ['反面',[-4.4,1.1,5.6],[.86,.13,.1],79],
  ['侧面',[6.7,.65,-1.52],[0,.18,.58],80]
 ].map(([name,q,target,fov])=>({name,fov,camera:{state:{chart:0,q},forward:target.map((x,j)=>x-q[j]),up:[0,1,0]}}));
 // The t=0, z=1.5 m bookmark lies between the old cuts. In the current
 // development use the first image with z-ct <= a. Each crossing multiplies
 // z-ct by k exp(-eta), and transforms the observer's entire tetrad.
 const z=1.5,k=doc.mouths[1].weylScale,eta=Math.atanh(doc.mouths[1].velocity[2]);
 const n=Math.ceil(Math.log(z/a)/(eta-Math.log(k))),ruler=k**n,C=Math.cosh(n*eta),S=Math.sinh(n*eta);
 views.push({name:'口袋内 · t = 0',fov:105,time:z*ruler*S,camera:{
  state:{chart:0,q:[0,0,z*ruler*C],ruler},U:[C,0,0,S],E:[[0,1,0,0],[0,0,1,0],[-S,0,0,-C]]
 }});
 const tour={start:-16,end:24,track:1,zeroLabel:'定位到共面',views};
 doc.settings={...doc.settings,tour,rayMode:0};
 doc.camera={...doc.camera,...views[0].camera,speed:1.4,coordinateTime:tour.start};
 return doc;
}
