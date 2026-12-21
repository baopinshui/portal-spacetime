window.limitFrame=(()=>{
  const sprites=/* MATH_SPRITES */;
  const ready=Promise.all(Object.values(sprites).map(async s=>{
    s.image=new Image();s.image.src=s.src;await s.image.decode();
  }));
  const radians=Math.PI/180, height=1.13/(4.05/3.6)+.32;
  const distance=15.45*.87,pitch=26*radians,target=[-1.25,.42,1.22];
  const travel=t=>.64*t+1.51*1.8*(-Math.expm1(-t/1.8));
  const az0=-4+2.15*476/60-travel(296/60);
  function ease(k,a,b){
    const u=Math.min(1,Math.max(0,(k-a)/(b-a)));
    return u*u*u*(10+u*(-15+6*u));
  }
  const mix=(a,b,t)=>a+(b-a)*t;
  function stroke(ctx,points,color,width,edge){
    ctx.beginPath();ctx.moveTo(...points[0]);for(const p of points.slice(1))ctx.lineTo(...p);
    ctx.strokeStyle='#283536';ctx.lineWidth=width+edge;ctx.stroke();
    ctx.strokeStyle=color;ctx.lineWidth=width;ctx.stroke();
  }
  function glyph(ctx,key,x,y){
    const s=sprites[key];ctx.drawImage(s.image,x,y-s.ascent,s.width,s.height);
  }
  // The geodesic note uses 42 px Microsoft YaHei Bold and a 2.5 px black outline at 1080p.
  const overlayScale=1.28;
  function noteStyle(ctx){
    ctx.font='700 '+(42/overlayScale)+'px "Microsoft YaHei"';
    ctx.fillStyle='#fff';ctx.strokeStyle='#000';ctx.lineWidth=5/overlayScale;
    ctx.textBaseline='alphabetic';
  }
  function noteText(ctx,text,x,y){ctx.strokeText(text,x,y);ctx.fillText(text,x,y);}
  function legend(ctx,k,visibility){
    const removal=ease(k,495,543),collapse=ease(k,503,549);
    const lower=134,ap=1-removal;
    const widths=Object.fromEntries(Object.entries(sprites).map(([n,s])=>[n,s.width]));
    const gap=4,commaGap=9;
    const initial=widths.metric+10+widths.func+gap;
    const kept=initial+widths.pose+widths.comma+commaGap+widths.vel+widths.comma+commaGap+widths.spin+widths.comma+commaGap+widths.acc;
    const tail=widths.comma+commaGap+widths.history;
    const finalWidth=kept+gap+widths.close;
    const w=finalWidth+tail*(1-collapse),left=(1920-w)/2;
    const poseX=left+initial,velX=poseX+widths.pose+widths.comma+commaGap;
    const spinX=velX+widths.vel+widths.comma+commaGap;
    const accX=spinX+widths.spin+widths.comma+commaGap;
    const historyX=left+kept+widths.comma+commaGap;
    ctx.save();ctx.lineJoin='round';ctx.lineCap='round';
    ctx.globalAlpha=visibility;
    const depth=505,shade=ctx.createLinearGradient(0,0,0,depth);
    for(const [y,alpha] of [[0,.77],[196,.77],[270,.75],[314,.69],[343,.58],
                              [366,.43],[389,.27],[416,.14],[449,.052],[478,.013],[505,0]]){
      shade.addColorStop(y/depth,'rgba(4,8,10,'+alpha+')');
    }
    ctx.fillStyle=shade;ctx.fillRect(0,0,1920,depth);
    ctx.translate(960,5);ctx.scale(overlayScale,overlayScale);ctx.translate(-960,0);
    const suffixGap=10;
    const shift=.5*(suffixGap+widths.unknown)*ease(k,1219,1241);
    ctx.translate(-shift,0);
    ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
    ctx.save();ctx.shadowColor='rgba(10,18,18,.9)';ctx.shadowBlur=4;
    glyph(ctx,'metric',left,lower);glyph(ctx,'func',left+widths.metric+10,lower);
    for(const [s,x] of [['pose',poseX],['vel',velX],['spin',spinX],['acc',accX]])glyph(ctx,s,x,lower);
    glyph(ctx,'comma',poseX+widths.pose,lower);glyph(ctx,'comma',velX+widths.vel,lower);
    glyph(ctx,'comma',spinX+widths.spin,lower);
    glyph(ctx,'close',left+w-widths.close,lower);
    const question=ease(k,1224,1243);
    if(question){
      ctx.save();ctx.globalAlpha*=question;
      glyph(ctx,'unknown',left+w+suffixGap,lower);
      ctx.restore();
    }
    if(ap>0){
      ctx.globalAlpha*=ap;
      ctx.beginPath();ctx.rect(left+kept-1,lower-64,tail*(1-collapse)+2,90);ctx.clip();
      glyph(ctx,'comma',left+kept,lower);glyph(ctx,'history',historyX,lower);
    }
    ctx.restore();
    const labels=['位置和朝向','线速度','角速度','加速度','运动历史'];
    const palette=['#b4e174','#83d9d0','#e8bb72','#a6c9f7','#c5a9db'];
    const anchors=[poseX+widths.pose/2,velX+widths.vel/2,spinX+widths.spin/2,accX+widths.acc/2,historyX+widths.history/2];
    const places=[mix(630,700,collapse),mix(814,892,collapse),mix(971,1050,collapse),mix(1121,1202,collapse),1288];
    for(let i=0;i<labels.length;i++){
      const opacity=ease(k,215+4*i,239+4*i)*(i===4?ap:1);
      if(!opacity)continue;
      ctx.save();ctx.globalAlpha=visibility*opacity;
      const x=places[i],anchor=anchors[i],labelY=239;
      if(i===0)stroke(ctx,[[poseX+3,154],[poseX+widths.pose-3,154]],palette[i],2.3,1.4);
      stroke(ctx,[[anchor,154],[anchor,164],[x,198],[x,205]],palette[i],2.6,2);
      if(i!==0){ctx.beginPath();ctx.arc(anchor,154,3.3,0,2*Math.PI);ctx.fillStyle=palette[i];ctx.fill();}
      noteStyle(ctx);ctx.textAlign='center';noteText(ctx,labels[i],x,labelY);ctx.restore();
    }
    const cross=ease(k,432,450)*ap;
    if(cross){
      ctx.save();ctx.globalAlpha=visibility*cross;
      if(collapse){ctx.beginPath();ctx.rect(left+kept-1,lower-64,tail*(1-collapse)+2,90);ctx.clip();}
      const x=historyX-3,X=historyX+widths.history+3,y=lower-52,Y=lower+15;
      stroke(ctx,[[x,y],[X,Y]],'#fc655d',5,2);stroke(ctx,[[x,Y],[X,y]],'#fc655d',5,2);
      ctx.restore();
    }
    const hint=ease(k,446,474)*(1-ease(k,703,722));
    if(hint){
      ctx.save();ctx.globalAlpha=visibility*hint;ctx.textBaseline='alphabetic';ctx.textAlign='left';
      noteStyle(ctx);
      const first='* 观众可自行思考为何无需',space=7;
      const tw=ctx.measureText(first).width,total=tw+space+widths.omegaDot;
      ctx.setTransform(overlayScale,0,0,overlayScale,1357,733);
      const x=-total/2;
      noteText(ctx,first,x,0);glyph(ctx,'omegaDot',x+tw+space,0);ctx.restore();
    }
    ctx.restore();
  }
  const paperParams={R:2,a:1,h:.45},geom=PortalPaperFilm.geometry(paperParams);
  const deskScale=Math.max(1,geom.X/3.6),deskZ=-geom.h-.032,deskCy=geom.Y+Math.PI*geom.h/2;
  const orientation=Math.atan2(-1.13,.08),co=Math.cos(orientation),si=Math.sin(orientation);
  const toWorld=([x,y,z])=>[deskScale*(co*x-si*y),deskCy+deskScale*(si*x+co*y),deskZ+deskScale*z];
  const paperState={fold:1,cut:1,arc:1,sweep:1,lift:1.8,downward:true,softPaper:1,relief:.55,ink:0,guide:0};
  const sheetAim=[-si*deskCy/(2*deskScale),-co*deskCy/(2*deskScale),
    ((.045-geom.h+.045+paperState.lift)/2-deskZ)/deskScale];
  const paperOpts={params:paperParams,local:0,shot:{duration:54}};
  const output=document.createElement('canvas');output.width=1920;output.height=1080;
  const composite=output.getContext('2d',{alpha:false});
  const incomingYaw=k=>az0+travel((151+408+422+2591+730+k)/60)+43;
  // Integral of a cubic speed ramp followed by constant speed.
  function rampTravel(u,length){
    if(u>=length)return u-length/2;
    const t=Math.max(0,u/length);
    return length*t*t*t*(1-t/2);
  }
  function cameraAt(k){
    const u=Math.max(0,Math.min(1,(k-1458)/264)),s=ease(k,1458,1722);
    let yaw=incomingYaw(k);
    if(k>=1458){
      const up=.3,down=.35,area=1-(up+down)/2;
      const progress=(rampTravel(u,up)-rampTravel(Math.max(0,u-1+down),down))/area;
      // Use the next unwrapped front azimuth to preserve the incoming direction.
      const start=incomingYaw(1458);
      yaw=start+.64*(k-1458)/60+(360-start-.64*264/60)*progress;
    }
    const lampClearance=ease(k,1458,1533)*(1-ease(k,1575,1656));
    const az=yaw*radians,elev=mix(pitch,30*radians,s)+21*radians*lampClearance;
    const aimBlend=ease(k,1458,1563);
    const aim=target.map((v,i)=>mix(v,sheetAim[i],aimBlend));
    const eye=[aim[0]+distance*Math.cos(elev)*Math.sin(az),
      aim[1]-distance*Math.cos(elev)*Math.cos(az),aim[2]+distance*Math.sin(elev)];
    return {eye,aim};
  }
  return async k=>{
    await ready;
    const {eye,aim}=cameraAt(k),paper=ease(k,1465,1521);
    const t=Math.max(0,(k-14)/60);
    const shift=.74*(1-Math.cos(2*Math.PI*t/4.8));
    const turn=.99*(t+.55*Math.expm1(-t/.55));
    const centers=[[-3.36,1.34+shift,height],[.68,-.50,height]],yaw=[-.35,.26+2*Math.PI+turn];
    let plate;
    if(paper<1){
      window.paperState=null;
      plate=drawDeskDoors(centers,yaw,eye,aim,1-ease(k,1,46));
      const shown=ease(k,199,221);
      if(shown)legend(plate.getContext('2d'),k,shown);
    }
    if(paper>0){
      if(paper<1)composite.drawImage(plate,0,0);
      window.filmCamera={eye:toWorld(eye),target:toWorld(aim),fov:37};
      window.showPaper=true;window.paperCopies=[];window.exitCut=null;
      window.paperState=paperState;
      composite.globalAlpha=paper;composite.drawImage(PortalPaperRender.frame(1920,1080,paperOpts),0,0);
      composite.globalAlpha=1;plate=output;
    }
    return plate.toDataURL('image/jpeg',.975).split(',')[1];
  };
})();
