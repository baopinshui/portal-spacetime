 if(k<82){
   const radius=182+1250*smooth(6,80,k);
   g.save();g.fillStyle='black';g.beginPath();g.rect(0,0,1920,1080);g.arc(640,540,radius,0,tau);g.fill('evenodd');
   g.globalAlpha=1-smooth(0,25,k);g.fillRect(0,0,1920,1080);
   g.globalAlpha=1-smooth(4,57,k);g.strokeStyle='#e1e8e5';g.lineWidth=2;g.beginPath();g.arc(640,540,radius,0,tau);g.stroke();
   g.globalAlpha=1-smooth(0,30,k);g.globalCompositeOperation='screen';g.drawImage(card,960,0,960,1080,960,0,960,1080);g.restore();return out;
 }
 if(wave>0 && morph<1){
   const time=(k-177)/60;
   for(const side of [0,1]){
     const sample=(u,v)=>{
       const x=(u-1+side)*4.35-.38,y=.8+2.33*v,z=1.96+.47*Math.sin(1.08*x-.61*time+.51*v)+.33*Math.cos(1.85*v+.48*x+.5*time);
       const a=pi*v+.30*(u-.5)*(1-morph);return mix([x,y,z],point(side,1.27*Math.cos(a),0,1.27*Math.sin(a)),morph);
     };
     for(const u of seq(13,0,1))poly(seq(53,-1,1).map(v=>sample(u,v)),'#fff4cd',1.9,wave*(1-.25*morph));
     for(const v of seq(15,-1,1))poly(seq(41,0,1).map(u=>sample(u,v)),'#d6fffa',1.65,wave*(1-.25*morph));
   }
 }
 if(k>=212 && k<470){const [x,y]=project([4.7,1.2,2.65]);g.save();g.globalAlpha=smooth(212,250,k)*(1-smooth(428,468,k));g.fillStyle='#ffda8d';g.font='bold 80px Georgia';g.fillText('?',x,y);g.restore();}
 if(!face && !grid)return out;
