// Inserted inside the original application closure: original scenery and controls.
function properMarkerSegments(marker,m,offset){
 const tr=ProperPortal.setup(geometry).tracks[m];if(!tr.active)return [marker];
 const moving={...marker,attachedMouth:m,attachedPosition:offset};if(tr.loop)return [moving];
 // Once motions have exact affine tails. Store those ordinary worldtubes
 // once so every pixel can use the existing analytic object intersector.
 const tail=(s,after)=>({...marker,O:ProperPortal.add(s.z,ProperPortal.sum(s.F.slice(1),offset)),U:s.F[0],E:s.F.slice(1),clock:s.t,properMin:after?0:-1e18,properMax:after?1e18:0});
 return [moving,tail(tr.samples[0],false),tail(tr.samples.at(-1),true)];
}
function properControlBounds(tr){
 const result=[0,0,0,0];if(!tr.active)return result;
 for(let i=1;i<tr.samples.length;i++){
  const p=tr.samples[i-1],q=tr.samples[i],h=tr.dt;
  for(const [value,derivative,k] of [['a','ad',0],['w','wd',1]]){
   const x=p[value],y=q[value],dx=p[derivative],dy=q[derivative];
   const hull=[x,x.map((v,j)=>v+h*dx[j]/3),y.map((v,j)=>v-h*dy[j]/3),y];
   const slopes=[dx,x.map((v,j)=>3*(y[j]-v)/h-dx[j]-dy[j]),dy];
   result[k]=Math.max(result[k],...hull.map(v=>Math.hypot(...v)));
   result[k+2]=Math.max(result[k+2],...slopes.map(v=>Math.hypot(...v)));
  }
 }
 return result.map(x=>x*1.00001);
}
function properKeyColumns(tr,t,m){
 if(tr.harmonic){const j=Math.max(0,Math.min(tr.samples.length-2,Math.round((t-tr.start)/tr.dt))),p=tr.samples[j],q=tr.samples[j+1],h=tr.dt,det=PortalGluing.normalize(geometry.mouths[m-m%2].gluing).handedness==='preserve'?-1:1,polar=v=>m%2?[det*v[0],v[1],v[2]]:[v[0],v[1],-v[2]],c1=p.ad.map(x=>h*x),c2=p.a.map((x,i)=>3*(q.a[i]-x)-h*(2*p.ad[i]+q.ad[i])),c3=p.a.map((x,i)=>2*(x-q.a[i])+h*(p.ad[i]+q.ad[i]));return [[...polar(p.a),j],[...polar(c1),0],[...polar(c2),1],[...polar(c3),0]];}
 let lo=0,hi=tr.keys.length-1;while(hi-lo>1){const mid=(lo+hi)>>1;if(tr.keys[mid].tau>t)hi=mid;else lo=mid;}
 const a=tr.keys[lo],b=tr.keys[hi],da=b.a.map((x,j)=>x-a.a[j]),dw=b.w.map((x,j)=>x-a.w[j]),constant=da.every(x=>x===0)&&dw.every(x=>x===0);
 // These columns serve only the common throat metric. Apply its fixed
 // polar/axial gluing transforms once on upload, not at every RK stage.
 // The authored gluing angle is already included in the mouth basis.
 const det=PortalGluing.normalize(geometry.mouths[m-m%2].gluing).handedness==='preserve'?-1:1;
 const polar=v=>m%2?[det*v[0],v[1],v[2]]:[v[0],v[1],-v[2]];
 const axial=v=>m%2?[v[0],det*v[1],det*v[2]]:[-v[0],-v[1],v[2]];
 return [[...polar(a.a),(a.tau-tr.start)/tr.dt],[...axial(a.w),(constant?-1:1)*tr.dt/(b.tau-a.tau)],[...polar(da),0],[...axial(dw),0]];
}
function syncProperTexture(){const P=ProperPortal,info=P.setup(geometry);if(!info.packed){const rows=info.tracks.reduce((s,t)=>s+(t.active?t.samples.length:0),0),data=new Float32Array(Math.max(1,rows)*80),ranges=new Float32Array(64),low=new Float32Array(64),high=new Float32Array(64),pairs=new Int32Array(8),cycles=new Float32Array(64),meta=new Float32Array(64);let row=0;info.tracks.forEach((tr,i)=>{if(!tr.active)return;ranges.set([row,tr.samples.length,tr.start,tr.dt],4*i);cycles.set(tr.cycleDelta,4*i);meta.set([+tr.loop,+tr.linearCenter,+!!tr.spinAxis,tr.spinTotal],4*i);const box=P.bounds(tr,params.R+params.a);low.set(box.lo,4*i);high.set(box.hi,4*i);for(const s of tr.samples){const columns=[s.z,...s.F,...s.dF,[...s.a,0],[...s.w,0],[...s.ad,0],[...s.wd,0],[s.angle,0,0,0],[...(tr.spinAxis||[0,0,0]),0],[0,0,0,0],...properKeyColumns(tr,s.t,i)];columns.forEach((v,j)=>data.set(v,row*80+j*4));row++;}});info.pairs.forEach((v,i)=>pairs[i]=+v);info.packed={data,ranges,low,high,pairs,cycles,meta,rows:Math.max(1,rows)};}
 const p=info.packed;
 if(!p.fixedOmega){
  p.fixedOmega=new Float32Array(16*3);
  for(let m=0;m<info.tracks.length;m++){
   if(p.ranges[4*m+1]<2)continue;
   // Column 17 already carries angular velocity in the common throat frame.
   const angularColumn=(p.ranges[4*m]*20+17)*4;
   p.fixedOmega.set(p.data.subarray(angularColumn,angularColumn+3),3*m);
  }
 }
 uniform('uProperFixedOmega[0]','uniform3fv',p.fixedOmega);
 uniform('uProperMotionBits[0]','uniform1iv',p.motionBits||(p.motionBits=Int32Array.from({length:8},(_,i)=>{const keys=info.tracks.slice(2*i,2*i+2).flatMap(t=>t.keys||[]);return (keys.some(k=>k.a.some(x=>x!==0))?1:0)|(keys.some(k=>k.w.some(x=>x!==0))?2:0);})));if(!info.texture){if(p.rows>gl.getParameter(gl.MAX_TEXTURE_SIZE))throw Error('运动轨迹超出此 GPU 纹理高度；请缩短轨迹');info.texture=gl.createTexture();gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,info.texture);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA32F,20,p.rows,0,gl.RGBA,gl.FLOAT,p.data);}else{gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,info.texture);}uniform('uProperTable','uniform1i',1);uniform('uProperRanges[0]','uniform4fv',p.ranges);uniform('uProperLower[0]','uniform4fv',p.low);uniform('uProperUpper[0]','uniform4fv',p.high);uniform('uProperPairs[0]','uniform1iv',p.pairs);uniform('uProperCycle[0]','uniform4fv',p.cycles);uniform('uProperMeta[0]','uniform4fv',p.meta);uniform('uProperControlBounds[0]','uniform4fv',p.controlBounds||(p.controlBounds=Float32Array.from(Array.from({length:16},(_,i)=>info.tracks[i]?properControlBounds(info.tracks[i]):[0,0,0,0]).flat())));uniform('uProperPlanar[0]','uniform1iv',p.Planar||(p.Planar=Int32Array.from({length:16},(_,i)=>{const t=info.tracks[i];return t&&(!t.active||t.keys.every(k=>k.a[2]===0&&k.w[0]===0&&k.w[1]===0))?1:0;})));uniform('uProperSteady[0]','uniform1iv',p.Steady||(p.Steady=Int32Array.from({length:16},(_,i)=>{const t=info.tracks[i];return t&&(!t.active||t.linearCenter&&t.keys.every(k=>P.norm(P.sub(k.w,t.keys[0].w))===0))?1:0;})));uniform('uProperConstant[0]','uniform1iv',p.Constant||(p.Constant=Int32Array.from({length:16},(_,i)=>{const t=info.tracks[i];return t&&(!t.active||t.loop&&t.keys.every(k=>P.norm(P.sub(k.a,t.keys[0].a))+P.norm(P.sub(k.w,t.keys[0].w))===0))?1:0;})));uniform('uProperStages','uniform1i',4);uniform('uProperPasses','uniform1i',2);uniform('uProperLimits','uniform4iv',[10,512,384,12]);gl.activeTexture(gl.TEXTURE0);
}
function syncLightPathHint(){if(!geometry||!camera)return;const p=ProperPortal.setup(geometry),interior=camera.state.chart!==0,v=interior?(geometry.mouths[2*(camera.state.pair||0)].velocity||[0,0,0]):camera.U.slice(1).map(x=>x/camera.U[0]);const transfer=$('transferQuality');if(transfer){transfer.disabled=p.active&&p.thin;transfer.title=transfer.disabled?'零厚门直接全分辨率追踪，无需光路采样程序':'';}const different=p.moving||interior&&norm(camera.U.slice(1))>1e-9||geometry.mouths.some(m=>norm((m.velocity||[0,0,0]).map((x,j)=>x-v[j]))>1e-9);const label=$('raySpaceDifference');label.hidden=!different;label.title=p.active?'加速或转动门使用完整含时度规；类空与零测地线一般具有不同的空间路径。':'相机与门的相对运动使类空与零测地线一般具有不同的空间路径。移动物体只改变命中事件，不单独触发此提示。';}
function motionEditorRead(id){if($('dynamicScale'))$('dynamicScale').value=String(settings.dynamicScale??1);if($('transferQuality'))$('transferQuality').value=String(settings.transferEnabled===false?0:settings.transferScale??.125);$('editMotionWrap').classList.toggle('hidden',!id.startsWith('mouth'));if(!id.startsWith('mouth'))return;const m=geometry.mouths[Number(id.slice(5))];$('editMotion').value=m.motion?JSON.stringify(m.motion.harmonic?{type:'harmonic',...m.motion.harmonic}:m.motion.keys,null,2):'[]';$('motionRepeat').value=m.motion?.mode||'once';syncHarmonicEditor();}
function syncHarmonicEditor(){let harmonic=false;try{harmonic=JSON.parse($('editMotion').value)?.type==='harmonic';}catch{}$('motionRepeat').disabled=harmonic;if(harmonic)$('motionRepeat').value='loop';}
function readMotionEditor(reference){const spec=JSON.parse($('editMotion').value);if(spec?.type==='harmonic'){const {tau,amplitude,period}=spec;return {reference,harmonic:{tau,amplitude,period},mode:'loop'};}if(!Array.isArray(spec))throw Error('运动参数须为关键点数组或简谐振动对象');return spec.length?{reference,keys:spec,mode:$('motionRepeat').value}:undefined;}
function installMotionEditor(){const box=document.createElement('div');box.id='editMotionWrap';box.className='hidden';box.innerHTML='<div class="editLabel">门的固有时运动</div><div class="buttonRow"><button id="motionInertial">惯性</button><button id="motionFlip">平滑翻转</button><button id="motionTranslate">往返平动</button><button id="motionHarmonic" title="沿门法线，以振动中心参考系时间做简谐振动">简谐振动</button><button id="motionSpin">持续匀速翻转</button><button id="motionRoll" title="绕门的局部 Z 轴（法向）持续匀速滚转">持续匀速滚转</button></div><div class="row"><label for="motionRepeat">运动持续方式</label><select id="motionRepeat"><option value="loop">无限循环</option><option value="once">仅一次，随后惯性</option></select></div><textarea id="editMotion" spellcheck="false" aria-label="固有时运动关键点" style="width:100%;height:180px;background:#08151f;color:#d7eded;font:11px monospace"></textarea><div class="hint">每行关键点：tau 为中心固有钟，a 为共动固有加速度，omega 为共动角速度（弧度/固有秒），均按局部 X/Y/Z，Z 为门法向。静态滚转用门的朝向指定，动态滚转用 omega 的 Z 分量。关键点间平滑变化。无限循环按固有钟周期延拓，首尾 a、omega 须相同；同轴转动保留累计角度。有平动加速度的循环须回到相同速度和朝向，位置允许连续漂移。单次模式首尾为零。简谐振动：amplitude 为振幅（米），period 为振动中心参考系周期（秒），tau 为从端点出发时的门中心固有钟；沿局部 +Z 出发，往返距离为两倍振幅，仅支持无限循环。按“应用数值”生效。</div>';$('editSizeWrap').before(box);
 const set=(keys,mode='loop')=>{$('editMotion').value=JSON.stringify(keys,null,2);$('motionRepeat').value=mode;syncHarmonicEditor();};
 const uniformSpin=axis=>{const t=Number($('editProper').value),w=.16*Math.min(1,2.3/(params.R+params.a)),omega=[0,0,0];omega[axis]=w;set([{tau:t,omega:omega.slice()},{tau:t+2*Math.PI/w,omega}]);};
 $('editMotion').oninput=syncHarmonicEditor;
 $('motionHarmonic').onclick=()=>{const period=24,amplitude=.025*Math.min(1,2.3/(params.R+params.a))*(period/(2*Math.PI))**2;set({type:'harmonic',tau:Number($('editProper').value),amplitude,period});};
 $('motionInertial').onclick=()=>set([],'once');
 $('motionSpin').onclick=()=>uniformSpin(1);
 $('motionRoll').onclick=()=>uniformSpin(2);
 $('motionFlip').onclick=()=>{const t=Number($('editProper').value),w=.16*Math.min(1,2.3/(params.R+params.a));set([{tau:t},{tau:t+4,omega:[0,w,0]},{tau:t+44,omega:[0,w,0]},{tau:t+48}]);};
 $('motionTranslate').onclick=()=>{const t=Number($('editProper').value),a=.025*Math.min(1,2.3/(params.R+params.a));set([{tau:t},{tau:t+3,a:[0,0,a]},{tau:t+6},{tau:t+9,a:[0,0,-a]},{tau:t+12},{tau:t+15,a:[0,0,-a]},{tau:t+18},{tau:t+21,a:[0,0,a]},{tau:t+24}]);};
 motionEditorRead($('objectSelect').value);
}
