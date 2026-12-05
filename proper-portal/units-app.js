let lightTransition=null,unitsEpoch=0,unitsFrameToken='',unitsLoading=false;
const lightC=()=>settings.lightSpeed||1;
function unitsLocked(){return !!elasticState?.dataset;}
function assertLightSpeed(c){PortalUnits.valid(c);if(unitsLocked()&&c!==elasticState.dataset.meta.c)throw Error('数值结果场景的光速已锁定，不能修改');}
function syncUnitsUI(){if(!$('lightSpeed'))return;const lock=unitsLocked();$('lightSpeed').value=lightC();for(const id of ['lightSpeed','lightOne','lightSI'])$(id).disabled=lock;$('lightLock').textContent=lock?'数值结果：光速锁定为计算值':'切换保持有量纲快度 w = c atanh(v/c)，长度为米、时间为秒';}
function changeLightSpeed(c,smooth=true){assertLightSpeed(c);if(c===lightC())return;const snap=getState();ProperPortal.setup(geometry);lightTransition={from:lightC(),to:c,snapshot:snap,geometry,start:performance.now(),duration:smooth?850:0};if(!smooth)advanceLightSpeed(performance.now());}
function advanceLightSpeed(now){if(!lightTransition)return;const tr=lightTransition,x=tr.duration?Math.min(1,(now-tr.start)/tr.duration):1,u=x*x*(3-2*x),c=x===1?tr.to:Math.exp(Math.log(tr.from)*(1-u)+Math.log(tr.to)*u);try{const scene=PortalUnits.rescale(tr.snapshot,c,tr.geometry);setScene(scene);if(x===1)lightTransition=null;}catch(e){lightTransition=null;toast(e.message);}syncUnitsUI();}
function installUnitsControls(){const section=document.createElement('div');section.className='section';section.innerHTML='<h2>光速 / m·s⁻¹</h2><input id="lightSpeed" type="number" min="0" max="1000000000000" step="any" value="1" style="width:100%"><div class="buttonRow"><button id="lightOne">c = 1</button><button id="lightSI">c = 299792458</button></div><div id="lightLock" class="hint"></div>';$('quickView').after(section);$('lightSpeed').onchange=()=>{try{changeLightSpeed($('lightSpeed').valueAsNumber);}catch(e){toast(e.message);syncUnitsUI();}};$('lightOne').onclick=()=>changeLightSpeed(1);$('lightSI').onclick=()=>changeLightSpeed(299792458);syncUnitsUI();}
function unitsSceneBegin(data){const c=data.settings?.lightSpeed??1;assertLightSpeed(c);settings.lightSpeed=c;if(data.mouths)data={...data,mouths:data.mouths.map(m=>({...m,unitC:c}))};return data;}
function unitsUniforms(){if(elasticState.dataset){const geom=elasticGeometry(),b=geom.speed/lightC(),g=1/Math.sqrt(1-b*b);uniform('uElasticOrbit','uniform4fv',[g,b*b*g*g/(g+1),g*b,g*geom.omega]);uniform('uElasticGeometry','uniform4fv',[geom.radius,geom.exitX,geom.entryX,+(geom.motion==='roll')]);}uniform('uInvC','uniform1f',1/lightC());uniform('uEpochSeconds','uniform1f',unitsEpoch/lightC());}
function unitsPrepareFrame(){if(lightC()===1&&!elasticState?.dataset){unitsEpoch=0;return;}unitsEpoch=camera.coordinateTime;unitsFrameToken='';}
function unitsMouths(){const T=unitsEpoch;return geometry.mouths.map(m=>{const v=m.velocity||[0,0,0],g=PortalMotion.gamma(v),gm1=v.reduce((s,x)=>s+x*x,0)*g*g/(g+1);return {...m,center:m.center.map((x,j)=>x+v[j]*T),clock:(m.clock||0)-T*gm1/g};});}
function unitsMouthBounds(tr){
 const R=params.R,a=params.a,r=R+a,v=tr.loop?[0,...tr.drift]:[0,0,0,0],lo=Array(4).fill(Infinity),hi=Array(4).fill(-Infinity),A=(tr.maxAccel??Math.max(...tr.keys.map(k=>Math.hypot(...k.a)))),W=Math.max(...tr.keys.map(k=>Math.hypot(...k.w)));
 // Rounded-disk support, rather than a sphere twice the mouth's size. The
 // derivative bounds cover the frame and centre between trajectory samples.
 const pads=v.map((vv,j)=>{const speed=Math.max(...tr.samples.map(s=>Math.abs(s.F[0][j]-vv*s.F[0][0]))),space=Math.sqrt(Math.abs(j===0?-1:1-vv*vv)+speed*speed),boost=A*space*Math.exp(A*tr.dt);return tr.dt*(speed+boost*(r+tr.dt)+W*r*space*Math.exp((A+W)*tr.dt));});
 for(const s of tr.samples)for(let j=0;j<4;j++){const e=s.F.slice(1).map(f=>f[j]-v[j]*f[0]),extent=R*Math.hypot(e[0],e[1])+a*Math.hypot(...e)+pads[j]+2.e-5*r,c=s.z[j]-v[j]*s.z[0];lo[j]=Math.min(lo[j],c-extent);hi[j]=Math.max(hi[j],c+extent);}
 if(tr.loop){lo[0]=-1e30;hi[0]=1e30;}return {lo,hi};
}
function unitsMarkerBounds(s){
 const info=ProperPortal.setup(geometry),tr=info.tracks[s.attachedMouth],key=[s.attachedMouth,...s.attachedPosition,...s.size].join(':'),cache=info.markerBounds||(info.markerBounds=new Map());let box=cache.get(key);
 if(!box){
  const offset=s.attachedPosition,half=s.size.map(x=>x*1.8),r=Math.hypot(...offset)+Math.hypot(...half),v=tr.loop?[0,...tr.drift]:[0,0,0,0],lo=Array(4).fill(Infinity),hi=Array(4).fill(-Infinity),A=(tr.maxAccel??Math.max(...tr.keys.map(k=>Math.hypot(...k.a)))),W=Math.max(...tr.keys.map(k=>Math.hypot(...k.w)));
  const pads=v.map((vv,j)=>{const speed=Math.max(...tr.samples.map(p=>Math.abs(p.F[0][j]-vv*p.F[0][0]))),space=Math.sqrt(Math.abs(j===0?-1:1-vv*vv)+speed*speed);return tr.dt*(speed+A*space*Math.exp(A*tr.dt)*(r+tr.dt)+W*r*space*Math.exp((A+W)*tr.dt))+2.e-5*Math.max(1,r);});
  for(const p of tr.samples)for(let j=0;j<4;j++){const e=p.F.slice(1).map(f=>f[j]-v[j]*f[0]),c=p.z[j]-v[j]*p.z[0]+e.reduce((sum,x,k)=>sum+x*offset[k],0),extent=e.reduce((sum,x,k)=>sum+Math.abs(x)*half[k],0)+pads[j];lo[j]=Math.min(lo[j],c-extent);hi[j]=Math.max(hi[j],c+extent);}
  if(tr.loop){lo[0]=-1e30;hi[0]=1e30;}box={lo,hi};cache.set(key,box);
 }
 const shift=j=>j===0?-unitsEpoch:tr.loop?tr.drift[j-1]*unitsEpoch:0;
 return [box.lo.map((x,j)=>x+shift(j)),box.hi.map((x,j)=>x+shift(j))];
}
function syncUnitsProperTexture(){const info=ProperPortal.setup(geometry);if(!unitsEpoch&&!elasticState?.dataset&&lightC()===1){syncProperTexture();return;}if(!info.active)return;
 // The clock-drift trajectory is independent of the current epoch. Upload it
 // once, then move only the small ranges/bounds uniforms as the camera clock runs.
 if(!info.unitsRaw){
  syncProperTexture();const src=info.packed,data=src.data.slice(),clockDrift=new Float32Array(16),mouthLow=new Float32Array(64),mouthHigh=new Float32Array(64);let row=0;
  info.tracks.forEach((tr,i)=>{if(!tr.active)return;clockDrift[i]=tr.cycleDelta[0]-tr.period;const box=unitsMouthBounds(tr);mouthLow.set(box.lo,4*i);mouthHigh.set(box.hi,4*i);
   for(const s of tr.samples){data[80*row]=s.z[0]-s.t;const U=s.F[0];data.set([U.slice(1).reduce((v,x)=>v+x*x,0)/(U[0]+1),...U.slice(1)],80*row+60);row++;}
  });
  info.unitsRaw={ranges:src.ranges,low:src.low,high:src.high,mouthLow,mouthHigh};
  info.packed={...src,data,ranges:src.ranges.slice(),low:src.low.slice(),high:src.high.slice(),mouthLow:mouthLow.slice(),mouthHigh:mouthHigh.slice(),clockDrift};
  gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,info.texture);gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,20,src.rows,gl.RGBA,gl.FLOAT,data);
 }
 if(info.unitsKey!==unitsEpoch){const src=info.unitsRaw,p=info.packed;
  info.tracks.forEach((tr,i)=>{if(!tr.active)return;p.ranges[4*i+2]=tr.start-unitsEpoch;for(let j=0;j<4;j++){const at=4*i+j,shift=j===0?-unitsEpoch:tr.loop?tr.drift[j-1]*unitsEpoch:0;p.low[at]=src.low[at]+shift;p.high[at]=src.high[at]+shift;p.mouthLow[at]=src.mouthLow[at]+shift;p.mouthHigh[at]=src.mouthHigh[at]+shift;}});info.unitsKey=unitsEpoch;
 }
 syncProperTexture();uniform('uClockDrift[0]','uniform1fv',info.packed.clockDrift);uniform('uProperMouthLower[0]','uniform4fv',info.packed.mouthLow);uniform('uProperMouthUpper[0]','uniform4fv',info.packed.mouthHigh);
}
function unitsSegment(s,T,c){
 // Periodic segments describe one closed orbit, not an unbounded straight
 // line. Reduce the epoch by whole cycles before shifting the event/planes;
 // carry the discarded cycles only in the material frame and clock reading.
 if(s.period>0){const cycle=Math.floor(T/s.period),phase=T-cycle*s.period;
  return {...s,O:[s.O[0]-phase,...s.O.slice(1)],E:PortalGluing.repeatFrame(s.E,s.periodRotation,cycle),unitReading:cycle*s.properPeriod/c,clipPlanes:(s.clipPlanes||[]).map(p=>({...p,c:p.c+p.n[0]*phase}))};
 }
 const dt=(T-s.O[0])/s.U[0];return {...s,O:[0,...s.O.slice(1).map((x,j)=>x+s.U[j+1]*dt)],clock:0,unitReading:(s.clock+dt)/c,properMin:s.properMin-dt,properMax:s.properMax-dt,clipPlanes:(s.clipPlanes||[]).map(p=>({...p,c:p.c+p.n[0]*T}))};
}
function packUnitsScene(){if(lightC()===1&&!elasticState?.dataset)return;const T=unitsEpoch,key=T+':'+bodySegments.length+':'+lightC();if(objectTextureData.unitsKey===key)return;const original=bodySegments;
 try{bodySegments=original.map(s=>unitsSegment(s,T,lightC()));packScene();objectTextureData.unitsKey=key;}finally{bodySegments=original;}}
function unitsShader(source){let s=source;const put=(a,b)=>{if(s.includes(a))s=s.replaceAll(a,b);};
 put('uniform sampler2D uProperTable;','uniform highp sampler2D uProperTable;');
 put('precision highp float;','precision highp float;\nuniform float uInvC,uEpochSeconds;');
 put('nearestReading=reading+objectReadingOffset;','nearestReading=(reading+objectReadingOffset)*uInvC+obj(row,12).w;');
 if(s.includes('struct PM{')){
  put('struct PM{','uniform float uClockDrift[16];\nstruct PM{');
  // Column 15 stores (gamma-1, gamma*beta), computed in host double precision
  // as |gamma*beta|^2/(gamma+1). Interpolate the small time drift directly;
  // retain column 1's full four-velocity for frames and Newton derivatives.
  const event='(pmHerm(pmTex(row,0),pmTex(row+1,0),pmTex(row,15),pmTex(row+1,15),info.w,x)+vec4(t,0.,0.,0.))';
  put('pmHerm(pmTex(row,0),pmTex(row+1,0),pmTex(row,1),pmTex(row+1,1),info.w,x)',event);
  put('pmHerm(pmTex(row,0),pmTex(row+1,0),p,q,info.w,x)',event);
  put('+cycle*uProperCycle[m]','+cycle*vec4(uClockDrift[m],uProperCycle[m].yzw)');
  put('pmTex(row,0)+(t-info.z-float(row-first)*info.w)*P.F[0]','(pmTex(row,0)+(t-info.z-float(row-first)*info.w)*pmTex(row,15)+vec4(t,0.,0.,0.))');
  put('pmTex(row,0)+(t-info.z-float(row-int(info.x))*info.w)*U','(pmTex(row,0)+(t-info.z-float(row-int(info.x))*info.w)*pmTex(row,15)+vec4(t,0.,0.,0.))');
  put('info.z+(X.x-pmTex(int(info.x),0).x)*(info.y-1.)*info.w/uProperCycle[m].x','(X.x-pmTex(int(info.x),0).x+info.z*uClockDrift[m]/((info.y-1.)*info.w))/(1.+uClockDrift[m]/((info.y-1.)*info.w))');
 }
 return s;
}
function variantKind(kind){return kind+(lightC()!==1||elasticState?.dataset?'Units':(['finite','thin'].includes(kind)?'Native':''))+(elasticState?.dataset&&['finite','resolve','mapFinite'].includes(kind)?'Solid':'');}
function variantVertex(kind){let src=$('mapFiniteVertexShader').textContent;if(kind.includes('Units'))src=unitsShader(src);return kind.includes('Solid')?elasticMap(elasticOrbit(src)):src;}
function variantSource(kind){const base=kind.replace('Units','').replace('Solid','').replace('Native','');let src=base==='inertial'||base==='analytic'?$('inertialFragmentShader').textContent:$(base==='finite'?'fragmentShader':base+'FragmentShader').textContent;if(base==='analytic')src=analyticShaderSource(src);if(kind.includes('Units'))src=unitsShader(src);if(kind.includes('Solid'))src=base==='mapFinite'?elasticMap(elasticOrbit(src)):elasticShader(elasticOrbit(src));return src.trim();}
function ensureUnitsInertial(){if(lightC()===1||ProperPortal.setup(geometry).active)return true;for(const kind of ['inertialUnits','analyticUnits'])if(!ensureProperKind(kind))return false;return true;}
