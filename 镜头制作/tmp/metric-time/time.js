(()=>{
 const build=window.drawNext,frame=document.createElement('canvas');frame.width=1920;frame.height=1080;
 const ctx=frame.getContext('2d',{alpha:false});let plate;
 const sprites={};
 window.loadTime=async labels=>{
   await loadLabels(labels);
   await Promise.all(['cyl','cap1','cap2','newcyl','newcap'].map(async k=>{const im=new Image();im.src=labels[k];await im.decode();sprites[k]=im;}));
   plate=document.createElement('canvas');plate.width=1920;plate.height=1080;plate.getContext('2d').drawImage(build(542),0,0);
 };
 const ease=(a,b,k)=>{const u=Math.max(0,Math.min(1,(k-a)/(b-a)));return u*u*(3-2*u);};
 const mix=(a,b,p)=>a+(b-a)*p;
 function text(im,l,r,x,y,alpha=1){
   if(alpha<=0)return;
   ctx.save();ctx.globalAlpha=alpha;ctx.shadowColor='rgba(13,20,21,.96)';ctx.shadowBlur=5;ctx.drawImage(im,l,0,r-l,im.height,x,y,r-l,im.height);ctx.restore();
 }
 function equation(k,oldName,newName,from,to,cy,lag){
   const a=sprites[oldName],b=sprites[newName],p=ease(403+lag,477+lag,k),replace=ease(429+lag,464+lag,k),ins=ease(463+lag,515+lag,k);
   // Both sprites have the same baseline relative to their top edge.
   const x=mix(from,to,p),y=cy-a.height/2;
   if(!p){text(a,0,a.width,x,y);return;}
   // The equality sign and all spatial terms keep their shape as they move.
   text(a,0,83,x,y,1-replace);text(b,0,70,x,y,replace);
   text(a,88,126,x+mix(88,75,p),y);
   text(a,130,a.width,x+mix(130,337,p),y);
   if(ins>0)text(b,122,334,x+122,y-12*(1-ins),ins);
 }
 function clock(k){
   const appear=ease(24,74,k)*(1-ease(429,484,k));if(!appear)return;
   ctx.save();ctx.globalAlpha=appear;ctx.translate(1662,635);
   ctx.fillStyle='rgba(14,26,30,.86)';ctx.strokeStyle='#d8dfd9';ctx.lineWidth=3.4;
   ctx.beginPath();ctx.arc(0,0,114,0,2*Math.PI);ctx.fill();ctx.stroke();
   const point=(t,r)=>[r*Math.sin(t),-r*Math.cos(t)];
   const line=(a,b,color,width)=>{ctx.strokeStyle=color;ctx.lineWidth=width;ctx.lineCap='round';ctx.beginPath();ctx.moveTo(...a);ctx.lineTo(...b);ctx.stroke();};
   for(let j=0;j<60;j++){const t=j*Math.PI/30,big=j%5===0;line(point(t,big?89:100),point(t,106),big?'#e4e8dc':'#82958e',big?4:1.4);}
   const seconds=10*3600+9*60+4+k/60,turn=2*Math.PI;
   for(const [period,len,width,c,tail] of [[43200,48,8,'#ecede2',5],[3600,76,5.6,'#ecede2',7],[60,89,3.4,'#ffdc88',16]]){
     const t=turn*seconds/period;line(point(t,-tail),point(t,len),c,width);
   }
   ctx.beginPath();ctx.arc(0,0,5.5,0,turn);ctx.fillStyle='#ffdc88';ctx.fill();ctx.restore();
 }
 window.timeFrame=k=>{
   ctx.drawImage(plate,0,0);clock(k);
   equation(k,'cyl','newcyl',261-sprites.cyl.width/2,65,267,0);
   equation(k,'cap1','newcap',1450,1370,205,8);
   const p=ease(411,485,k),im=sprites.cap2;
   text(im,0,im.width,mix(1450,1370,p),262-im.height/2);
   return frame;
 };
})();

