from pathlib import Path
d=Path('tmp/overhead-desk')
def read(n,base='cone-development'):return (d.parent/base/n).read_text('utf-8-sig')
def write(n,s):(d/n).write_text(s,'utf-8')
s=read('desk.html').replace('uniform float pageFlip;', 'uniform float pageFlip,deskDrop;').replace('world=pivot+flipVec(world-pivot);','world=pivot+flipVec(world-pivot);world.z-=deskDrop;')
s=s.replace('float throatWidth,nearCut;', 'float throatWidth,nearCut,opening;').replace('uniform vec2 cageState;uniform int sliceMode;', 'uniform float boundLaps;uniform vec2 cageState;uniform int sliceMode;')
s=s.replace('bool upper=unscaledPaper.z', '''// Peel back the upper half only over the demonstrated chart.
  if(opening>0. && (kind==1||kind==2)){
    float radial=length(vec2(max(abs(unscaledPaper.x)-stock.x,0.),unscaledPaper.y));
    float ceiling=mix(-stock.y-.12,.16,opening);
    if(radial < (stock.y+1.6)*opening && unscaledPaper.z-paperLift-.045 < ceiling)discard;
  }
  bool upper=unscaledPaper.z''')
s=s.replace("const names='pageFlip","const names='deskDrop opening boundLaps pageFlip").replace('gl.uniform1f(U.pageFlip,','gl.uniform1f(U.deskDrop,window.deskDrop||0);gl.uniform1f(U.opening,window.opening||0);gl.uniform1f(U.boundLaps,window.boundLaps||0);gl.uniform1f(U.pageFlip,').replace('shadowKey=[next,','shadowKey=[next,window.opening,window.deskDrop,')
write('desk.html',s)
s=read('desk.js').replace('  for(let j=0;j<3;j++){','  if(data.showMarker!==false)for(let j=0;j<3;j++){').replace('for(const q of inside)mark(q,true);','if(data.showMarker!==false)for(const q of inside)mark(q,true);')
s=s.replace('accent && window.eyeOnPaper','(accent || data.faceObserver) && window.eyeOnPaper').replace('ribbon(run,.014*(1-.77*quiet),ink);','ribbon(run,data.lineWidth||.014*(1-.77*quiet),data.ink||ink);').replace('of [1.05+(i%3)*.17,2.55+(i%3)*.16,4.6]', 'of (data.faceObserver?[]:[1.05+(i%3)*.17,2.55+(i%3)*.16,4.6])')
write('desk.js',s)
s=read('patch.js').replace('const center=world(tip), W=1920','const W=1920')
s=s.replace("ctx.save();ctx.fillStyle='rgb(17,22,25)';ctx.globalAlpha=isolate;ctx.fillRect(0,0,W,H);ctx.globalAlpha=1;","ctx.save();")
s=s.replace('return world(v3.map((x,i)=>x+tip[i]));','''const take=smooth(n,67,124);
      const flat=rotate(v3,[1,0,0],-Math.atan2(c,k)*unroll);
      const m=1+8.8*take;
      return world([tip[0]-4.55*take+m*flat[0],tip[1]+m*flat[1],tip[2]+1.25*take+m*flat[2]]);''')
s=s[:s.index('    const cb=')]+'''    const basis=[rt,up,back],target=cam.target,range=Math.hypot(...sub(cam.eye,cam.target));
'''+s[s.index('    const focal='):]
s=s.replace('project(center)','project(surface(0,0))').replace('vec3(.82,.91,.88),line*.28','vec3(.41,.37,.30),line*.19')
s=s.replace('other?[.41,.47,.50]:Math.abs(g)<=pi/2?[.37,.61,.59]:[.31,.55,.55]', 'other?[.58,.74,.90]:Math.abs(g)<=pi/2?[.98,.96,.89]:g<0?[.65,.81,.98]:[.99,.78,.52]')
s=s.replace('[.8,.88,.80]','[.49,.41,.32]').replace('[.97,.67,.32]','[.67,.44,.18]').replace('[.14,.25,.25]','[.40,.18,.025]').replace('[1.,.985,.89]','[1.,.61,.09]').replace('[.98,.96,.82]','[1.,.61,.09]').replace('[.82,.86,.75]','[.78,.42,.20]')
write('patch.js',s)
s=read('orbit.js').replace('frames=252','frames=742').replace('const inWorld=p=>spinWorld(world(p),Math.PI);','let drop=0;const inWorld=p=>{const q=spinWorld(world(p),Math.PI);q[2]-=drop;return q;};')
s=s.replace('const patch=coneDemonstration(tip,inWorld,tipA,tipH);','const topWorld=p=>inWorld([p[0],p[1],-p[2]]);const patch=coneDemonstration(tip,topWorld,tipA,tipH);')
bound=read('orbit.js','bound-fractal')
helper=bound[bound.index(' const norm='):bound.index(' function param')]
s=s.replace('  let seedRays;',helper+'''
  const hFinal=2.28,pi=Math.PI,period=4*R+2*pi*(hFinal-tipA);
  setParameters({R,a:tipA,h:hFinal},false);
  const closed=geometry.advance({chart:1,pair:0,q:[0,0,0]},[1,0,0],period);
  if(!closed.ok||closed.state.chart!==1||Math.hypot(...closed.state.q)>3e-5)throw Error('orbit is not closed');
  function circuit(f,r){
    let ds=((f%1+1)%1)*(4*R+2*pi*r);
    if(ds<2*R)return [-R+ds,-r,0,0,-1,0];ds-=2*R;
    if(ds<pi*r){const b=pi/2-ds/r;return [R-r*Math.cos(b),-r*Math.sin(b),0,-Math.cos(b),-Math.sin(b),0];}ds-=pi*r;
    if(ds<2*R)return [R-ds,r,0,0,1,0];ds-=2*R;
    const b=-pi/2+ds/r;return [-R+r*Math.cos(b),-r*Math.sin(b),0,Math.cos(b),-Math.sin(b),0];
  }
  let seedRays;''')
s=s.replace('const nextA=tipA*ease((n-13)/56),nextH=tipH;', 'const b=n-252, nextA=tipA*ease((n-13)/56),nextH=mix(tipH,hFinal,ease((b-40)/53));')
s=s.replace('left=Math.round(960*(1-expand))','left=Math.round(960*(1-expand+ease((b-203)/62)))').replace('if(left){\n      PortalStudioCore','if(left && b<0){\n      PortalStudioCore')
s=s[:s.index('    const move=ease')]+r'''
    const split=ease((b-203)/62), follow=ease(n/72), take=ease((n-67)/57)*(1-ease((b-3)/45));
    drop=4.7*follow;
    const oldEye=inWorld(seedEye),oldAim=inWorld(seedAim),localAim=[-1.45-4.75*take,0,-(.43+1.15*take)];
    const settle=ease((b-9)/67);localAim[0]*=1-settle;
    const target=blend3(oldAim,inWorld(localAim),follow);
    const d0=oldEye.map((v,i)=>v-oldAim[i]),r0=Math.hypot(...d0),az0=Math.atan2(d0[1],d0[0]),el0=Math.asin(d0[2]/r0);
    const az=mix(az0,-1.23,follow),el=mix(el0,1.10+.14*settle,follow);
    const range=mix(r0,12.6-4.4*take+.7*settle,follow);
    const eye=target.map((v,i)=>v+range*[Math.cos(el)*Math.cos(az),Math.cos(el)*Math.sin(az),Math.sin(el)][i]);
    desk.followCamera={eye,target,fov:mix(62,43,follow)};
    desk.pageFlip=pi;desk.deskDrop=drop;desk.opening=ease((b-31)/63);desk.nearCut=-10/.6;
    const eyePaper=spinWorld([eye[0],eye[1],eye[2]+drop],pi);desk.eyeOnPaper=[(1-eyePaper[0])/scale,(16.36-eyePaper[1])/scale,(eyePaper[2]-midZ)/scale];
    desk.activeSide=0;desk.markOpacity=1-ease(n/28);desk.quiet=0;desk.filmWidth=1920-left;
    desk.flowTime=(3580+759+541+n)/60;desk.pointOpacity=0;
    let data={R,a,h,rays:[],receiver:[0,0,0,0,0,1],showMarker:false};
    if(n<29){if(!seedRays)seedRays=trace(actual,97,n);seedRays.a=a;seedRays.h=h;data=seedRays;}
    if(b>=92){
      const lap=Math.max(0,b-92)/116,first=Math.max(0,lap-1),line=[];
      const count=Math.max(1,Math.ceil((lap-first)*520));
      for(let j=0;j<=count;j++){
        const f=mix(first,lap,j/count),p=circuit(.082+f,h-a);
        line.push([...p,f*period,1,0]);
      }
      if(lap>0)data.rays=[line];
      data.faceObserver=true;data.ink=[1,.49,.035];data.lineWidth=.043;
      desk.point=circuit(.082+lap,h-a);desk.pointOpacity=ease((b-92)/10);desk.markOpacity=1;
    }
    const zoom=ease((b-221)/255),yaw=mix(3.065,2.94,zoom),pitch=mix(-.16,-.32,zoom);
    if(b>0&&left){
      renderView({chart:1,pair:0,q:[1.38,0,.72*hFinal]},yaw,pitch,Math.exp(mix(Math.log(78),Math.log(13),zoom)),350+b/60,960,1080);
      ctx.drawImage(canvas,Math.floor((960-left)/2),0,left,1080,0,0,left,1080);
    }
    desk.setRayGeometry(data);
    ctx.drawImage(desk.paintDiameter(desk.flowTime),left,0);
    if(left){ctx.fillStyle='#f5f5f0';ctx.fillRect(left-2,0,4,1080);}
    if(n>66 && b<49)patch(ctx,b<0?n:225-159*ease((b-3)/45),desk.followCamera);
    if(b>=245){ctx.save();ctx.globalAlpha=ease((b-245)/25);ctx.font='italic 35px Cambria Math';ctx.textAlign='center';ctx.lineWidth=4;ctx.strokeStyle='#263334';ctx.fillStyle='#fff5df';const title='h = 2.28 m  >  R = 2 m';ctx.strokeText(title,left+(1920-left)/2,95);ctx.fillText(title,left+(1920-left)/2,95);ctx.restore();}
    window.frameDiagnostics={n,left,a,h,closure:Math.hypot(...closed.state.q)};
    return output.toDataURL('image/jpeg',.972).split(',')[1];
  };
  return {R,frames};
};
'''
write('orbit.js',s)
s=read('render.cjs').replace('[0,28,48,68,87,108,129,149,170,192,215,234,251]','[0,25,50,75,100,128,152,182,221,251,275,314,368,405,454,540,670,741]')
write('render.cjs',s)

