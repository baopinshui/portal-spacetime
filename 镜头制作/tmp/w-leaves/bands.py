from pathlib import Path
d=Path('tmp/w-leaves');p=d/'desk.html';s=p.read_text('utf8')
a=s.index('  for(const upper of [true,false]){',s.index("range('cutSheet'"))
s=s[:a]+'''  // Split the existing throat without gaps. At the middle cut keep the two original charts.
  for(let band=0;band<3;band++)for(const upper of [true,false]){
    const low=Math.max(band/3,upper?0:.5),high=Math.min((band+1)/3,upper?.5:1);
    if(high<=low)continue;
    range('wSlice'+band+(upper?'U':'L'),()=>{
      const breaks=[0,R,R+Math.PI,3*R+Math.PI,3*R+2*Math.PI,g.perimeter].map(x=>x/g.perimeter);
      for(let i=0;i<5;i++)quads(i%2===1?80:2,Math.ceil(56*(high-low)),(u,v)=>{
        const turn=C.mix(breaks[i],breaks[i+1],u),t=C.mix(low,high,v);
        const cs=Math.cos(Math.PI*t),sn=Math.sin(Math.PI*t),{p,n}=g.rim(turn,1-h*sn);
        return [p[0],p[1],h*cs,-n[0]*sn,-n[1]*sn,cs,turn,t];
      });
    });
  }
'''+s[a:]
s=s.replace('uniform float sliceLift;', 'uniform float sliceLift,sliceStation,sliceTurn;')
a=s.index('    float t=kind==1?');b=s.index('    world=slicePivot+',a)
s=s[:a]+'''    float station=kind==1?(leaf>0.?0.:1.):sliceStation;
    vec3 p=world-slicePivot;
    float depthOffset=.5*stock.y*profileSize.y*(1.-cos(3.14159265359*station));
    if(kind==2){
      mat2 sweep=mat2(cos(sliceTurn),sin(sliceTurn),-sin(sliceTurn),cos(sliceTurn));
      p.z+=depthOffset;
      p.xz=sweep*p.xz;N.xz=sweep*N.xz;
      p.z-=depthOffset;
    }
    mat2 yaw=mat2(slicePose.x,slicePose.y,-slicePose.y,slicePose.x);
    p.xy=yaw*p.xy;N.xy=yaw*N.xy;
    p.z+=depthOffset*slicePose.w;
'''+s[b:]
a=s.index('  if(kind==2&&sliceMode>=2)');b=s.index('  if(kind==5)',a)
s=s[:a]+s[b:]
s=s.replace('slicePivot sliceTravel slicePose sliceLift profileSize','slicePivot sliceTravel slicePose sliceLift sliceTurn sliceStation profileSize').replace('gl.uniform1f(U.sliceLift,slice.lift);','gl.uniform1f(U.sliceLift,slice.lift);gl.uniform1f(U.sliceTurn,slice.turn);')
a=s.index('      if(!isolated)drawStock();')
s=s[:a]+'''      if(slice){
        if(slice.mode!==4){gl.uniform1i(U.selectedStrip,0);gl.uniform1i(U.kind,1);gl.drawArrays(gl.TRIANGLES,...ranges.cutSheet);}
        if(slice.mode!==3){
          gl.uniform1i(U.kind,2);gl.uniform1i(U.selectedStrip,0);
          for(let band=0;band<3;band++){
            gl.uniform1f(U.sliceStation,(band+1)/4);
            for(const upper of [true,false]){
              const range=ranges['wSlice'+band+(upper?'U':'L')];if(!range)continue;
              gl.uniform1i(U.upperPart,upper?1:0);gl.drawArrays(gl.TRIANGLES,...range);
            }
          }
        }
        return;
      }
'''+s[a:]
s=s.replace('slice.lift,window.wProfile','slice.lift,slice.turn,window.wProfile')
p.write_text(s,'utf8')
p=d/'scene.js';s=p.read_text('utf8')
s=s.replace('handoff=ease(82,100,k),ghost=handoff*(1-ease(170,214,k))','ghost=1-ease(170,214,k)')
a=s.index('   const hingeFade=');b=s.index('   if(regrow>0)',a)
s=s[:a]+'''   const hingeFade=ease(2,29,k),marks=ease(92,111,k),sliceGlow=ease(288,315,k);
   const slice={pivot:mouth,travel:mul(line4,3.88*spacing),pose:[U[0],U[1],size,spacing],lift:.95*liftUp,turn:pi*turn};
   const bandOpacity=(1-.53*spacing)*ghost;
   function pass(mode,alpha,layer='normal'){
     if(alpha<=0)return;
     window.wSlices=mode?{...slice,mode}:null;window.showPaper=true;
     ctx.save();ctx.globalAlpha=alpha;ctx.drawImage(render(cam,layer),0,0);ctx.restore();
   }
   if(hingeFade<1){pass(0,1);pass(2,hingeFade);return composite;}
   if(paperOff<1){
     pass(2,1);pass(3,1-bandOpacity);
   }
   if(paperOff>0){
     window.wSlices=null;window.showPaper=false;
     ctx.save();ctx.globalAlpha=paperOff;ctx.drawImage(render(cam,'bare'),0,0);ctx.restore();
     pass(4,bandOpacity*paperOff,'subject');
   }
   window.wSlices=null;
'''+s[b:]
s=s.replace('gate(cam,c,null,turn,true,10,ghost*.80,ghost*.19,0)','gate(cam,c,null,turn,true,10,0,ghost*.18,0)')
p.write_text(s,'utf8')
