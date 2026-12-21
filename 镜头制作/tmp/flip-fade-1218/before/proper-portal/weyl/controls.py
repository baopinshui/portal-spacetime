# Scene editor.
after(59,read('frequency.html'))
before(13473,'''function frequencyRange(value={}){
 // Two-limit documents stored the final colour boundary as shiftTraceLimit.
 const shiftDisplayLimit=value.shiftDisplayLimit??2,shiftCutoff=value.shiftCutoff??true,shiftTraceEnabled=value.shiftTraceEnabled??false;
 const shiftBWLimit=value.shiftBWLimit??value.shiftTraceLimit??64;
 const shiftTraceLimit=value.shiftBWLimit==null&&!shiftTraceEnabled?Math.max(4096,shiftBWLimit):value.shiftTraceLimit??Math.max(4096,shiftBWLimit);
 const [a,b,h]=[shiftDisplayLimit,shiftBWLimit,shiftTraceLimit].map(Math.fround);
 if(![shiftDisplayLimit,shiftBWLimit,shiftTraceLimit].every(Number.isFinite)||!(a>1&&b>a&&b<=h&&Number.isFinite(h)))throw Error('倍率须满足 1 < 红紫边界 < 黑白边界 ≤ 计算截断');
 const clockShift=value.clockShift??true;
 if(typeof shiftCutoff!=='boolean'||typeof shiftTraceEnabled!=='boolean'||typeof clockShift!=='boolean')throw Error('频移开关必须为布尔值');
 return {shiftDisplayLimit,shiftBWLimit,shiftTraceLimit,shiftCutoff,shiftTraceEnabled,clockShift};
}''')
edit(13475,'return {brightnessMin,brightnessMax}', 'return {brightnessMin,brightnessMax,...frequencyRange(value)}')
edit(16888,'brightnessRange({brightnessMin:', 'brightnessRange({...settings,brightnessMin:')
edit(13607,'={clone,','={frequencyRange,clone,')
edit(14631,'const settings={','const settings={...PortalStudioCore.frequencyRange(),')
after(16455,'  bindFrequency();')
after(16879,'  syncFrequency();')
after(16888,read('frequency.js'))
edit(51,'静态几何','参考几何')
edit(52,'圆盘半径</span>','参考半径</span>')
edit(16325,'m.velocity=m.velocity||','''if(m.radius!==undefined){m.weylScale=m.radius/(data.params?.R??params.R);delete m.radius;}m.velocity=m.velocity||''')
after(16369,"  updateScaleFields();")
after(16170,"    finally{updateScaleFields();}")
edit(16168,'{center:', '{unitC:lightC(),center:',2)
after(15774,'''  if(scene.mouths.some((m,i)=>{
    const orig=mouths[i];if(!orig)return true;
    const s=PortalScale.spec({...m,weylScale:m.radius===undefined?m.weylScale:m.radius/scene.params.R}),ref=PortalScale.spec({...orig,unitC:m.unitC});
    return s.b!==ref.b||s.e!==ref.e||s.e&&(s.om!==ref.om||s.phase!==ref.phase);
  }))throw Error('门的尺度或伸缩规律与数值材料记录不一致');''')
after(16415,"  syncClockReading();if(geometry.scaled)$('hudGamma').textContent='尺 × '+Number(PortalScale.current(geometry,camera.state,camera.coordinateTime).toPrecision(5));")
edit(16306,'state:{pair:o.pair','state:{ruler:camera.state.ruler,pair:o.pair')
edit(16824,"if(camera.mode==='static')","if(camera.mode==='static'&&!geometry.scaled)")
after(16820,"  if(!geometry.scaled)delete camera.state.ruler;else if(!(Number.isFinite(state.ruler??1)&&(state.ruler??1)>0))throw Error('随身尺度必须为有限正数');")
after(16730,"  if(geometry.scaled&&camera.mode==='static'&&!braking)return scaleNavigation(dt,input);")
edit(16395,"'每一刻选择当地静止观者。按键改变位置，局部速度始终为零。'","geometry.scaled?'静态移动按出发标架平行输运。按 X 改选当地静止观者。':'每一刻选择当地静止观者。按键改变位置，局部速度始终为零。'")
after(16217,"    if($('scalePair')){$('scalePair').value=String(Math.floor(Number(id.slice(5))/2));updateScaleFields();}")
after(16245," if(!geometry.scaled)delete camera.state.ruler;")
edit(16355,'which=0){','which=0){if(which>=geometry.mouths.length)which=0;')
edit(16805,'params:{...params},settings:',"params:{...params},...(geometry.scaled?{scale:{ruler:PortalScale.current(geometry,camera.state,camera.coordinateTime),dynamic:geometry.pulsing}}:{}),settings:")
