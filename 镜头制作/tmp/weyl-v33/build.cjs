const fs=require('fs'),path=require('path');
const src=fs.readFileSync('portal_realtime_v3_3.html','utf8').replace(/\r/g,'');
const rows=src.split('\n'),take=(a,b)=>rows.slice(a-1,b).join('\n'),file=n=>fs.readFileSync(path.join(__dirname,n),'utf8').replace(/\r/g,'');
const header=[take(7337,7344).split('>')[1],take(7351,7353),take(7355,7366),take(7373,7374),
  'uniform float uCamTime,uBeta,uGamma,uLogRuler;\nuniform bool uMarkers;',
  take(7502,7545),take(7558,7623),
  // A plane is part of our flat chart. If we enter the convex disk there,
  // the exterior half-torus has no other entering root.
  '  if(f0< -ep)return FAR;',take(7624,7631).replace('return max(planeT,0.)/speed;', 'return FAR;'),
  take(7632,7705),take(7912,7954),take(7973,7995),take(7997,8001).replace('uCurveQuery!=0||',''),
  take(8267,8312), 'uniform int uObjectCount;',take(8322,8323),take(8334,8409),
  '    return rayScale*(uRayMix==0.?-K.x:length(K.yzw))*restEnergy;',
  '  }',
  '  return rayScale*(uRayMix==0.?mdot4(K,U):length(K.yzw)*U.x+dot(K.yzw,U.yzw));',
  take(8413,8443).replace('float objectReadingOffset=0.,nearestReading;', 'float nearestReading;').replace('bool nearestAttached=false;vec4 nearestAttachedU;float nearestAttachedGlyph=0.;',''),
  take(8444,8447), '  nearestRow=row;nearestReading=reading*uInvC;',take(8450,8512),take(8520,8537).replace('nearestAttached?nearestAttachedGlyph:','').replace('nearestAttached?nearestAttachedU:',''),
  file('trace.glsl'),
  take(8640,8658),file('main.glsl')].join('\n').replace('uInvC,uEpochSeconds','uInvC').replace('uDebug,uRootSteps','uDebug').replace('uStep,uGround,uSceneScale,uTint','uStep,uSceneScale')
.replace('.35*quality','.185*quality').replace('.28*quality/max','.145*quality/max');
fs.writeFileSync(path.join(__dirname,'weyl.frag'),header);
let html=src;
function change(from,to){if(html.split(from).length!==2)throw Error('not unique: '+from.slice(0,90));html=html.replace(from,()=>to);}
function line(n,txt){change(take(n,n),txt)}
function insert(n,txt){line(n,txt+'\n'+take(n,n))}
function patch(n,from,to){if(!rows[n-1].includes(from))throw Error('missing '+n+from);line(n,rows[n-1].replace(from,to))}
insert(7330,'<script id="weylShader" type="x-shader/x-fragment">'+header+'\n</script>');
change('扁圆盘传送门 v3.3 · 运动门与固有时钟','Weyl 传送门 · v3.3 实验版');
change("const VERSION='disc-portal-unified-3.13.0';","const VERSION='disc-portal-3.3-weyl';\nconst weylMode=new URLSearchParams(location.search).get('model')!=='classic';");
patch(14901,"finite:'fragmentShader'","weyl:'weylShader',finite:'fragmentShader'");
patch(16500,'unifiedStages=[',"unifiedStages=weylMode?['weyl']:[" );
patch(16501,'if(proper','if(!weylMode&&proper');
patch(16496,'return geometry',"return weylMode?'weyl':geometry");
patch(16434,'submit=null){','submit=null){\n  if(weylMode)return weylDraw(passProgram,passLocations,view);');
patch(16722,'materialDraw(view);','if(weylMode)drawPass(properProgram,properLocations,view);else materialDraw(view);');
patch(16729,'input={}){','input={}){\n if(weylMode)return weylAdvance(dt,input);');
patch(16408,'syncLightPathHint();','if(weylMode)return weylHUD();syncLightPathHint();');
patch(14845,'smooth=true){','smooth=true){if(weylMode)return weylLightSpeed(c);');
patch(14844,'if(!$','if(weylMode&&$(\'lightSpeed\')){$(\'lightSpeed\').value=lightC();$(\'lightLock\').textContent="改变光速时，小门仍以 0.1 m/s 运动。";return;}if(!$');
patch(16120,'if(!geometry','if(weylMode){$(\'raySpaceDifference\').hidden=false;return;}if(!geometry');
patch(16355,'which=0){','which=0){\n  if(weylMode&&camera)return weylView(0);');
patch(16808,'(data){','(data){\n  if(weylMode)return weylCamera(data);');
patch(16805,'return {version:', 'return {...(weylMode?{weyl:weylState()}:{}),version:');
change('camera:{mode:camera.mode,state:{pair:camera.state.pair||0,chart:camera.state.chart,q:camera.state.q.slice(),thinContact:', 'camera:{...(weylMode?{chartScale:wx.S,referenceSeconds:weylState().referenceSeconds}:{}),mode:camera.mode,state:{pair:camera.state.pair||0,chart:camera.state.chart,q:camera.state.q.slice(),thinContact:');

for(const n of [12513,12621])patch(n,'use(this.rimToFace','if(options.stopAtInner)return {...result(true),innerSide:side};use(this.rimToFace');

patch(16395,"'每一刻选择当地静止观者。按键改变位置，局部速度始终为零。'", "weylMode?'沿用出发时的静止标架，松键停止移动。β 表示相对当前坐标片的速度。按 X 改选当地静止观者。':'每一刻选择当地静止观者。按键改变位置，局部速度始终为零。'");
insert(17162,file('weyl.js'));
line(17162,"if(weylMode){installUnitsControls();installWeyl();}else{"+rows[17161]+"installModelLink();}");
patch(17163,'syncParameters();','if(!weylMode)syncParameters();');
fs.writeFileSync('portal_realtime_v3_3_weyl.html',html);


