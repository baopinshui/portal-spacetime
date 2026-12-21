// Read-only with respect to the Premiere project. Times come from its caption track.
const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert');
const root=path.resolve(__dirname,'../..'),clone=x=>JSON.parse(JSON.stringify(x));
const timing=JSON.parse(fs.readFileSync(path.join(__dirname,'二维类比与光学_字幕对时.json'),'utf8'));
const raw=JSON.parse(fs.readFileSync(path.join(__dirname,'二维类比与光学_默认场景.json'),'utf8'));
const html=fs.readFileSync(path.join(root,'portal_realtime_v3_3.html'),'utf8');
const context=vm.createContext({console});for(const s of [...html.matchAll(/<script([^>]*)>([\s\S]*?)<\/script>/g)].filter(m=>!/x-shader/.test(m[1])).slice(0,-1))vm.runInContext(s[2],context);
const C=context.PortalStudioCore,G=context.PortalGeometry,Camera=context.PortalCamera;
const base=Object.fromEntries(['params','mouths','objects','settings'].map(k=>[k,clone(raw[k])]));
base.settings={...base.settings,timeScale:1,rayMode:0,debug:0,budget:512,step:.06,doppler:false,colorShift:false,exposure:1.5};
function parameters(scene,a,h){const s=clone(scene),delta=a-s.params.a;s.params={R:2,a,h};for(const m of s.mouths)m.center[1]+=delta;return s;}
let scene=parameters(base,.8,.55),current,frame=0;const shots=[],checkpoints=[];
const world=(s,i,p)=>new G(s.paramsWithMouths||{...s.params,mouths:s.mouths}).worldPoint(i,p);
const anglesTo=(p,target)=>{const f=C.unit(C.sub(target,p));return [Math.atan2(-f[0],-f[2])*180/Math.PI,Math.asin(f[1])*180/Math.PI,0];};
function cameraAt(s,chart,q,angles=[0,0,0]){const c=new Camera(new G({...s.params,mouths:s.mouths}),{chart,q});c.stop();const B=C.basis(C.quat(angles));c.E=[B[0],B[1],C.mul(B[2],-1)].map(v=>[0,...v]);c.coordinateTime=0;c.properTime=0;return C.snapshot(c);}
function cameraAngles(){const B=current.E.map(e=>e.slice(1));B[2]=C.mul(B[2],-1);const p=Math.asin(C.clamp(-B[2][1],-1,1)),cp=Math.cos(p);return [Math.abs(cp)>1e-8?Math.atan2(B[2][0],B[2][2]):Math.atan2(-B[0][2],B[0][0]),p,Math.abs(cp)>1e-8?Math.atan2(B[0][1],B[1][1]):0].map(x=>x*180/Math.PI);}
function add(end,id,note,camera,extra={}){
  assert(Number.isInteger(end)&&end>frame);const duration=(end-frame)/60;
  const shot={id,kind:'physics',duration,note,source_start_frame:timing.start_frame+frame,source_end_frame:timing.start_frame+end,camera,...extra};
  if(camera?._timeScale!==undefined){shot.timeScale=camera._timeScale;delete camera._timeScale;}
  if(!camera)shot.camera={mode:'static',controls:[{t:0,velocity:[0,0,0]}]};
  if(extra.scene){scene={...scene,...clone(extra.scene),params:{...scene.params,...extra.scene.params}};if(extra.scene.camera)current=clone(extra.scene.camera);}
  if(!current)current=clone(scene.camera);
  const g=new G({...scene.params,mouths:scene.mouths}),track=C.cameraTrack(current,shot.camera,g,C.mainTime(duration,shot.diagram,shot.timeScale??scene.settings.timeScale));
  current=clone(track.end());
  if(extra.sceneKeys){const last=extra.sceneKeys.at(-1);scene.params={...scene.params,...last.params};if(last.mouths)scene.mouths=clone(last.mouths);}
  checkpoints.push({id,start_frame:frame,end_frame:end,end_camera:clone(current),params:clone(scene.params)});
  shots.push(shot);frame=end;return shot;
}
// All passage shots use a unit scene speed. The shot multiplier fits the
// motion to the subtitle window without altering physical source velocities.
function pulse(distance,axis,duration,start=0,end=duration){const ramp=Math.min(.3,(end-start)/4),rate=Math.abs(distance)/(end-start-ramp),v=axis.map(x=>x*Math.sign(distance)),keys=[];if(start>0)keys.push({t:0,velocity:[0,0,0]});keys.push({t:start*rate,velocity:[0,0,0]},{t:(start+ramp)*rate,velocity:v},{t:(end-ramp)*rate,velocity:v},{t:end*rate,velocity:[0,0,0]});if(end<duration)keys.push({t:duration*rate,velocity:[0,0,0]});return {mode:'static',controls:keys,_timeScale:rate};}
const orientation=(from,to,T)=>({mode:'static',controls:[{t:0,velocity:[0,0,0]}],orientation:[{t:0,angles:from},{t:T,angles:to}]});
function pathCamera(from,to,T,angles0,angles1,control={}){return {mode:'static',chart:0,path:[{t:0,position:from,angles:angles0,...(control.out?{out:control.out}:{})},{t:T,position:to,angles:angles1,...(control.in?{in:control.in}:{})}]};}
const initial=world(scene,0,[1.3,0,scene.params.a+4.8]),near=world(scene,0,[1.3,0,scene.params.a+.5]);
current=cameraAt(scene,0,initial,[0,0,0]);scene.camera=clone(current);const firstScene=clone(scene);
const b=scene.params.a-scene.params.h,R=scene.params.R,a=scene.params.a,h=scene.params.h;
const diagramKeys=[{t:0,expand:0},{t:595/60,expand:0,marker:[1.3,a,-h]},{t:745/60,expand:1,marker:[1.3,a,-h],eye:[3,-6,3.2]},
 {t:1098/60,expand:1,eye:[3,-6,3.2]},{t:1455/60,expand:1,eye:[-3,-5,2.8],angles:[10,-12,0]},
 {t:1732/60,expand:1,eye:[3,-6,3.2],angles:[0,0,0],marker:[1.3,a,-h]},
 {t:1940/60,expand:1,marker:[1.3,b,0]},{t:2115/60,expand:1,marker:[R,b,0],eye:[1,-5,4.2]},
 {t:2328/60,expand:1,marker:[R,b,0],eye:[3,-6,3.2]},{t:2418/60,expand:0}];
const arc=Array.from({length:65},(_,i)=>{const beta=Math.PI/2-i*Math.PI/64;return [R+b*Math.cos(beta),b*Math.sin(beta),0];});
for(const k of diagramKeys)k.zoom=k.expand?1.65:1;
const intro=pathCamera(initial,near,595/60,[0,0,0],[0,0,0]);intro.mode='physical';
add(2418,'01-first-person-and-2d','字幕 51–58：第一视角接近门 A；53 起放大二维图。环绕拍摄揭示两层连接；示意点行进到颈部，橙线标注颈部方向。二维图是固定嵌入的观察，未模拟独立折叠平面。',intro,{diagram:{surfaceStyle:'original',keys:diagramKeys,annotations:[{space:'surface',start:1732/60,end:2115/60,drawDuration:3,color:'#fff498',width:3,points:[[1.3,a,-h],[1.3,b,0],[R,b,0]]},{space:'surface',start:2115/60,end:2328/60,drawDuration:2.5,color:'#ff9145',width:3,points:arc}]}});
add(2683,'02-enter-middle','字幕 59：沿实际接缝进入门的中间。',pulse(.5+Math.PI*h/2,[0,0,1],265/60));
assert.equal(current.state.chart,1);const midX=current.state.q[0];
add(2731,'03-turn-inside','字幕 60 前 0.8 秒：在门中间侧向转头 90°。',orientation(cameraAngles(),[270,0,0],.8));
add(2845,'04-around-inner-rim','沿门框内侧的真实静态选点轨迹转到另一张门面。',pulse(R-midX+Math.PI*b+.25,[0,0,1],114/60));
assert.equal(current.state.chart,2,'Inner-rim traversal must reach the other face');
add(2961,'05-return-same-mouth','从另一张门面退回门 A 的另一侧。',pulse(Math.PI*h/2+.6,[-1,0,0],116/60));
assert.equal(current.state.chart,0);assert(Math.abs(new G({...scene.params,mouths:scene.mouths}).localPoint(0,current.state.q,current.coordinateTime)[2]+a+.6)<.03);
add(3252,'06-multiple-images','字幕 61：平滑转向同一扇门，观察真实光线追踪中的重复像。',orientation(cameraAngles(),anglesTo(current.state.q,world(scene,0,[.7,0,0])),291/60));
const outerPoints=Array.from({length:49},(_,i)=>{const theta=-Math.PI/2+i*Math.PI/48;return [R+a-h*Math.cos(theta),0,h*Math.sin(theta)];});
add(3465,'07-outer-route-diagram','字幕 62：外侧环面路径示意。冻结主视角，标线对应固定 β=0 的径向路径。',null,{diagram:{keys:[{t:0,expand:0},{t:.45,expand:1,marker:outerPoints[0]},{t:3.05,expand:1,marker:outerPoints.at(-1)},{t:3.55,expand:0}],annotations:[{space:'surface',start:.45,end:3.05,drawDuration:2.4,color:'#ff9145',width:3,points:outerPoints}]}});
const outerA=world(scene,0,[R+a+.4,0,0]);
add(3585,'08-approach-outer-rim','字幕 63：从门后绕到门 A 的外侧门框。',pathCamera(current.state.q,outerA,2,cameraAngles(),[90,0,0],{out:world(scene,0,[3.6,0,-1.6]),in:world(scene,0,[3.8,0,-.7])}));
add(3768,'09-outer-A-to-B','沿外侧环面的实际接缝轨迹，从 A 门框来到 B 门框。',pulse(.8+Math.PI*h,[0,0,1],183/60));assert.equal(current.state.chart,0);
function morph(end,id,note,a,h,mouth){const next=parameters(scene,a,h),to=world(next,mouth,[.6,0,a+.6]),T=(end-frame)/60;
  add(end,id,note,pathCamera(current.state.q,to,T,cameraAngles(),mouth?[145,0,0]:[0,0,0]),{kind:'transition',sceneKeys:[{t:0},{t:T,params:next.params,mouths:next.mouths}]});
}
morph(3894,'10-thick-short-transition','字幕 64：非物理布景过渡，a=1.25、h=0.025；平滑重构门与镜头。',1.25,.025,1);
add(4046,'11-thick-short-establish','保持厚外壳与短内通道的对比。',null);
add(4272,'12-short-passage','字幕 65：只在中间 0.8 秒推进；通过内通道仅需约几帧。',pulse(1.2+Math.PI*.025,[0,0,1],226/60,1.15,1.95));assert.equal(current.state.chart,0);
morph(4404,'13-thin-long-transition','字幕 66：非物理布景过渡，a=0.025、h=2.3。',.025,2.3,0);
add(4537,'14-thin-long-establish','保持薄外壳与长内通道的对比。',null);
add(4815,'15-long-passage','字幕 67：真实接缝推进，绝大部分时间在长通道内。',pulse(1.2+Math.PI*2.3,[0,0,1],278/60));assert.equal(current.state.chart,0);
const singularS=2.3*Math.acos(.025/2.3),singularW=2.3*Math.sin(singularS/2.3),singularPoint=[2,0,singularW];
const ring=Array.from({length:49},(_,i)=>[2+.15*Math.cos(i*Math.PI/24),.15*Math.sin(i*Math.PI/24),singularW]);
add(5066,'16-self-intersection','字幕 68：放大自交几何，圆环只用于标出 b=0 奇点位置，不伪装成光线路径。',null,{diagram:{keys:[{t:0,expand:0},{t:.65,expand:1,marker:singularPoint,zoom:.95},{t:251/60,expand:1,marker:singularPoint,zoom:.95}],annotations:[{space:'surface',start:.8,drawDuration:1,end:251/60,color:'#ff9145',width:3,points:ring}]}});
// Shooting from the exact closed orbit floods the image with step-budget
// diagnostics. Keep a visible exterior view; this is an editorial placeholder
// for the bound/fractal close-up, not a claimed visualization of that orbit.
const boundDuration=213/60-.6,edgeView=anglesTo(current.state.q,world(scene,1,[.9,0,0]));
const boundDiagram={keys:[{t:0,expand:1,marker:singularPoint,zoom:.95},{t:.6,expand:0,marker:[2+.025-2.3,0,0],zoom:1}]};
add(5279,'17-bound-context','字幕 69 暂用镜头：缩回几何图后，从门外转向长通道。没有把步数上限条纹当成束缚轨道图；束缚轨道特写仍需另选机位。',orientation(cameraAngles(),edgeView,boundDuration),{diagram:boundDiagram});
add(5557,'18-critical-direction-scan','字幕 70 暂用镜头：从门外缓慢扫视实际光学图像，尚未验证为分形特写。',orientation(cameraAngles(),[edgeView[0]+4,edgeView[1]+2,edgeView[2]],278/60));
add(5635,'19-cover-return','字幕 71 开头：几何图再次放大，覆盖从临界方向返回全景的剪辑点。',null,{diagram:{keys:[{t:0,expand:0},{t:1.3,expand:1,marker:[2+.025-2.3,0,0]}]}});
const finalScene=clone(firstScene),wide=[15,26,30],wideTarget=[2,2,-9];finalScene.camera=cameraAt(finalScene,0,wide,anglesTo(wide,wideTarget));
add(5773,'20-return-to-scene','在全屏图背后重置到全景；缩图后继续连续运动。',null,{scene:finalScene,diagram:{keys:[{t:0,expand:1,R:2,a:.025,h:2.3,marker:[-.275,0,0]},{t:1,expand:0,R:2,a:.8,h:.55,marker:[1.3,.8,-.55]}]}});
const wide2=[10,18,25];add(6165,'21-optics-wrap','字幕 71–72 后半：平滑拉近两门与特征物体，结束光学展示。',pathCamera(current.state.q,wide2,(6165-5773)/60,cameraAngles(),anglesTo(wide2,wideTarget)));
const last=[8,13,20];add(6534,'22-mass-and-motion-lead','字幕 73：缓慢靠近门 B 和长方体底座，接续下一段质量与运动。',pathCamera(current.state.q,last,369/60,cameraAngles(),anglesTo(last,scene.mouths[1].center)));
assert.equal(frame,timing.frames);
const timecode=f=>{const ff=f%60,total=(f-ff)/60,ss=total%60,mm=Math.floor(total/60)%60,hh=Math.floor(total/3600);return [hh,mm,ss,ff].map(x=>String(x).padStart(2,'0')).join(':');};
const document={version:'portal-studio-1',scene:firstScene,timeline:{fps:60,width:1920,height:1080,editorial:{project:timing.project,project_sha256:timing.project_sha256,sequence:timing.sequence,insert_at_frame:timing.start_frame,insert_at_timecode:timecode(timing.start_frame),out_frame_exclusive:timing.end_frame,out_timecode_exclusive:timecode(timing.end_frame),duration_frames:timing.frames,caption_range:[51,73],captions:timing.captions,notes:['所有镜头使用片段本地时间，从 0 开始；导出后放在工程 00:03:55:52，结束边界 00:05:44:46。','字幕由原工程叠加，JSON 不重复烧录字幕。','全屏几何图覆盖返回全景的剪辑点，其余空间运动使用连续路径或接缝输运。','两层折叠文字使用固定嵌入的环绕观察示意；当前程序不支持把上下平面独立折叠。','字幕 69–70 的束缚轨道/分形特写尚未完成，暂用门外转向和扫视实际光学画面。精确束缚轨道机位试拍产生大量追踪上限条纹，未用于交付分镜。','穿门镜头使用单位静态选点速度，通过 shot.timeScale 对齐字幕节奏；影片和几何图时间不随倍率改变。']},shots}};
C.normalizeDocument(document,firstScene);
fs.writeFileSync(path.join(__dirname,'二维类比与光学.json'),JSON.stringify(document,null,2));
fs.writeFileSync(path.join(__dirname,'二维类比与光学_镜头检查.json'),JSON.stringify(checkpoints,null,2));
const csv=['字幕屏,工程入点,工程出点,片段起始帧,片段结束帧,字幕'];for(const c of timing.captions)csv.push([c.screen,timecode(c.start_frame),timecode(c.end_frame),c.local_start_frame,c.local_end_frame,'"'+c.text.replaceAll('"','""')+'"'].join(','));
fs.writeFileSync(path.join(__dirname,'二维类比与光学_对时.csv'),'\ufeff'+csv.join('\r\n'));
console.log({shots:shots.length,frames:frame,seconds:frame/60,in:timecode(timing.start_frame),out:timecode(timing.end_frame)});
