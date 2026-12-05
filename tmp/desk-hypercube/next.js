window.drawNext = function(k){
 const start=2901, cubeAt=330, paperAt=582, length=834;
 const depart=smooth(35,315,k);
 const paper=smooth(paperAt+22,paperAt+103,k);
 const crane=smooth(paperAt+5,length-8,k);
 const az=orbitYaw((start+k)/60),alt=lerp(36,45,crane)*rad,dist=lerp(15.45,17.8,crane);
 const focus=mix(target,[0,0,-.08],crane);
 const eye=add(focus,mul([Math.cos(alt)*Math.sin(az),-Math.cos(alt)*Math.cos(az),Math.sin(alt)],dist));
 const forward=unit(sub(focus,eye)),right=unit(cross(forward,Z)),up=cross(right,forward),fl=540/Math.tan(18.5*rad);
 const project=p=>{const d=sub(p,eye),s=fl/dot(d,forward);return [960+s*dot(d,right),540-s*dot(d,up)];};
 function plate(visible,opacity){
   window.showPaper=visible;window.introCam={eye,target:focus};window.exitCut=null;
   window.castState=[[0,0,0,0],[0,0,0,0],[0,0,1,0]];
   g.save();g.globalAlpha=opacity;g.drawImage(portalEmbedding.renderFrame(0,1920,1080),0,0);g.restore();
 }
 window.showPaper=false;
 if(depart<1)window.drawProperties(start+k);
 if(depart>0 && paper<1)plate(false,depart);
 if(paper>0)plate(true,paper);
 const alpha=smooth(cubeAt,cubeAt+36,k)*(1-smooth(paperAt,paperAt+58,k));
 if(alpha<=0)return out;
 const extrude=smooth(cubeAt+68,cubeAt+174,k);
 const turning=smooth(cubeAt+26,paperAt+45,k),yaw=(15+12*turning)*rad;
 const center=[-.16,.96,2.36],size=1.27;
 const vertices=Array.from({length:16},(_,index)=>{
   const x=(index&1)?1:-1,y=(index&2)?1:-1,z=(index&4)?1:-1,w=((index&8)?1:-1)*extrude;
   // Perspective projection from the fourth axis. When w=0 the two cubes coincide.
   const angle=.22*extrude,xx=x*Math.cos(angle)+w*Math.sin(angle),ww=w*Math.cos(angle)-x*Math.sin(angle);
   return add(center,rot(mul([xx,y,z],size*3.35/(3.35-ww)),yaw));
 });
 const edges=[];
 for(let i=0;i<16;i++)for(let dim=0;dim<4;dim++){
   const bit=1<<dim;if(i&bit)continue;
   const outer=!!(i&8),bridge=dim===3;
   const opacity=outer?1:bridge?smooth(.02,.50,extrude):smooth(.09,.64,extrude);
   if(opacity<=0)continue;
   const j=i|bit,depth=dot(sub(mix(vertices[i],vertices[j],.5),center),unit(sub(eye,center)));
   edges.push({i,j,depth,opacity,bridge,outer});
 }
 edges.sort((a,b)=>a.depth-b.depth);
 function line(a,b,col,width,opacity){
   g.globalAlpha=opacity;g.strokeStyle=col;g.lineWidth=width;g.beginPath();g.moveTo(...project(a));g.lineTo(...project(b));g.stroke();
 }
 g.save();g.lineCap='round';g.lineJoin='round';
 const ground=p=>[p[0]+.28*(p[2]-.035),p[1]-.27*(p[2]-.035),.035];
 for(const e of edges)line(ground(vertices[e.i]),ground(vertices[e.j]),'#143e38',3.2,.16*alpha*e.opacity);
 for(const e of edges){
   const a=vertices[e.i],b=vertices[e.j],near=smooth(-2,2,e.depth);
   const brightness=alpha*e.opacity*lerp(.70,1,near);
   line(a,b,'#153e39',lerp(6.2,8.2,near),brightness*.80);
   line(a,b,e.bridge?'#ffb65c':e.outer?'#f5fffd':'#ffe69c',lerp(3.7,5.5,near),brightness);
 }
 for(let i=0;i<16;i++){
   const opacity=(i&8)?1:smooth(.09,.64,extrude);
   if(!opacity)continue;const [x,y]=project(vertices[i]);
   g.globalAlpha=alpha*opacity*.94;g.fillStyle=(i&8)?'#f5fffd':'#ffe6a3';
   g.beginPath();g.arc(x,y,3.35,0,tau);g.fill();
 }
 const question=alpha*smooth(cubeAt+137,cubeAt+194,k);
 if(question>0){
   const marker=add(center,add(mul(right,3.72),mul(Z,.37)));
   const [x,y]=project(marker);g.globalAlpha=question;g.font='bold 103px Georgia';
   g.textAlign='center';g.textBaseline='middle';g.lineWidth=4;g.strokeStyle='#31554b';g.strokeText('?',x,y);
   g.fillStyle='#ffda8d';g.fillText('?',x,y);
 }
 g.restore();return out;
};
