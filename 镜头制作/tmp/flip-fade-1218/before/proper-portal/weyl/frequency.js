// Camera endpoint only. In a throat the physical scale is chart ruler
// times local gauge. Omitting it requires 1/gauge, not a unit chart ruler.
function clockGauge(){
 return pocketMode?pocketGauge():PortalScale.gauge(geometry,camera.state,camera.coordinateTime);
}
function chartRuler(){return pocketMode?wx.S:(camera.state.ruler??1);}
function frequencyRuler(){return settings.clockShift?chartRuler():1/clockGauge();}
function syncClockReading(){
 const node=$('clockReading'),v=chartRuler()*clockGauge();
 if(node._value===v)return;
 node._value=v;node.textContent='× '+Number(v.toPrecision(6));
}
$('clockShift').onchange=()=>changeLight({clockShift:$('clockShift').checked});
$('normalizeClock').onclick=()=>{
 const next=1/clockGauge();
 if(pocketMode)wx.S=next;
 else if(geometry.scaled)camera.state.ruler=next;
 updateHUD();
 toast('相机随身钟倍率已归一，累计读数不变');
};
function bindFrequency(){
 const a=settings.shiftDisplayLimit,b=settings.shiftBWLimit,h=settings.shiftTraceLimit;
 uniform('uFrequency','uniform4fv',[a,1/a,settings.shiftCutoff?b:0,1/b]);
 uniform('uFrequencyLog','uniform2fv',[1/Math.log2(a),1/Math.log2(b/a)]);
 uniform('uTraceRange','uniform2fv',[settings.shiftTraceEnabled?h:0,1/h]);
}
function syncFrequency(){
 $('clockShift').checked=settings.clockShift;
 $('clockLabel').textContent=settings.clockShift?'频移计入随身钟':'频移忽略随身钟';
 const a=settings.shiftDisplayLimit,b=settings.shiftBWLimit,h=settings.shiftTraceLimit,enabled=settings.shiftCutoff,hard=settings.shiftTraceEnabled;
 $('shiftDisplayLimit').value=a;$('shiftBWLimit').value=b;$('shiftTraceLimit').value=hard?h:'';
 $('unlimitedShift').checked=!hard;$('shiftTraceLimit').disabled=!hard;
 $('shiftCutoff').checked=enabled;$('shiftBWLimit').disabled=!enabled;
 const f=x=>Number(x.toPrecision(5));
 $('shiftStrip').classList.toggle('openEnds',!enabled);
 $('shiftTicks').replaceChildren(...[enabled?'1/'+f(b):'','1/'+f(a),'1',f(a),enabled?f(b):''].map(x=>{const el=document.createElement('span');el.textContent=x;return el;}));
 $('shiftInfo').textContent=(enabled?'最终 D 从 1/'+f(a)+' 至 1/'+f(b)+' 渐黑，从 '+f(a)+' 至 '+f(b)+' 渐白。':'极端频移保留边界颜色。')+(hard?'每次回到外部，若 D ≤ 1/'+f(h)+' 或 D ≥ '+f(h)+' 就停止并置黑或白，可能漏掉之后的回落。':'中间频移不截断光路，仍受步数上限约束。');
}
for(const id of ['shiftDisplayLimit','shiftBWLimit','shiftTraceLimit','shiftCutoff','unlimitedShift'])$(id).onchange=()=>{
 try{
  const hard=!$('unlimitedShift').checked,b=$('shiftBWLimit').valueAsNumber;
  const limits=PortalStudioCore.frequencyRange({shiftCutoff:$('shiftCutoff').checked,shiftTraceEnabled:hard,shiftDisplayLimit:$('shiftDisplayLimit').valueAsNumber,shiftBWLimit:b,shiftTraceLimit:hard&&!$('shiftTraceLimit').disabled?$('shiftTraceLimit').valueAsNumber:Math.max(settings.shiftTraceLimit,b)});
  changeLight(limits);
 }catch(e){syncFrequency();toast(e.message);}
};
