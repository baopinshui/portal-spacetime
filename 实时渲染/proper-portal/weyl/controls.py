# Scene editor.
after(59,read('frequency.html'))
before(13473,'''function frequencyRange(value={}){
 // Two-limit documents stored the final colour boundary as shiftTraceLimit.
 const shiftDisplayLimit=value.shiftDisplayLimit??2,shiftCutoff=value.shiftCutoff??true,shiftTraceEnabled=value.shiftTraceEnabled??false;
 const shiftBWLimit=value.shiftBWLimit??value.shiftTraceLimit??64;
 const shiftTraceLimit=value.shiftBWLimit==null&&!shiftTraceEnabled?Math.max(4096,shiftBWLimit):value.shiftTraceLimit??Math.max(4096,shiftBWLimit);
 const [a,b,h]=[shiftDisplayLimit,shiftBWLimit,shiftTraceLimit].map(Math.fround);
 if(![shiftDisplayLimit,shiftBWLimit,shiftTraceLimit].every(Number.isFinite)||!(a>1&&b>a&&b<=h&&Number.isFinite(h)))throw Error('倍率须满足 1 < 光谱边界 < 黑白边界 ≤ 计算截断');
 const clockShift=value.clockShift??true;
 if(typeof shiftCutoff!=='boolean'||typeof shiftTraceEnabled!=='boolean'||typeof clockShift!=='boolean')throw Error('频移开关必须为布尔值');
 return {shiftDisplayLimit,shiftBWLimit,shiftTraceLimit,shiftCutoff,shiftTraceEnabled,clockShift};
}''')
edit(13475,'return {brightnessMin,brightnessMax}', 'return {brightnessMin,brightnessMax,...frequencyRange(value)}')
edit(16806,'brightnessRange({brightnessMin:', 'brightnessRange({...settings,brightnessMin:')
edit(13607,'={clone,','={frequencyRange,clone,')
before(14631,'const defaultView={fov:110,doppler:true,colorShift:true};')
edit(14631,'const settings={','const settings={showBalls:true,showSigns:true,...PortalStudioCore.frequencyRange(),')
edit(14631,'lightSpeed:1,fov:110,','lightSpeed:1,...defaultView,')
edit(14631,'doppler:false,colorShift:false,','')
after(16446,'  bindFrequency();')
after(16797,'  syncFrequency();')
after(16806,read('frequency.js'))
edit(51,'静态几何','参考几何')
edit(52,'圆盘半径</span>','参考半径</span>')
edit(16316,'m.velocity=m.velocity||','''if(m.radius!==undefined){m.weylScale=m.radius/(data.params?.R??params.R);delete m.radius;}m.velocity=m.velocity||''')
after(16360,"  updateScaleFields();")
after(16161,"    finally{updateScaleFields();}")
edit(16159,'{center:', '{unitC:lightC(),center:',2)
after(15773,'''  if(scene.mouths.some((m,i)=>{
    const orig=mouths[i];if(!orig)return true;
    const s=PortalScale.spec({...m,weylScale:m.radius===undefined?m.weylScale:m.radius/scene.params.R}),ref=PortalScale.spec({...orig,unitC:m.unitC});
    return s.b!==ref.b||s.e!==ref.e||s.e&&(s.om!==ref.om||s.phase!==ref.phase);
  }))throw Error('门的尺度或伸缩规律与数值材料记录不一致');''')
after(16406,"  syncClockReading();if(geometry.scaled)$('hudGamma').textContent='尺 × '+Number(PortalScale.current(geometry,camera.state,camera.coordinateTime).toPrecision(5));")
edit(16297,'state:{pair:o.pair','state:{ruler:camera.state.ruler,pair:o.pair')
edit(16742,"if(camera.mode==='static')","if(camera.mode==='static'&&!geometry.scaled)")
after(16738,"  if(!geometry.scaled)delete camera.state.ruler;else if(!(Number.isFinite(state.ruler??1)&&(state.ruler??1)>0))throw Error('随身尺度必须为有限正数');")
after(16648,"  if(geometry.scaled&&camera.mode==='static'&&!braking)return scaleNavigation(dt,input);")
edit(16386,"'每一刻选择当地静止观者。按键改变位置，局部速度始终为零。'","geometry.scaled?'静态移动按出发标架平行输运。按 X 改选当地静止观者。':'每一刻选择当地静止观者。按键改变位置，局部速度始终为零。'")
after(16208,"    updateScaleFields();")
after(16236," if(!geometry.scaled)delete camera.state.ruler;")
edit(16346,'which=0){','which=0){if(which>=geometry.mouths.length)which=0;')
edit(16723,'params:{...params},settings:',"params:{...params},...(geometry.scaled?{scale:{ruler:PortalScale.current(geometry,camera.state,camera.coordinateTime),dynamic:geometry.pulsing}}:{}),settings:")

# Marker dimensions are relative to each mouth. Do not reserve GPU rows
# for hidden labels: visibility also affects empty-region certification.
after(14721, "  if(!settings.showBalls&&!settings.showSigns)return [];")
before(14724,"    const style=markerStyle(m),side=style.side*S,top=style.top*S;")
edit(14724,'.22*S','side',2)
edit(14724,'.35*S','top')
after(14726,"      if(!(label?settings.showSigns:settings.showBalls))continue;")
edit(14727,'[.19*S,.25*S,.05*S]:[.095*S,.095*S,.095*S]', 'style.label.map(x=>x*S):Array(3).fill(style.radius*S)')
edit(14727,'sceneMath.rgb(pairColors','sceneMath.rgb(style.color??pairColors')
before(16317,'''    for(const key of ["showBalls","showSigns"])settings[key]=data.settings?.[key]??(data.settings?.showMarkers!==false);
    settings.tour=data.settings?.tour?structuredClone(data.settings.tour):null;''')
edit(16321,'params=old.params;', 'Object.assign(settings,old.settings);params=old.params;')
after(16319,'    syncSceneViews();')
edit(16321,'restoreSettings(old.settings);','restoreSettings(old.settings);syncSceneViews();')
after(16406,'  updateSceneTime();')
edit(16837,'setSettings(v){','setSettings(v){for(const key of ["showBalls","showSigns"])if((v[key]??v.showMarkers)!==undefined)setMarkerVisibility(key,v[key]??v.showMarkers);')
before(17080,read('coaxial.js')+'\n'+read('scene-views.js'))
