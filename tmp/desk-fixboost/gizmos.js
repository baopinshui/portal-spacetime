 const legend=smooth(6525,6590,f)*(1-smooth(6930,6980,f));
 if(legend>.001){
   const pa=project(c[0]),pb=project(c[1]);
   const X=(pa[0]+pb[0])/2,Y=(pa[1]+pb[1])/2-12;
   const palette=['#ff534b','#9ee43c','#15b7ff'];
   const move=smooth(6590,6630,f)*(1-smooth(6670,6700,f));
   const turn=smooth(6665,6700,f)*(1-smooth(6750,6780,f));
   const boost=smooth(6745,6780,f)*(1-smooth(6900,6950,f));
   const slot=Math.max(97,Math.min(132,(pb[0]-pa[0])*.19));
   const dirs=[[-.76,.70],[.88,.54],[-.05,-1.05]];
   function arrow(x,y,dx,dy,col,w,head){
      const a=Math.atan2(dy,dx),ex=x+dx,ey=y+dy;
      g.strokeStyle=col;g.lineWidth=w;g.beginPath();g.moveTo(x,y);g.lineTo(ex,ey);g.moveTo(ex-head*Math.cos(a-.55),ey-head*Math.sin(a-.55));g.lineTo(ex,ey);g.lineTo(ex-head*Math.cos(a+.55),ey-head*Math.sin(a+.55));g.stroke();
   }
   g.save();g.lineCap='round';g.lineJoin='round';g.shadowColor='rgba(0,0,0,.98)';g.shadowBlur=5;
   for(let k=0;k<3;k++){
      const activity=[move,turn,boost][k],ox=X+(k-1)*slot+(k===2?-12*smooth(6760,6890,f):0),oy=Y;
      g.globalAlpha=legend*(.80+.20*activity);
      const size=32+5*activity;
      if(k!==1){
         dirs.forEach(([dx,dy],j)=>{
           arrow(ox,oy,size*dx,size*dy,palette[j],4.1,10);
           if(k===2){g.fillStyle=palette[j];g.font='italic 600 24px Georgia';g.fillText('v',ox+dx*(size+9)+(j===2?7:0),oy+dy*(size+5)+4);}
         });
      }else{
         // Three orthogonal rotation circles, in an oblique view of the triad.
         const twist=.42*orient+.75*turn;
         for(let j=0;j<3;j++){
           const pos=a=>{
             const v=[0,0,0];v[(j+1)%3]=Math.cos(a);v[(j+2)%3]=Math.sin(a);
             const [x,y,z]=rot(v,twist);
             return [ox+size*(.84*x-.55*y),oy+size*(.24*x+.42*y-.97*z)];
           };
           g.strokeStyle=palette[j];g.lineWidth=3.2;g.beginPath();seq(65,0,tau).forEach((a,i)=>{const p=pos(a);i?g.lineTo(...p):g.moveTo(...p)});g.stroke();
           const a=j*1.9+spin*3,p=pos(a),q=pos(a+.12);arrow(p[0],p[1],q[0]-p[0],q[1]-p[1],palette[j],3,8);
         }
      }
   }
   g.restore();
 }
