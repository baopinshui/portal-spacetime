   const rgb=[[239,68,85],[132,201,63],[62,143,255]];
   const col=(j,k=1)=>'rgb('+rgb[j].map(v=>Math.min(255,Math.round(v*k))).join(',')+')';
   const unitAxes=[[1,0,0],[0,1,0],[0,0,1]];
   const twist=spin;
   const view=unit([.62,-.71,.44]),hor=unit(cross(view,Z)),ver=cross(hor,view);
   function gp(v){const p=rot(v,twist);return [X+dot(p,hor),Y-dot(p,ver),dot(p,view)];}
   function path(points,fill,stroke,width=1){
      g.beginPath();points.forEach((p,k)=>k?g.lineTo(p[0],p[1]):g.moveTo(p[0],p[1]));
      if(fill){g.closePath();g.fillStyle=fill;g.fill();}
      if(stroke){g.strokeStyle=stroke;g.lineWidth=width;g.stroke();}
   }
   g.save();g.globalAlpha=legend;g.lineJoin='round';g.lineCap='round';
   if(selected===1){
      g.beginPath();g.arc(X,Y,73,0,tau);g.strokeStyle='#dcdde0';g.lineWidth=2;g.stroke();
      const arcs=[];
      for(let j=0;j<3;j++){
         const z=unitAxes[(j+1)%3],w=unitAxes[(j+2)%3];
         const pts=seq(97,0,tau).map(a=>gp(add(mul(z,65*Math.cos(a)),mul(w,65*Math.sin(a)))));
         for(let k=0;k<96;k++)arcs.push({p:pts.slice(k,k+2),j,depth:(pts[k][2]+pts[k+1][2])/2});
      }
      arcs.sort((a,b)=>a.depth-b.depth);
      for(const a of arcs){g.globalAlpha=legend*(a.depth<0?.36:1);path(a.p,null,col(a.j),a.depth<0?3:5.5);}
   }else{
      const axes=unitAxes.map((axis,j)=>({axis,j,end:gp(mul(axis,79))})).sort((a,b)=>a.end[2]-b.end[2]);
      for(const {axis,j,end} of axes){
         const base=gp(mul(axis,54));path([[X,Y],base],null,'rgba(18,20,24,.75)',7);path([[X,Y],base],null,col(j),4.8);
         const v=unitAxes[(j+1)%3],w=unitAxes[(j+2)%3];
         const rim=seq(17,0,tau).map(a=>gp(add(mul(axis,52),add(mul(v,8.6*Math.cos(a)),mul(w,8.6*Math.sin(a))))));
         const faces=rim.slice(0,-1).map((p,k)=>({p:[p,rim[k+1],end],z:(p[2]+rim[k+1][2])/2,b:.85+.2*Math.cos(k*tau/16-.8)})).sort((a,b)=>a.z-b.z);
         for(const face of faces)path(face.p,col(j,face.b),col(j,face.b),.5);
         if(selected===2){const tag=gp(mul(axis,95));g.font='italic bold 24px Georgia';g.textAlign='center';g.textBaseline='middle';g.lineWidth=3;g.strokeStyle='#24252a';g.strokeText('v',tag[0]+(j===2?11:0),tag[1]);g.fillStyle=col(j);g.fillText('v',tag[0]+(j===2?11:0),tag[1]);}
      }
      g.beginPath();g.arc(X,Y,8.5,0,tau);g.fillStyle='#46484b';g.fill();g.lineWidth=2;g.strokeStyle='#e7e8e9';g.stroke();
   }
   g.restore();
