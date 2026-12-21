
// Weyl portal. Outside use inertial (ct,x,y,z); on the rim work in g0.
// S is a length per carried unit in this chart, not a material strain.
const wx={speed:.1,S:1,originSeconds:null,view:0,start:-16,end:24,staged:true,tag:true};
const wBeta=()=>wx.speed/lightC();
function wBoost(v,sign){
 const b=sign*wBeta(),g=1/Math.sqrt((1-b)*(1+b));
 return [g*(v[0]+b*v[3]),v[1],v[2],g*(v[3]+b*v[0])];
}
const wLocal=(v,m)=>m?vscale(wBoost(v,-1),2):v.slice();
const wWorld=(v,m)=>m?vscale(wBoost(v,1),.5):v.slice();
function weylState(){
 const t=camera.coordinateTime/lightC(),s=camera.state;
 const u=s.chart===3?.5*(1+s.q[0]/params.a):0;
 const gauge=2**(-u*u*u*(10+u*(-15+6*u)));
 // Keep the reference playback clock on the original static observer's
 // slice. Ray emission always uses the event time in the current chart.
 const referenceSeconds=wx.originSeconds===null?t:wx.originSeconds+camera.properTime/lightC();
 return {R:[params.R,params.R/2],a:[params.a,params.a/2],h:[params.h,params.h/2],
   referenceSeconds,referenceZ:wx.speed*referenceSeconds,
   velocityMps:wx.speed,beta:wBeta(),labSeconds:s.chart===0?t:null,chartSeconds:t,
   smallZ:s.chart===0?t*wx.speed:null,carriedScale:wx.S*gauge,chartScale:wx.S,view:wx.view,
   playback:wx.staged,markers:wx.tag};
}
function weylEvent(X,K,max){
 const R=params.R,a=params.a;
 let hit=null;
 function accept(d,m,type){if(d>0&&d<=max){max=d;hit={d,m,type};}}
 for(let m=0;m<2;m++){
  const [T,x,y,z]=wLocal(X,m),[l,u,v,w]=wLocal(K,m);
  const A=u*u+v*v,B=x*u+y*v,C=x*x+y*y-R*R;
  const near=Math.abs(C)<2e-12*R*R;
  const roots=near?(A?[-2*B/A]:[]):PortalMotion.quadratic(A,2*B,C);
  for(const d of roots){
   if(!(d>0&&d<=max))continue;
   const Z=z+w*d,t=T+l*d;
   if(Math.abs(Z)<=a){if(B+d*A>0)accept(d,m,3);}
   else if(Z>a&&(Z-t)*(Z+t)<=R*R)accept(d,m,1);
  }
  const c=(z-T)*(z+T)-R*R,b=z*w-T*l,e=(w-l)*(w+l);
  const caps=Math.abs(c)<2e-12*R*R?(e?[-2*b/e]:[]):PortalMotion.quadratic(e,2*b,c);
  for(const d of caps)if(d>0&&d<=max&&z+w*d>0&&(x+d*u)**2+(y+d*v)**2<R*R)accept(d,m,2);
  if(C>0||Math.abs(z)>=a){
   const h=PortalMotion.discHit([x,y,z],[u,v,w],R,a,max);
   if(h&&!h.face&&h.t>0)accept(h.t,m,4);
  }
 }
 return hit;
}
function weylWalk(st,time,k,distance,aux=[],S=1,stopAfter=Infinity){
 let state={chart:st.chart,q:st.q.slice(),pair:0},K=k.slice(),vectors=aux.map(x=>x.slice());
 let left=distance,transitions=0,iterations=0,maxEnergyError=0;
 const R=params.R,a=params.a,HP=Math.PI/2;
 const apply=op=>{K=op(K);vectors=vectors.map(op);};
 const spatial=op=>apply(w=>[w[0],...op(w.slice(1))]);
 const result=(ok,reason='')=>({state,time,k:K,vectors,S,travelled:distance-left,remaining:left,transitions,iterations,maxEnergyError,ok,reason});
 while(left>0&&transitions<stopAfter){
  if(++iterations>4096)return result(false,'单次相机推进预算用尽');
  if(state.chart===0){
   const X=[time,...state.q],hit=weylEvent(X,K,left*S);
   const E=vadd(X,vscale(K,hit?hit.d:left*S));
   if(!hit){time=E[0];state.q=E.slice(1);left=0;break;}
   left-=hit.d/S;transitions++;
   const {m,type}=hit,s=m?1:-1;
   const P=wLocal(E,m);
   if(m){apply(w=>wBoost(w,-1));S*=2;}
   if(type<3){
    const out=wWorld(P,1-m);
    if(!m){apply(w=>wBoost(w,1));S*=.5;}
    time=out[0];state.q=out.slice(1);continue;
   }
   const [t,x,y,z]=P,r=Math.hypot(x,y),c=x/r,f=y/r;
   const b=type===4?Math.atan2(s*z,r-R):-s*HP,cb=Math.cos(b),sb=Math.sin(b);
   state={pair:0,chart:3,q:[type===4?s*a:-s*z,b,Math.atan2(y,x)]};time=t;
   spatial(([u,v,w])=>{const j=c*u+f*v,l=c*v-f*u;
    return type===4?[s*cb*j+sb*w,-sb*j+s*cb*w,l]:[-s*w,s*j,l];});
  }else{
   const speed=norm(K.slice(1));
   if(!speed){time+=K[0]*S*left;left=0;break;}
   const r=geometry.advance(state,K.slice(1),speed*left*S,vectors.map(w=>w.slice(1)),{stopAtExit:true,stopAtInner:true});
   time+=r.travelled*K[0]/speed;left-=r.travelled/(speed*S);state=r.state;
   maxEnergyError=Math.max(maxEnergyError,r.maxEnergyError);
   K=[K[0],...vscale(r.dir,speed)];vectors=r.vectors.map((v,i)=>[vectors[i][0],...v]);
   if(!r.ok)return result(false,r.reason);
   if(!r.exitSide&&!r.innerSide){left=0;break;}
   transitions++;
   const s=r.exitSide||-r.innerSide,m=s>0?1:0,[sigma,b,phi]=state.q;
   const c=Math.cos(phi),f=Math.sin(phi),cb=Math.cos(b),sb=Math.sin(b);
   const rho=r.exitSide?R+a*cb:R,z=r.exitSide?s*a*sb:-s*sigma;
   const E=wWorld([time,rho*c,rho*f,z],m);
   spatial(([u,v,w])=>{const j=r.exitSide?s*cb*u-sb*v:s*v;
    return [j*c-w*f,j*f+w*c,r.exitSide?sb*u+s*cb*v:-s*u];});
   if(m){apply(w=>wBoost(w,1));S*=.5;}
   state={chart:0,pair:0,q:E.slice(1)};time=E[0];
  }
 }
 return result(true);
}
function weylAdvance(dt,input){
 const rate=settings.timeScale,c=lightC(),free=camera.mode==='free';
 const thrust=input.thrust||[0,0,0],power=norm(thrust);
 if(camera.frozen)return;
 if(free&&rate)wx.originSeconds=null;
 if(!free&&power&&wx.originSeconds===null)
  wx.originSeconds=(camera.coordinateTime-camera.properTime)/c;
 if(power||input.roll||free){wx.staged=false;wx.view=-1;}
 if(input.roll)camera.look(0,0,input.roll*dt*(rate||1));
 if(!rate&&(free||!power))return;
 let elapsed=dt*(rate||1);
 if(wx.staged&&!power&&!free){
  const end=Math.min(wx.end*c,camera.coordinateTime+elapsed*c);
  camera.properTime+=end-camera.coordinateTime;
  camera.coordinateTime=end;
  if(camera.coordinateTime>=wx.end*c){camera.coordinateTime=c*wx.end;changeTimeScale(0);wx.staged=false;}
  return;
 }
 const n=free?Math.ceil(elapsed/.02):1,h=elapsed/n;
 for(let j=0;j<n&&!camera.frozen;j++){
  const eta=free&&power&&!braking?.5*power*camera.acceleration*h/c:0,dir=eta?vscale(thrust,1/power):null;
  if(braking)brakeStep(h/2);
  if(eta)camera._boost(dir,eta);
  // Static navigation is relative to the carried rest frame. Pausing
  // removes the U component, not the coordinate-time components of E_i.
  const k=free?camera.U:camera.U.map((u,i)=>
    (rate?u:0)+thrust.reduce((sum,x,j)=>sum+x*camera.E[j][i],0)*camera.speed/c);
  const r=weylWalk(camera.state,camera.coordinateTime,k,c*h,[camera.U,...camera.E],wx.S);
  camera.state=r.state;camera.coordinateTime=r.time;wx.S=r.S;camera.transitions+=r.transitions;
  camera.lastAdvance=r;camera.U=r.vectors[0];camera.E=r.vectors.slice(1);if(rate)camera.properTime+=r.travelled;
  if(!r.ok||![r.time,r.S,...r.state.q,...r.k].every(Number.isFinite)){
   camera.lastError=r.reason||'相机超出可表示的数值范围';camera.frozen=true;toast(camera.lastError);return;
  }
  if(eta)camera._boost(dir,eta);
  if(braking)brakeStep(h/2);
  camera.orthonormalize();
 }
}
function weylObjects(){
 const R=params.R,a=params.a,y=-R-a-.62;
 const rows=[];
 function put(id,type,p,size,hex,style=0,m=0){
  rows.push({id,name:id,type,chart:0,position:p,size:Array.isArray(size)?size:[size,size,size],
   color:sceneMath.rgb(hex),angles:[0,0,0],time:0,proper:0,velocity:[0,0,m*wBeta()],style});
 }
 put('地板','plane',[0,y,0],.54*R,'#ffffff');
 put('橙球','sphere',[-3.45,y+.94,4.5],.94,'#ff7627',1);
 put('蓝球','sphere',[3.72,y+1.10,5.8],1.10,'#308ede',1);
 put('立柱','box',[5.1,y+1.15,-2.45],[.45,1.15,.45],'#41cba4');
 put('紫球','sphere',[-3.6,y+1.15,-4.2],1.15,'#a471fa',1);
 put('远钟','clock',[.35,y+.28,5],.28,'#ffe28b');
 put('近钟','clock',[-3.15,y+.63,-.35],.63,'#9bf2ed');
 for(let m=0;m<2;m++){
  const r=m?R/2:R,edge=m?(R+a)/2:R+a,tint=m?'#ff923b':'#37ded7';
  put(m?'B':'A','portalLabel',[0,edge+.18*r,0],[.125*r,.150*r,.045*r],tint,m,m);
  for(let sign of [-1,1])put('侧标'+m+'-'+sign,'sphere',[sign*(edge+.095*r),0,0],.061*r,tint,2,m);
 }
 sceneObjects=rows;bodySegments=rows.map(o=>({...o,...simpleSegment(o)}));packScene();
}
function weylDraw(p,loc,view){
 const old=locations;locations=loc;gl.useProgram(p);gl.bindVertexArray(vao);
 const f=(n,v)=>uniform(n,'uniform1f',v),i=(n,v)=>uniform(n,'uniform1i',v);
 const b=wBeta(),ray=PortalStudioCore.rayVisual(settings.rayMix);
 uniform('uResolution','uniform2fv',view?.size||[canvas.width,canvas.height]);
 uniform('uViewOrigin','uniform2fv',view?.origin||[0,0]);
 uniform('uParams','uniform3fv',[params.R,params.a,params.h]);
 i('uCamChart',camera.state.chart);f('uCamTime',camera.coordinateTime);
 uniform('uCamQ','uniform3fv',camera.state.q);uniform('uCamU','uniform4fv',camera.U);
 for(const [j,key] of ['Right','Up','Forward'].entries())uniform('uCam'+key,'uniform4fv',camera.E[j]);
 gl.uniformMatrix3fv(loc.uCamRest,false,camera._restDirections().flat());
 f('uTanHalfFov',Math.tan(settings.fov*Math.PI/360));f('uBeta',b);f('uGamma',1/Math.sqrt((1-b)*(1+b)));
 f('uLogRuler',Math.log2(wx.S));f('uInvC',1/lightC());i('uMarkers',wx.tag);
 f('uRayMix',ray.blend);f('uRadiometry',ray.radiometry);i('uBudget',settings.budget);f('uStep',settings.step);i('uDebug',settings.debug);
 f('uSceneScale',params.R);f('uFogDistance',settings.fogDistance);f('uExposure',settings.exposure);
 uniform('uBrightnessRange','uniform2fv',[settings.brightnessMin,settings.brightnessMax]);
 i('uDoppler',settings.doppler);i('uColorShift',settings.colorShift);
 syncObjectTexture();gl.drawArrays(gl.TRIANGLES,0,3);locations=old;
}

function weylDiagnostics(){
 const state=weylState();
 return {model:'Weyl',...state,affineTime:'ct',speedUnit:'m/s',units:'metres'};
}
function weylLightSpeed(c){
 if(!Number.isFinite(c)||c<=wx.speed||c>1e12)throw Error('请输入大于 0.1 且不超过 10¹² 的光速。');
 const f=c/lightC();camera.coordinateTime*=f;camera.properTime*=f;
 settings.lightSpeed=c;geometry.mouths[1].velocity[2]=wBeta();
 for(const m of geometry.mouths)m.unitC=c;
 weylObjects();syncUnitsUI();weylHUD();
}
function weylCamera(data){
 const src=data.state||data;
 if(![0,3].includes(src.chart)||!Array.isArray(src.q)||src.q.length!==3||!src.q.every(Number.isFinite))throw Error('需要外部或门框坐标。');
 const T=data.coordinateTime??camera.coordinateTime;
 if(!Number.isFinite(T)||!(data.chartScale===undefined||Number.isFinite(data.chartScale)&&data.chartScale>0))throw Error('无效的相机时刻或尺度。');
 if(src.chart===0){
  for(let m=0;m<2;m++){
   const [t,x,y,z]=wLocal([T,...src.q],m),dr=Math.hypot(x,y)-params.R;
   if(dr>0&&Math.hypot(dr,z)<params.a)throw Error('该事件已被门框替代。');
  }
 }else if(Math.abs(src.q[0])>params.a||Math.abs(src.q[1])>Math.PI/2)throw Error('门框坐标越界。');
 resetInput();camera.reset(src,data.forward,data.up);camera.coordinateTime=T;camera.properTime=data.properTime??0;
 wx.originSeconds=data.referenceSeconds==null?null:data.referenceSeconds-camera.properTime/lightC();
 wx.S=data.chartScale??1;wx.staged=false;wx.view=-1;
 if(data.mode)camera.mode=data.mode;
 if(data.U)camera.U=data.U.slice();
 if(data.E)camera.E=data.E.map(e=>e.slice());
 camera.orthonormalize();syncCameraUI();weylHUD();return getState();
}
function weylView(which,t=weylState().referenceSeconds){
 const poses=[
  [[4.4,1.15,-5.6],[-.91,.12,-.06],79],
  [[0,.08,-6.8],[-.88,.16,0],78],
  [[-4.4,1.1,5.6],[.86,.13,.1],79],
  [[6.7,.65,-1.52],[0,.18,.58],80],
  [[0,0,1.5],[0,0,0],105]
 ];
 const [q,target,angle]=poses[which];
 if(which===4){t=0;changeTimeScale(0);}
 resetInput();camera.mode='static';camera.reset({chart:0,pair:0,q:q.slice()},target.map((x,i)=>x-q[i]),[0,1,0]);
 wx.originSeconds=null;camera.coordinateTime=t*lightC();wx.S=1;wx.view=which;wx.staged=which!==4&&t<wx.end;
 settings.fov=angle;$('fov').value=angle;$('fovValue').textContent=angle+'°';
 syncCameraUI();weylHUD();
}
function weylSeek(t){
 if(!Number.isFinite(t))throw Error('无效时间');
 changeTimeScale(0);
 if(wx.view<0||wx.view===4||camera.state.chart!==0||camera.mode!=='static')weylView(0,t);
 wx.originSeconds=null;camera.coordinateTime=t*lightC();camera.properTime=0;wx.staged=t<wx.end;weylHUD();
}
function weylReplay(){weylView(wx.view>=0&&wx.view<4?wx.view:0,wx.start);changeTimeScale(1);}
function weylHUD(){
 if(!$('wTime'))return;
 const w=weylState(),t=w.referenceSeconds,freeze=paused||!settings.timeScale;
 $('wTime').textContent=(wx.originSeconds===null?'t ':'参考 t ')+t.toFixed(2)+' s';
 $('wZ').textContent=(w.referenceZ>0?'+':'')+w.referenceZ.toFixed(3)+' m';
 $('wSlider').value=t;
 $('hudChart').textContent=camera.frozen?'已冻结':camera.state.chart===0?'外部空间':'门框';
 $('hudPos').textContent=camera.state.q.map(x=>x.toFixed(2)).join('  ');
 $('hudVelocity').textContent='× '+Number(w.carriedScale.toPrecision(5));
 $('hudGamma').textContent='β = '+camera.beta.toFixed(5);
 $('hudFrame').textContent='τ '+(camera.properTime/lightC()).toFixed(2)+' s';
 $('hudTime').textContent=(camera.state.chart===3?'τ₀ ':'t′ ')+w.chartSeconds.toFixed(2)+' s';
 $('hudRes').textContent=canvas.width+' × '+canvas.height;
 $('hudFps').textContent=fpsSmooth>0?fpsSmooth.toFixed(0)+' fps':'— fps';
 $('liveText').textContent=(freeze?'暂停':'× '+settings.timeScale)+'   /   c = '+lightC()+' m/s';
 $('liveDot').style.background=freeze?'#ffb96b':'#78e4e2';
 $('btnPause').textContent=freeze?'继续':'暂停';
 for(const b of document.querySelectorAll('[data-wview]'))b.classList.toggle('active',+b.dataset.wview===wx.view);
}
function installModelLink(){
 const link=document.createElement('a');
 link.href=location.pathname+(weylMode?'?model=classic':'?model=weyl');
 link.style.cssText='display:block;text-align:center;margin-top:14px;color:var(--cyan);font-size:12px';
 link.textContent=weylMode?'打开常规 v3.3 场景':'打开 Weyl 缩放门';
 $('panel').append(link);
}
function installWeyl(){
 params={R:2,a:.04,h:.08/Math.PI};
 const basis=[[1,0,0],[0,1,0],[0,0,1]];
 geometry=new PortalGeometry({...params,mouths:[0,1].map(m=>({center:[0,0,0],basis,velocity:[0,0,m*wBeta()],clock:0,unitC:lightC(),radius:m?1:2}))});
 geometry.stepAngle=.015;camera.geometry=geometry;camera.speed=1.4;weylObjects();
 $('eyebrow').textContent='WEYL GEOMETRY  /  v3.3';
 $('title').textContent='缩放传送门';
 $('subtitle').textContent='小门 B 以 0.1 m/s 沿 +Z 穿入大门 A';
 const style=document.createElement('style');style.textContent=`
 #wPanel{padding-top:0;margin-top:0} #wPanel .wData{display:flex;justify-content:space-between;align-items:center;font:12px Consolas,monospace}
 #wPanel .doors{display:flex;align-items:center;justify-content:space-between;margin:0 0 9px;gap:8px;font-size:13px}
 #wPanel .doors span{flex:1;text-align:center;padding:6px 0;border-radius:5px;background:#78e4e216;color:#80efea}
 #wPanel .doors span+span{background:#ffb96b16;color:#ffbd74}
 #wPanel .hint{margin-top:6px;line-height:1.55}
 #wPanel button{font-size:12px} #wPanel output{color:var(--cyan)}
 #wPanel .ticks{position:relative;display:flex;justify-content:space-between;font-size:10px;color:var(--muted)}
 #wPanel h2{letter-spacing:.1em;margin-bottom:8px}
 #wSlider{margin-top:6px} #hudVelocity{color:var(--cyan)}
 #wView label{font-size:12px;color:#bdcdd6} #wView input{accent-color:var(--cyan);vertical-align:middle}
 #wPanel .wData span{color:#b5c4d2} #wPanel #wZ{color:#ffbb6b}
 #wPanel .go{background:#78e4e21a;color:var(--cyan);border-color:#78e4e25e}
 #panel select{min-width:0}
 @media(max-width:680px){#liveBadge{display:none}#subtitle{font-size:11px}#panel{top:85px}#hud{max-width:95%;bottom:60px}}
 `;document.head.append(style);
 const geom=$('pR').closest('.section');
 const block=document.createElement('div');block.id='wPanel';block.className='section';
 block.innerHTML=`<h2>门对 · 2 ∶ 1</h2>
 <div class="doors"><span>A　R = 2 m</span><span>B　R = 1 m</span></div>
 <div class="wData"><output id="wTime"></output><span>z<sub>B</sub> <output id="wZ"></output></span></div>
 <input type="range" id="wSlider" aria-label="外部时间（秒）" min="-16" max="24" step="0.01">
 <div class="ticks"><span>−16 s</span><span style="position:absolute;left:40%;transform:translateX(-50%)">0</span><span>+24 s</span></div>
 <div class="buttonRow"><button id="wReplay" class="go">从头播放</button><button id="wZero">定位到共面</button></div>
 <div class="hint">t = 0 时两门共面。零测地线显示光抵达相机时看到的过去，画面会滞后。</div>
 <div id="wView"><div class="buttonRow"><button data-wview="0">斜前方</button><button data-wview="1">沿轴看</button><button data-wview="2">反面</button><button data-wview="3">侧面</button></div>
 <div class="row"><button class="mini" data-wview="4">口袋内 · t = 0</button><label><input id="wTag" type="checkbox" checked>门标记</label></div></div>`;
 $('panel').prepend(block);
 $('viewControls').append(geom.querySelector('.segmented'));geom.remove();
 $('colorShift').title='沿用 v3.3 的 RGB 频移示意。强红移和强蓝移保留纹理，亮度由 D³ 和倍率范围单独控制。';
 $('objectEditor').remove();$('studioPanel').remove();
 $('transferQuality').closest('.row').remove();$('diagramPair').closest('.row').nextElementSibling.remove();$('diagramPair').closest('.row').remove();
 $('singularFactor').closest('.row').previousElementSibling.textContent='诊断模式中，深靛色表示已判定困于循环，紫红色表示步数耗尽。正常画面中，预算内未到达光源的光路显示黑色。';
 $('singularFactor').closest('.row').remove();
 $('debugMode').options[4].textContent='诊断：净缩放 · 青缩橙放';
 $('debugMode').options[2].textContent='诊断：门框速度模误差';
 $('timeControls').querySelector('.hint').textContent='静态移动时，时间轴和小门位置按出发参考系显示，左下角显示当前坐标片的时间。暂停时可继续移动，拖动时间轴会回到外部观测。';
 $('diagnostics').closest('.section').querySelector('details').innerHTML=`<summary>Weyl 联络与拼接</summary>
 <div class="formula">A → B　X′ = ½ Λ(β) X
 β = 0.1 / c　　X⁰ = ct
 g = Ω²g₀　　A = −d ln Ω
 Ω = 2⁻ʷ　　w = 10u³ − 15u⁴ + 6u⁵
 u = (s + a) / (2a)</div>
 <p>大门半厚 0.04 m，小门半厚 0.02 m。两端均满足 πh = 2a。门框推进使用 g₀ 的联络，平直区按事件和切向量跨越切面。时钟显示光线实际命中时刻。</p>
 <p>默认按 1 倍速从 −16 秒播放到 +24 秒。Home 回到斜前方。进入口袋视图会暂停在两张切面之间。随身尺度按 Weyl 平行输运计，频移使用波协矢的逆尺度。</p>`;
 const hud=document.querySelectorAll('#hud .hudLabel');hud[1].textContent='随身尺度';hud[2].textContent='随身钟 / 坐标时';
 $('wSlider').oninput=e=>weylSeek(Number(e.target.value));$('wZero').onclick=()=>weylSeek(0);$('wReplay').onclick=weylReplay;
 $('wTag').onchange=e=>wx.tag=e.target.checked;
 for(const b of block.querySelectorAll('[data-wview]'))b.onclick=()=>weylView(+b.dataset.wview);
 $('dynamicScale').onchange=()=>{settings.dynamicScale=+$('dynamicScale').value;resizePending=true;};
 $('stepQuality').value='0.10';syncUnitsUI();installModelLink();weylView(0,wx.start);
 window.weyl={state:weylState,seek:weylSeek,view:weylView,replay:weylReplay,trace:weylWalk};
 // Only expose the scene operations this mode actually implements.
 const api=window.portalDebug;
 window.portalDebug={
  getState,setCamera,reset:()=>weylView(0),renderOnce:api.renderOnce,prepareRenderer:prepareProperRenderer,
  get proper(){return weylDiagnostics();},get objects(){return sceneObjects;},get segments(){return bodySegments;},
  get geometry(){return geometry;},get camera(){return camera;},get gl(){return gl;},
  setPaused:api.setPaused,setLightSpeed:weylLightSpeed,setSettings:api.setSettings,
  trace4:weylWalk,traceCPU(st,dir,distance){
   const r=weylWalk(st,camera.coordinateTime,[settings.rayMix-1,...dir],distance,[],wx.S);
   const v=r.k.slice(1);return {...r,dir:vscale(v,1/norm(v))};
  },version:VERSION
 };
}

