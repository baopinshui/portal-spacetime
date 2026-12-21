async function setupPaper(field,style,derivation) {
  for(const row of Object.values(derivation)){
    const im=new Image();im.src=row.src;await im.decode();row.image=im;
  }
  const {add}=PortalStudioCore;
  const options={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
  const geo=PortalPaperFilm.geometry(options.params),scale=Math.max(1,geo.X/3.6);
  const theta=Math.atan2(-1.13,.08),cs=Math.cos(theta),sn=Math.sin(theta);
  const world=([x,y,z])=>[scale*(x*cs-y*sn),geo.Y+Math.PI*geo.h/2+scale*(x*sn+y*cs),-geo.h-.032+z*scale];
  const sheet={x:.65,y:1,w:5.76,h:6.48,angle:-.026};
  const pw=900,ph=pw*sheet.h/sheet.w;
  const toDesk=(x,y)=>{
    const dx=sheet.w*(x-600)/pw,dy=sheet.h*(400-y)/ph,c=Math.cos(sheet.angle),s=Math.sin(sheet.angle);
    return [sheet.x+c*dx-s*dy,sheet.y+s*dx+c*dy,.055];
  };
  const width=1920,height=1080,canvas=document.createElement('canvas'),bg=document.createElement('canvas');
  canvas.width=bg.width=width;canvas.height=bg.height=height;
  const ctx=canvas.getContext('2d',{alpha:false}),back=bg.getContext('2d',{alpha:false});
  window.diagramSheet=sheet;window.showPaper=false;window.blockScale=0;window.blockState=[];
  const {line,head}=style(ctx);
  const blue='#16779d',gold='#ae6a0b',ink='#202d31',velocity='#125c7a';
  function ease(k,a,b){const t=Math.max(0,Math.min(1,(k-a)/(b-a)));return t*t*t*(10+t*(-15+6*t));}
  const lerp=(a,b,p)=>a+(b-a)*p;
  let lastCamera='';
  function camera(k){
    const z=ease(k,222,408),cy=lerp(400,263,z),target=toDesk(600,cy);
    const elev=lerp(10.84,5.22,z);
    window.filmCamera={eye:world(add(target,[0,0,elev])),target:world(target),up:[-sn,cs,0],fov:40};
    const key=z.toFixed(8);
    if(lastCamera!==key){back.drawImage(PortalPaperRender.frame(width,height,options),0,0);lastCamera=key;}
    ctx.setTransform(1,0,0,1,0,0);ctx.drawImage(bg,0,0);
    const zoom=540/(elev*Math.tan(Math.PI/9)),a=toDesk(0,0);
    const c=Math.cos(sheet.angle),s=Math.sin(sheet.angle),h=zoom*sheet.w/pw;
    ctx.setTransform(h*c,-h*s,h*s,h*c,960+(a[0]-target[0])*zoom,540-(a[1]-target[1])*zoom);
  }
  const faceA=310,faceB=540,pixelScale=366/field.width;
  function outline(points) {
    const p=new Path2D();p.moveTo(...points[0]);
    for(const xy of points.slice(1))p.lineTo(...xy);
    p.closePath();return p;
  }
  function clipMaterial(points,zcut,outside) {
    const clipped=[];
    for(let j=0;j<points.length;j++){
      const a=points[j],b=points[(j+1)%points.length],da=a[1]-zcut(a[0]),db=b[1]-zcut(b[0]);
      if((da>=0)===outside)clipped.push(a);
      if(da*db<0){const t=da/(da-db);clipped.push([lerp(a[0],b[0],t),lerp(a[1],b[1],t)]);}
    }
    return clipped;
  }
  function dust(k){
    const theta=field.angles[k],cs=Math.cos(theta),sn=Math.sin(theta);
    const D=field.D,h=field.width/2,rest=[[-h,-h],[h,-h],[h,h],[-h,h]];
    const cut=x=>-Math.tan(theta)*(D+x);
    function project([X,Z],exit){
      const cross=-Math.atan2(Z,D+X);
      const x=exit?Math.hypot(D+X,Z)-D:cs*(D+X)-sn*Z-D;
      const normal=exit?D*(theta-cross):-(sn*(D+X)+cs*Z);
      return [600-x*pixelScale,exit?faceA-pixelScale*normal:faceB+pixelScale*normal];
    }
    return [true,false].map(exit=>{
      const hull=clipMaterial(rest,cut,exit),border=[];
      for(let i=0;i<hull.length;i++){
        const a=hull[i],b=hull[(i+1)%hull.length];
        for(let j=0;j<8;j++)border.push(project([lerp(a[0],b[0],j/8),lerp(a[1],b[1],j/8)],exit));
      }
      return outline(border);
    });
  }
  function lattice(upper,angle){
    ctx.save();const left=260,right=940,top=upper?52:faceB+14,bottom=upper?faceA-12:770;
    ctx.beginPath();ctx.rect(left,top,right-left,bottom-top);ctx.clip();
    ctx.translate(600,upper?185:647);ctx.rotate(angle);
    ctx.globalAlpha=.27;
    for(let x=-400;x<=400;x+=142)line([x,-320],[x,320],ink,2);
    for(let y=-300;y<=300;y+=91)line([-540,y],[540,y],ink,2);
    ctx.restore();
  }
  function vector(a,b,color,width=3.7){
    const dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy);
    if(length<1)return;
    const d=[dx/length,dy/length],h=Math.min(11,.52*length);
    line(a,[b[0]-d[0]*h*.7,b[1]-d[1]*h*.7],color,Math.min(width,.21*length));
    head(b,d,color,h,h*.46);
  }
  function rotation(theta){
    const cx=865,cy=201,r=75,from=.13,to=-.81+theta;
    ctx.beginPath();ctx.arc(cx,cy,r,from,to,true);ctx.strokeStyle=gold;ctx.lineWidth=4.6;ctx.stroke();
    head([cx+r*Math.cos(to),cy+r*Math.sin(to)],[Math.sin(to),-Math.cos(to)],gold,14,6.5);
  }
  function write(text,x,y,font){
    ctx.font=font;ctx.textBaseline='middle';ctx.textAlign='left';ctx.lineJoin='round';
    ctx.lineWidth=3;ctx.strokeStyle='#fcf6e6';ctx.strokeText(text,x,y);
    ctx.fillStyle=ink;ctx.fillText(text,x,y);
  }
  function speedSymbol(x,y){
    write('Δv',x,y,'italic 29px "Cambria Math",Cambria,serif');
  }
  function profile(k){
    const appear=ease(k,246,311);
    if(!appear)return;
    const rows=field.rows[k];
    const velScale=1070;
    const tips=rows.map(node=>[600-pixelScale*node.x,faceA-velScale*node.change*appear]);
    ctx.save();ctx.globalAlpha=appear;
    ctx.beginPath();ctx.moveTo(...tips[0]);
    for(const tip of tips.slice(1))ctx.lineTo(...tip);
    ctx.lineCap='round';ctx.lineJoin='round';ctx.strokeStyle=velocity;ctx.lineWidth=2.35;ctx.stroke();
    for(let i=0;i<rows.length;i++)vector([tips[i][0],faceA],tips[i],velocity);
    const tagged=tips[8];
    speedSymbol(tagged[0]-21,Math.min(faceA,tagged[1])-24);
    ctx.restore();
  }
  function paperDerivation(k){
    if(k<478)return;
    const drawRow=(name,y,start)=>{
      const alpha=ease(k,start,start+23);
      if(!alpha)return;
      const row=derivation[name],scale=.277;
      const w=row.width*scale,h=row.height*scale;
      ctx.globalAlpha=alpha;ctx.drawImage(row.image,600-w/2,y-h/2,w,h);
    };
    ctx.save();
    drawRow('radii',398,478);
    drawRow('energy',433,520);
    drawRow('jump',473,578);
    ctx.restore();
  }
  window.tidalPaperFrame=k=>{
    camera(k);
    const shapes=dust(k);
    ctx.save();
    const mask=new Path2D();mask.rect(120,-130,960,1070);
    for(const p of shapes)mask.addPath(p);
    ctx.clip(mask,'evenodd');lattice(true,-.17-field.angles[k]);lattice(false,0);ctx.restore();
    // The earlier paper diagrams use an unfilled ink contour on the actual paper.
    for(const p of shapes){
      ctx.lineJoin='round';ctx.strokeStyle=ink;ctx.lineWidth=3.6;ctx.stroke(p);
    }
    line([296,faceA],[904,faceA],blue,8.5);
    line([296,faceB],[904,faceB],gold,8.5);
    rotation(field.angles[k]);
    const inAlpha=ease(k,77,145);
    if(inAlpha){ctx.save();ctx.globalAlpha=inAlpha;vector([829,faceB+86],[829,faceB+31],'#854d06',4);ctx.restore();}
    profile(k);
    paperDerivation(k);
    ctx.setTransform(1,0,0,1,0,0);
    return canvas.toDataURL('image/jpeg',.982).split(',')[1];
  };
}
