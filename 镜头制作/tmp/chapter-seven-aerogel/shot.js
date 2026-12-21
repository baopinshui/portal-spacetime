async function setupGel(shader, printed, count, pairFrame){
  const story={params:{R:2,a:1,h:.45},local:0,shot:{duration:54}};
  const geom=PortalPaperFilm.geometry(story.params),sc=Math.max(1,geom.X/3.6);
  const phi=Math.atan2(-1.13,.08),co=Math.cos(phi),si=Math.sin(phi);
  const wdir=([x,y,z])=>[co*x-si*y,si*x+co*y,z];
  const world=p=>{const [x,y,z]=wdir(p);return [sc*x,geom.Y+Math.PI*geom.h/2+sc*y,-geom.h-.032+sc*z];};
  const add=(a,b)=>a.map((x,i)=>x+b[i]),sub=(a,b)=>a.map((x,i)=>x-b[i]);
  const dot=(a,b)=>a.reduce((n,x,i)=>n+x*b[i],0),unit=a=>a.map(x=>x/Math.hypot(...a));
  const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
  const ease=(k,a,b)=>{const t=Math.max(0,Math.min(1,(k-a)/(b-a)));return t*t*t*(10+t*(-15+6*t));};
  const mix=(a,b,v)=>a+(b-a)*v;
  const sheet={x:.65,y:1,w:5.76,h:6.48,angle:-.026};
  const oldY=sheet.w*(400-263)/900;
  const initial=[sheet.x-Math.sin(sheet.angle)*oldY,sheet.y+Math.cos(sheet.angle)*oldY,.055];
  const cube=[.25,.05,.027],side=3.16;
  function camera(k, pair){
    const u=ease(k,11,78),tilt=(Math.PI/2-14*Math.PI/180)*u;
    const orbit=u*(-.16+.00097*(k-78));
    const right=[Math.cos(orbit),Math.sin(orbit),0];
    const offset=pair?.focusOffset ?? .48;
    const center=add(cube,[offset*right[0],offset*right[1],pair?.focusHeight ?? side*.47]);
    const focus=initial.map((v,i)=>mix(v,center[i],u));
    const r=mix(5.22,pair?.distance ?? 10.48,u),s=Math.sin(tilt);
    const eye=add(focus,[r*s*Math.sin(orbit),-r*s*Math.cos(orbit),r*Math.cos(tilt)]);
    const front=unit(sub(focus,eye));
    // The right and up vectors stay well defined at a vertical viewing angle.
    const up=unit(cross(right,front));
    return {eye,focus,front,right,up,fov:mix(40,35.5,u)};
  }
  const W=1920,H=1080,cv=()=>{const a=document.createElement('canvas');a.width=W;a.height=H;return a;};
  const target=cv(),finish=cv(),ctx=finish.getContext('2d',{alpha:false});
  const gl=target.getContext('webgl2',{alpha:false,antialias:false,preserveDrawingBuffer:true});
  if(!gl)throw Error('WebGL2 required');
  const prog=gl.createProgram();
  function attach(type,source){
    const s=gl.createShader(type);gl.shaderSource(s,source);gl.compileShader(s);
    if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
    gl.attachShader(prog,s);
  }
  attach(gl.VERTEX_SHADER,'#version 300 es\nvoid main(){vec2 q=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(q*2.-1.,0.,1.);}');
  attach(gl.FRAGMENT_SHADER,shader);gl.linkProgram(prog);
  if(!gl.getProgramParameter(prog,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(prog));
  gl.useProgram(prog);gl.bindVertexArray(gl.createVertexArray());gl.viewport(0,0,W,H);
  function loc(n){return gl.getUniformLocation(prog,n);}
  const tex=[];
  for(const [i,n] of ['deskImage','paperImage','inkImage'].entries()){
    gl.activeTexture(gl.TEXTURE0+i);tex.push(gl.createTexture());gl.bindTexture(gl.TEXTURE_2D,tex[i]);
    for(const pname of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,pname,gl.LINEAR);
    for(const pname of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,pname,gl.CLAMP_TO_EDGE);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([0,0,0,0]));
    gl.uniform1i(loc(n),i);
  }
  gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL,true);
  function upload(i,im){
    gl.activeTexture(gl.TEXTURE0+i);gl.bindTexture(gl.TEXTURE_2D,tex[i]);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,im);
  }
  if(printed){const ink=new Image();ink.src=printed;await ink.decode();upload(2,ink);}
  if(pairFrame){
    const assets=window.pairAssets;
    const maps=assets.rockSide?['slime','rockSide','rockTop','rockBottom']:['slime','glass'];
    for(const [index,name] of maps.entries()){
      const unit=index+3;
      const im=new Image();im.src=assets[name];await im.decode();
      gl.activeTexture(gl.TEXTURE0+unit);tex[unit]=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex[unit]);
      for(const axis of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])gl.texParameteri(gl.TEXTURE_2D,axis,gl.CLAMP_TO_EDGE);
      for(const filter of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])gl.texParameteri(gl.TEXTURE_2D,filter,gl.NEAREST);
      gl.uniform1i(loc(name+'Map'),unit);upload(unit,im);
    }
    gl.uniform3fv(loc('innerMin'),assets.innerMin);gl.uniform3fv(loc('innerMax'),assets.innerMax);
  }
  const u1=(n,x)=>gl.uniform1f(loc(n),x),u3=(n,a)=>gl.uniform3fv(loc(n),a);
  window.showPaper=false;window.blockScale=0;
  function baseTexture(c,paper){
    window.diagramSheet=paper?sheet:null;window.blockState=paper?[[0,0,0]]:[];
    window.filmCamera={eye:world(c.eye),target:world(c.focus),up:wdir(c.up),fov:c.fov};
    upload(paper?1:0,PortalPaperRender.frame(W,H,story));
  }
  function label(text,x,y,alpha){
    ctx.save();ctx.globalAlpha=alpha;ctx.textAlign='left';ctx.textBaseline='middle';
    ctx.lineJoin='round';ctx.lineWidth=4;ctx.strokeStyle='rgba(17,37,42,.87)';ctx.fillStyle='#fffaf1';
    ctx.font='italic 55px "Cambria Math",Cambria,serif';
    ctx.strokeText(text,x,y);ctx.fillText(text,x,y);const gap=ctx.measureText(text).width+6;
    ctx.font='47px "Cambria Math",Cambria,serif';ctx.strokeText('↓',x+gap,y);ctx.fillText('↓',x+gap,y);ctx.restore();
  }
  window.gelFrame=k=>{
    const pair=pairFrame?.(k);
    const c=camera(k,pair),paper=1-ease(k,1,31),show=ease(k,66,85);
    const gel=ease(k,139,232),time=Math.max(0,(k-90)/60);
    // Step response of a damped elastic mode after the modulus drops.
    const w=10.8,d=3.15,decay=Math.exp(-d*time);
    const sag=.098*(1-decay*(Math.cos(w*time)+(d/w)*Math.sin(w*time)));
    const sway=.043*decay*(1-Math.cos(w*time))*Math.sin(7*time+.3);
    const bulge=.28*sag,angle=.48;
    baseTexture(c,false);
    if(paper>0)baseTexture(c,true);
    u3('eye',c.eye);u3('forward',c.front);u3('up',c.up);u3('rightDir',c.right);
    u1('lens',Math.tan(c.fov*Math.PI/360));u1('paper',paper);u1('showBody',show);u1('gel',gel);
    const originalExtent=[side*(1+bulge),side*(1+bulge*.85),side*(1-sag)];
    u3('base',cube);u3('extent',pair?originalExtent.map(v=>mix(v,pair.side,pair.reshape)):originalExtent);
    u1('sway',sway);u1('azimuth',angle);u1('modelScale',side/1.57);
    if(pair){
      u3('leftBase',add(cube,pair.left));u3('rightBase',add(cube,pair.right));
      u1('materialMix',pair.material);
      u1('leftTurn',pair.leftTurn);
    }
    gl.drawArrays(gl.TRIANGLES,0,3);
    ctx.drawImage(target,0,0);
    const f=H/(2*Math.tan(c.fov*Math.PI/360));let bound=0;
    for(const a of [-.5,.5])for(const b of [-.5,.5])for(const z of [0,side*(1-sag)]){
      const lx=side*(1+bulge)*a+sway*z,ly=side*(1+.85*bulge)*b;
      const delta=sub(add(cube,[lx*Math.cos(angle)-ly*Math.sin(angle),lx*Math.sin(angle)+ly*Math.cos(angle),z]),c.eye);
      bound=Math.max(bound,W/2+f*dot(delta,c.right)/dot(delta,c.front));
    }
    const dx=sub(add(cube,[0,0,side*.58]),c.eye);
    const x=bound+42,y=H/2-f*dot(dx,c.up)/dot(dx,c.front);
    const labelOpacity=pair?.labels ?? 1;
    label('E',x,y-38,labelOpacity*ease(k,90,106));label('ρ',x,y+30,labelOpacity*ease(k,139,159));
    if(gl.getError()!==gl.NO_ERROR)throw Error('WebGL error on frame '+k);
    return finish.toDataURL('image/jpeg',.981).split(',')[1];
  };
  if(window.setupDeskWave)window.setupDeskWave({gl,loc,u1,u3,target,finish,ctx,baseTexture,camera,add,sub,dot,unit,cross});
}
