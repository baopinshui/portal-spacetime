"""Assemble the common controls from the studio, scene and observer sections."""
import re
def take(i,j=None):
    rows=range(i,(j or i)+1)
    result='\n'.join(L[n] for n in rows)
    for n in rows:L[n]=''
    return result
take(12,41)
L[14]=read('workspace.css')
L[46]='''<header id="topbar">
<div id="identity"><div id="eyebrow">PORTAL / By Baopinsui</div><div id="title">传送门</div></div>
<label class="preset">预设<select id="scenePreset" aria-label="场景预设"></select></label>
<button id="cameraInitial" title="恢复载入机位、视场和相机运动，保留当前场景时间">相机复位 <kbd>Home</kbd></button>
<button id="sceneInitial" title="恢复载入时的场景、相机和时间，并暂停">重置场景</button>
<div id="transport"><button id="btnPause">暂停</button><label id="timeScaleLabel" for="timeScale">时间倍率</label><input id="timeScale" type="number" min="0" max="100" step="any" value="1"></div>
<div id="liveBadge"><i id="liveDot"></i><span id="liveText">准备渲染</span></div>
<select id="language" aria-label="语言" title="中文 / English"><option value="zh-CN" lang="zh-CN">中文</option><option value="en" lang="en">English</option></select></header>'''
L[102]=L[102].replace('<button id="btnPause" class="mini">暂停</button>','')
L[103]=L[103].replace('3+1D / REAL-TIME PORTAL','传送门时空 · BY BAOPINSUI').replace('id="eyebrow"','class="eyebrow"')
take(49,54)
mode=take(55).removesuffix('</div>')
take(56)
light=take(57,60).replace('<h2>亮度与颜色</h2>','')
light=light.split('<style>')[0]+'</div>' if '<style>' in light else light
ray=take(61,62).replace('style="font-size:10px;color:#ffbf86"','').replace('（此情况下光路不同）','＊').replace('渲染比例固定 100%。','')
take(63,66)
observer=take(67,73)
observer=observer.replace('<h2>观者与交互</h2>','<div class="row"><span>相机模式</span>'+mode+'</div>')

observer=re.sub(r'<div class="row"><span id="powerLabel".*?加速度">','''<div class="row"><label for="fov">水平视场 / °</label><input type="range" id="fov" min="45" max="150" step="0.1"><input id="fovValue" type="number" min="45" max="150" step="any" aria-label="水平视场角度"></div>
<div class="row"><label id="powerLabel" for="power">移动速度</label><input type="number" id="power" step="any"></div>''',observer)
keys=take(74).replace('03 / 操作','快捷键')
image,fog=take(75).split('<div class="paramhead">')
take(76,77)
diagram=take(78,79)
image=image.replace('04 / 图像','实时渲染').replace('输出分辨率','输出比例')+take(80,84)
helptext=take(85,98).replace('05 / 模型与诊断','模型与诊断').replace('选择一扇门','选择门对及一端').replace('非惯性场景固定','非惯性门对固定')
helptext=helptext.replace('在“场景精确指定”中','在“场景”中').replace('25%–100%','25%–200%')
helptext=re.sub('反向追光时，局部频率.*?后续频移可能逆转。','在常用设置的“频移范围”中指定光谱与黑白边界。默认不截断中途频移。',helptext)
take(99)
L[49]='''<details id="quickView" open><summary>常用</summary><div class="quickBody">
<div class="row" id="markers"><span>门标识</span><label><input type="checkbox" id="showBalls" checked>侧球</label><label><input type="checkbox" id="showSigns" checked>门牌</label></div>
<div class="buttonRow"><button id="selectRest">选择静止观者 <kbd>X</kbd></button><button id="smoothBrake">平滑刹停</button></div>
'''+ray+light+'''
<div class="row"><label for="fogDistance">远景雾距离</label><input id="fogDistance" type="range" min="0" max="1000" step="10" value="0"><output id="fogDistanceValue"></output></div></div></details>
<nav id="tabs" aria-label="设置分类"><button data-page="scene">场景</button><button data-page="observe">观测</button><button data-page="image">图像</button><button data-page="output">输出</button><button data-page="help" aria-label="帮助">?</button></nav>
<div id="pages"><section id="scene"><div id="sceneFiles"></div><div id="objectEditor"></div></section>
<section id="observe" hidden><div class="row"><label for="lightSpeed">光速 / (m/s)</label><input id="lightSpeed" type="number" min="0" step="any"><button id="lightSI" title="299792458 m/s">设为真空光速</button></div><div id="lightLock" class="hint"></div>
'''+observer+diagram+'</section><section id="image" hidden>'+image+'</section><section id="output" hidden><div id="studioPanel"></div></section><section id="help" hidden>'+keys+helptext+'</section></div>'
for n in [14657,16274,16275,16330,16331,16359,16360,16390,16089,16090,16091,16093,16776,*range(16779,16783)]:L[n]=''
edit(14844,"'lightOne',","")
L[14847]="function installUnitsControls(){"+L[14847].split("after(section);")[1].replace("$('lightOne').onclick=()=>changeLightSpeed(1);","")
edit(16021,'#081521d9','#080808eb')
edit(16410,"'#ffb96b':'#78e4e2'","'#bbb':'#56ffff'")
edit(14609,'如需查看弹性立方体与潮汐演示，可打开《动态传送门 · 四种早期构造》。','请调整运动轨迹或载入数值材料结果。')
edit(16021,'#d7eded','#ddd')
edit(16016,'max="100" step="5"','max="200" step="5"')
for n in range(15800,16016):
    L[n]=L[n].replace('scale>1)','scale>2)').replace('比例须为 10%–100%','比例须为 10%–200%')
L[16092]=L[16092].replace('button.onclick',"$('sceneInitial').onclick")
L[16360]='  updateScaleFields();updatePassageStatus();'
L[16387]="  $('powerLabel').textContent=free?'固有加速度 / (m/s²)':'移动速度 / (m/s)';"
L[16389]="  if($('power').valueAsNumber!==value)$('power').value=value;"
L[16394]="  const key=camera.mode==='free'?'acceleration':'speed',next=camera[key]*factor;"
L[16395]="  if(next>0&&Number.isFinite(next))camera[key]=next;"
L[16785]="""$('power').onchange=()=>{const value=$('power').valueAsNumber;
 if(value>0&&Number.isFinite(value))camera[camera.mode==='free'?'acceleration':'speed']=value;
 else toast('请输入有限正数。');syncCameraUI();};"""
for n in [16762,16789]:
    L[n]=L[n].replace("$('fovValue').textContent=settings.fov+'°'","$('fovValue').value=settings.fov")
after(16789,"""$('fovValue').onchange=()=>{const x=$('fovValue').valueAsNumber;
 if(x>=45&&x<=150){settings.fov=x;$('fov').value=x;}
 else toast('水平视场范围为 45° 至 150°。');$('fovValue').value=settings.fov;};""")
for n in range(16816,16832):
    L[n]=L[n].replace("e.code==='Home')home(selectedHome)","e.code==='Home')resetCameraOnly()")
edit(16837,'reset:home,','reset:home,resetCameraOnly,')
edit(16144,'<h2>06 / 场景精确指定</h2>','<label class="editLabel" for="objectSelect">编辑对象</label>')
edit(16144,'<div id="ordinaryObjectFields">','<div id="ordinaryObjectFields">'+read('pair-panel.html'))
edit(16145,'<div class="row"><label>坐标片','<div class="row" id="chartRow"><label>坐标片')
edit(16153,'每对按 A / B 配对；各对共用上方 R、a、h。最多 8 对。','每对含 A、B 两端，最多 8 对。')
edit(16153,'<button id="addPortalPair"','<button id="copyObject" class="wide">复制所选对象</button><button id="addPortalPair"')
L[16188]="""  const list=[['camera','相机'],...geometry.shapes.map((_,i)=>['mouth'+2*i,'第 '+(i+1)+' 对门']),...sceneObjects.map(o=>[o.id,o.name])];"""
before(16192,"  if(selected.startsWith('mouth')){editSide=Number(selected.slice(5))%2;selected='mouth'+(Number(selected.slice(5))-editSide);}")
for n in [16197,16292]:
    edit(n,"$('objectSelect').value","activeObjectId()")
edit(16197,'let o;',"""let o;const pair=id.startsWith('mouth');$('pairEditor').hidden=!pair;$('chartRow').hidden=pair;
  $('copyObject').disabled=id==='camera'||id==='elasticResult'||!!pendingObject||unitsLocked();
  $('deleteObject').textContent=pair?'删除整对门':'删除对象';""")
edit(16115,'background:#08151f;color:#d7eded','background:#111;color:#ddd')
before(15822,'  saveDraft();')
after(15831,'  selectImported(sceneDocuments[index].name);')
edit(16218,"$('deleteObject').disabled=!body;","$('deleteObject').disabled=!body&&(!pair||geometry.mouths.length===2||unitsLocked());")
edit(16179,"if(id==='camera'||id.startsWith('mouth'))return;", "if(id.startsWith('mouth'))return removePair();if(id==='camera')return;")
edit(16160,'geometry.mouths=next;rebuildObjects();mouthConfigs=JSON.parse(JSON.stringify(next));','applyMouthConfiguration(next);')
edit(16160,'选择两扇门分别修改','分别选择 A、B 端修改')
edit(17067,'07 / 场景、分镜与录制','分镜与录制')
edit(17080,'installScaleEditor();','installWorkspace();')
before(17080,read('workspace.js'))
after(16065," rememberCamera();")
after(16078,"  undoGeometry=null;")
before(14165,"function geometryKey(g){return JSON.stringify([g.R,g.a,g.h,g.mouths]);}")
edit(14165,'const key=JSON.stringify([g.R,g.a,g.h,g.mouths]);','const key=geometryKey(g);')
edit(14169,'root.ProperPortal={','root.ProperPortal={geometryKey,')
edit(16311,'function setScene(data){','function setScene(data,cachedGeometry=null){')
edit(16318,'data.params||{},false','data.params||{},false,cachedGeometry')
edit(16362,'values,preserve=true','values,preserve=true,cachedGeometry=null')
L[16369]="""  const target=restoredGeometry(makeGeometry(next),cachedGeometry);
  if(target!==old)ProperPortal.release(old.proper);
  params=next;geometry=target;camera.geometry=target;"""
edit(17003,'api.clear=()=>','api.clear=({replacingScene=false}={})=>')
edit(17003,'if(baseScene){setScene(baseScene);','if(baseScene){if(!replacingScene)setScene(baseScene);')
edit(17003,'changeTimeScale(0);if(ready){draw();api.live();}','if(!replacingScene){changeTimeScale(0);if(ready){draw();api.live();}}')
edit(16154,"refreshObjectList('camera')","refreshObjectList('mouth0')")
after(16197,"  if(!pair)$('applyObject').disabled=false;")

