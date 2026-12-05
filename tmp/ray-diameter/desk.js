window.installDiameterDesk=function(data){
  const {rays,receiver,a,h,R}=data;
  const vec=(p,q)=>p.map((x,i)=>x-q[i]),unit=v=>{const m=Math.hypot(...v);return v.map(x=>x/m)},cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const vertices=[];
  function emit(p,delta,color,dist){
    const norm=p.slice(3,6);vertices.push(...p.slice(0,3).map((x,k)=>(x+delta[k]+norm[k]*.0015)/a+(k===2?.045:0)),...color,dist,0);
  }
  function ribbon(line,width,color){
    const make=(idx,sign)=>{const p=line[idx],q=line[Math.min(idx+1,line.length-1)],r=line[Math.max(0,idx-1)];
      const side=unit(cross(vec(q.slice(0,3),r.slice(0,3)),p.slice(3,6)));
      emit(p,side.map(v=>v*width*sign/2),color,p[6]);};
    for(let j=1;j<line.length;j++)for(const [k,s] of [[j-1,-1],[j-1,1],[j,1],[j-1,-1],[j,1],[j,-1]])make(k,s);
  }
  for(const line of rays)ribbon(line,.016,[.64,.32,.025]);
  for(const line of rays)ribbon(line,.010,[1,.72,.14]);
  for(const [i,line] of rays.entries()){
    for(const distance of [1.05+(i%3)*.17,2.55+(i%3)*.16,4.6]){
      const j=Math.round(distance/.025);if(j+1>=line.length)continue;
      const p=line[j],direct=unit(vec(line[j-1].slice(0,3),line[j+1].slice(0,3))),side=unit(cross(direct,p.slice(3,6)));
      for(const [x,y] of [[.083,0],[-.056,.040],[-.056,-.040]])emit(p,side.map((v,k)=>v*y+direct[k]*x),[.96,.52,.035],-99);
    }
  }
  const triangle=[[0,0],[-.22,.40],[.22,.40]];
  const inside=[[0,.082],[-.151,.362],[.151,.362]];
  for(let j=0;j<3;j++){
    const k=(j+1)%3;
    for(const q of [triangle[j],triangle[k],inside[k],triangle[j],inside[k],inside[j]])
      emit(receiver,[q[0],q[1],.009],[.047,.071,.078],-99);
  }
  const doc=portalEmbedding.document();doc.params={R,a,h};portalEmbedding.load(doc);
  window.showPaper=true;window.paperState={fold:1,cut:1,arc:1,sweep:1,ink:0,guide:0,lift:.20,softPaper:1,downward:true};
  const target=[0,(15+Math.PI*.4/2)/2+2.0,.15], dir=unit([.86,.36,1.78]),range=23.5;
  window.filmCamera={target,eye:target.map((v,i)=>v+dir[i]*range),fov:33};
  window.diameterVertices=new Float32Array(vertices);
  const display=document.createElement('canvas');display.width=960;display.height=1080;
  const ctx=display.getContext('2d');
  const down=dir.map(v=>-v),right=unit(cross(down,[0,0,1])),up=cross(right,down);
  const dot=(a,b)=>a.reduce((t,v,i)=>t+v*b[i],0);
  const project=(x,y,z)=>{
    const pivot=[0,15+Math.PI*.4/2,.045-.4];
    const world=[x/a,y/a,z/a+.045+.20].map((v,i)=>(v+pivot[i])*.5);
    const delta=vec(world,filmCamera.eye),f=540/Math.tan(filmCamera.fov*Math.PI/360)/dot(delta,down);
    return [480+dot(delta,right)*f,540-dot(delta,up)*f];
  };
  function label(text,point,offset){
    const [x,y]=project(...point),tx=x+offset[0],ty=y+offset[1];
    ctx.save();ctx.lineCap='round';ctx.lineJoin='round';ctx.beginPath();ctx.moveTo(x,y);ctx.lineTo(tx,ty);ctx.strokeStyle='#334047';ctx.lineWidth=3.5;ctx.stroke();ctx.lineWidth=1.5;ctx.strokeStyle='#fff5d5';ctx.stroke();
    ctx.beginPath();ctx.arc(x,y,3.3,0,Math.PI*2);ctx.fillStyle='#fff5d5';ctx.fill();ctx.strokeStyle='#334047';ctx.lineWidth=1.5;ctx.stroke();
    ctx.font='600 43px "Segoe UI",sans-serif';ctx.textAlign='center';ctx.textBaseline='middle';ctx.lineWidth=5;ctx.strokeText(text,tx,ty);ctx.fillStyle='#fff5d5';ctx.fillText(text,tx,ty);ctx.restore();
  }
  window.paintDiameter=t=>{
    window.diameterTime=t;ctx.drawImage(PortalPaperRender.frame(960,1080,{params:doc.params,local:0,shot:{duration:54}}),0,0);
    label('A',[-1.87,-a,-h],[-102,-81]);
    label('B',[1.32,2.75,h],[18,54]);
    return display;
  };
};
