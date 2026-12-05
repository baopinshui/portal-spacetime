window.startDiameter=(prev)=>{
  cancelAnimationFrame(raf);paused=true;studioExportSize=[1920,1080];resize();
  const C=PortalStudioCore,g=geometry,prior=prev.timeline.shots[0],tr=C.cameraTrack(prev.scene.camera,prior.camera,g,prior.duration),end=tr.end(),origin=g.localPoint(1,end.state.q,end.coordinateTime);
  const B=1, a=g.a,h=g.h,R=g.R,smooth=(v)=>C.ease(C.clamp(v,0,1));
  const start=end.coordinateTime;
  const forward=g.worldVector(B,[0,0,-1]),up=g.worldVector(B,[0,1,0]);
  const shape=(st,side,t)=>{
    if(st.chart===0){
      const local=g.gluingVector(side,g.localPoint(side,st.q,t),true);
      if(Math.abs(local[1])>1e-7)throw Error('Ray left horizontal plane');
      return [local[0],local[2],side?h:-h,0,0,side?1:-1];
    }
    if(st.chart<=2){
      const [x,y,s]=st.q,d=st.chart===1?1:-1;
      if(Math.abs(y)>1e-7)throw Error('Throat left plane');
      const theta=s/h;
      return [x,d*g.bAt(s),h*Math.sin(theta),0,-d*Math.cos(theta),Math.sin(theta)];
    }
    const [s,beta,phi]=g.canonical(st).q,theta=s/h,b=g.bAt(s),sign=Math.cos(phi)>=0?1:-1;
    if(Math.abs(Math.sin(phi))>1e-7)throw Error('Rim left plane');
    return [sign*(R+b*Math.cos(beta)),b*Math.sin(beta),h*Math.sin(theta),-sign*Math.cos(beta)*Math.cos(theta),-Math.sin(beta)*Math.cos(theta),Math.sin(theta)];
  };
  const out=document.createElement('canvas');out.width=1920;out.height=1080;const ctx=out.getContext('2d');
  const begin=end.coordinateTime;
  const initial=structuredClone(prev.scene.camera);
  initial.state.q=g.worldPoint(0,[0,0,6.3],begin);
  initial.coordinateTime=begin+503/60;initial.properTime=initial.coordinateTime;
  const replay=C.cameraTrack(initial,prior.camera,g,prior.duration);
  const last=replay.sample(967/60), t0=last.coordinateTime;
  const localStart=g.localPoint(B,last.state.q,t0);
  const capRadius=a-h,capLength=Math.PI*capRadius;
  const halfway=2*R+capLength,lap=2*halfway;
  const cue=(n,lo,hi)=>smooth((n-lo)/(hi-lo));
  const lerp=(x,y,t)=>x+(y-x)*t;
  const mix=(x,y,t)=>x.map((v,i)=>lerp(v,y[i],t));
  const scale=.34/a,midZ=-.35+.68*(.35+.5*(.045-.4+.045+23.7));
  const world=p=>[1-scale*p[0],16.36-scale*p[1],midZ+scale*p[2]];
  const localAxis=axis=>g.gluingVector(B,g.localVector(B,axis),true);
  const rightSign=Math.sign(localAxis(last.E[0].slice(1))[0]);
  const upSign=Math.sign(localAxis(last.E[1].slice(1))[1]);
  const travel=[0.0, 1.3218673e-05, 5.2530687e-05, 0.000117420031, 0.000207370697, 0.000321866676, 0.000460391959, 0.000622430536, 0.000807466399, 0.001014983538, 0.001244465943, 0.001495397607, 0.001767262519, 0.002059544671, 0.002371728053, 0.002703296657, 0.003053734473, 0.003422525491, 0.003809153704, 0.004213103101, 0.004633857674, 0.005070901413, 0.005523718309, 0.005991792354, 0.006474607537, 0.00697164785, 0.007482397284, 0.00800633983, 0.008542959477, 0.009091740218, 0.009652166043, 0.010223720943, 0.010805888908, 0.01139815393, 0.012, 0.012707049042, 0.013612809513, 0.014713595202, 0.016005719896, 0.017485497383, 0.019149241452, 0.02099326589, 0.023013884486, 0.025207411027, 0.027570159303, 0.0300984431, 0.032788576207, 0.035636872412, 0.038639645503, 0.041793209268, 0.045093877495, 0.048537963973, 0.052121782488, 0.055841646831, 0.059693870787, 0.063674768147, 0.067780652697, 0.072007838225, 0.07635263852, 0.080811367371, 0.085380338564, 0.090055865888, 0.094834263131, 0.099711844081, 0.104684922527, 0.109749812255, 0.114902827056, 0.120140280715, 0.125458487022, 0.130853759765, 0.136322412731, 0.141860759709, 0.147465114486, 0.153131790852, 0.158857102593, 0.164637363499, 0.170468887356, 0.176347987954, 0.18227097908, 0.188234174522, 0.194233888069, 0.200266433508, 0.206328124627, 0.212415275216, 0.21852419906, 0.22465120995, 0.230792621672, 0.236944748015, 0.243103902767, 0.249266399716, 0.255428552651, 0.261586675358, 0.267737081627, 0.273876085245, 0.28, 0.286226668583, 0.292673143098, 0.299334551458, 0.306206021574, 0.313282681357, 0.320559658719, 0.32803208157, 0.335695077823, 0.343543775389, 0.35157330218, 0.359778786106, 0.368155355079, 0.376698137011, 0.385402259812, 0.394262851395, 0.403275039671, 0.412433952552, 0.421734717947, 0.43117246377, 0.440742317932, 0.450439408343, 0.460258862916, 0.470195809562, 0.480245376191, 0.490402690717, 0.500662881049, 0.5110210751, 0.52147240078, 0.532011986002, 0.542634958677, 0.553336446716, 0.56411157803, 0.574955480532, 0.585863282131, 0.596830110741, 0.607851094272, 0.618921360635, 0.630036037743, 0.641190253506, 0.652379135836, 0.663597812644, 0.674841411842, 0.686105061342, 0.697383889053, 0.708673022889, 0.719967590761, 0.731262720579, 0.742553540255, 0.753835177702, 0.765102760829, 0.776351417549, 0.787576275773, 0.798772463412, 0.809935108378, 0.821059338582, 0.832140281936, 0.843173066351, 0.854152819739, 0.86507467001, 0.875933745077, 0.88672517285, 0.897444081242, 0.908085598163, 0.918644851525, 0.92911696924, 0.939497079219, 0.949780309373, 0.959961787613, 0.970036641852, 0.98, 0.989914278112, 0.999844767429, 1.009790908644, 1.019752142448, 1.029727909533, 1.039717650591, 1.049720806314, 1.059736817395, 1.069765124526, 1.079805168397, 1.089856389702, 1.099918229132, 1.10999012738, 1.120071525137, 1.130161863096, 1.140260581947, 1.150367122385, 1.1604809251, 1.170601430784, 1.18072808013, 1.190860313829, 1.200997572574, 1.211139297056, 1.221284927968, 1.231433906001, 1.241585671849, 1.251739666201, 1.261895329751, 1.272052103191, 1.282209427213, 1.292366742508, 1.302523489769, 1.312679109687, 1.322833042956, 1.332984730266, 1.343133612309, 1.353279129779, 1.363420723366, 1.373557833763, 1.383689901662, 1.393816367754, 1.403936672733, 1.414050257289, 1.424156562115, 1.434255027903, 1.444345095345, 1.454426205133, 1.464497797959, 1.474559314514, 1.484610195492, 1.494649881583, 1.504677813481, 1.514693431876, 1.524696177462, 1.534685490929, 1.544660812971, 1.554621584279, 1.564567245544, 1.57449723746, 1.584411000718, 1.59430797601, 1.604187604028, 1.614049325465, 1.623892581011, 1.63371681136, 1.643521457202, 1.653305959231, 1.663069758139, 1.672812294616, 1.682533009356, 1.69223134305, 1.70190673639, 1.711558630069, 1.721186464778, 1.730789681209, 1.740367720054, 1.749920022006, 1.759446027757, 1.768945177997, 1.778416913421, 1.787860674718, 1.797275902582, 1.806662037704, 1.816018520777, 1.825344792493, 1.834640293542, 1.843904464619, 1.853136746414, 1.862336579619, 1.871503404927, 1.88063666303, 1.889735794619, 1.898800240387, 1.907829441025, 1.916822837226, 1.925779869682, 1.934699979084, 1.943582606125, 1.952427191496, 1.961233175891, 1.97, 1.978693733786, 1.987284826178, 1.995779286315, 2.004183123337, 2.012502346385, 2.020742964599, 2.028910987119, 2.037012423085, 2.045053281637, 2.053039571915, 2.060977303059, 2.06887248421, 2.076731124508, 2.084559233093, 2.092362819104, 2.100147891683, 2.107920459969, 2.115686533102, 2.123452120223, 2.131223230471, 2.139005872987, 2.14680605691, 2.154629791382, 2.162483085542, 2.17037194853, 2.178302389487, 2.186280417552, 2.194312041866, 2.202403271568, 2.210560115799, 2.2187885837, 2.22709468441, 2.235484427069, 2.243963820817, 2.252538874795, 2.261215598143, 2.27, 2.278776633678, 2.287434158128, 2.295984740954, 2.304440549758, 2.312813752142, 2.321116515709, 2.329361008062, 2.337559396803, 2.345723849536, 2.353866533862, 2.361999617385, 2.370135267706, 2.378285652429, 2.386462939157, 2.394679295491, 2.402946889035, 2.411277887392, 2.419684458163, 2.428178768951, 2.43677298736, 2.445479280992, 2.454309817449, 2.463276764334, 2.47239228925, 2.481668559799, 2.491117743584, 2.500752008208, 2.510583521273, 2.520624450382, 2.530886963137, 2.541383227142, 2.552125409999, 2.56312567931, 2.574396202678, 2.585949147706, 2.597796681997, 2.609950973152, 2.622424188776, 2.635228496469, 2.648376063836, 2.661879058478, 2.675749647999, 2.69, 2.705116211463, 2.721539219902, 2.739213453722, 2.758083341329, 2.778093311127, 2.799187791522, 2.821311210918, 2.844407997721, 2.868422580335, 2.893299387166, 2.918982846618, 2.945417387097, 2.972547437007, 3.000317424754, 3.028671778743, 3.057554927378, 3.086911299065, 3.116685322208, 3.146821425213, 3.177264036485, 3.207957584429, 3.238846497449, 3.269875203952, 3.30098813234, 3.332129711021, 3.363244368399, 3.394276532878, 3.425170632864, 3.455871096762, 3.486322352977, 3.516468829914, 3.546254955978, 3.575625159574, 3.604523869106, 3.632895512981, 3.660684519603, 3.687835317377, 3.714292334707, 3.74, 3.76568650441, 3.792059727581, 3.819033630645, 3.846522174739, 3.874439320997, 3.902699030554, 3.931215264545, 3.959901984104, 3.988673150366, 4.017442724466, 4.046124667539, 4.074632940719, 4.102881505142, 4.130784321942, 4.158255352253, 4.185208557212, 4.211557897951, 4.237217335607, 4.262100831314, 4.286122346207, 4.30919584142, 4.331235278088, 4.352154617347, 4.37186782033, 4.390288848173, 4.407331662011, 4.422910222977, 4.436938492208, 4.449330430837, 4.46, 4.469748568677, 4.479390054937, 4.488857243545, 4.498082919267, 4.50699986687, 4.515540871119, 4.523638716779, 4.531226188618, 4.538236071401, 4.544601149893, 4.550254208862, 4.555128033071, 4.559155407289, 4.56226911628, 4.56440194481, 4.565486677646];
  function stage(n){
    const time=t0+n/60,approach=(localStart[2]-a+g.L)*(1-cue(n,0,288));
    const along=travel[Math.max(0,Math.min(n-1046,travel.length-1))];
    const outDistance=(3.8-a+g.L)*cue(n,1476,1590);
    let state,tangent,normal,vertical,face=1;
    const map=v=>g.worldVector(B,g.gluingVector(B,v));
    if(approach>g.L || outDistance>g.L){
      face=outDistance>g.L?-1:1;
      const z=face*(a+Math.max(approach,outDistance)-g.L);
      state={chart:0,pair:0,q:g.worldPoint(B,[0,0,z],time)};
      tangent=map([face,0,0]);normal=map([0,0,face]);vertical=map([0,1,0]);
    }else if(along>R && along<R+capLength){
      const beta=Math.PI/2-(along-R)/capRadius;
      state={chart:3,pair:0,q:[0,beta,0]};
      tangent=[0,-1,0];normal=[1,0,0];vertical=[0,0,1];
    }else{
      face=along>=R+capLength?-1:1;
      state={chart:face===1?1:2,pair:0,q:[face===1?along:halfway-along,0,Math.max(approach,outDistance)]};
      tangent=[face,0,0];normal=[0,0,1];vertical=[0,1,0];
    }
    const theta=Math.PI*(.5*cue(n,304,447)+.5*cue(n,1431,1489)+cue(n,1530,1618));
    const forward=tangent.map((v,i)=>Math.sin(theta)*v-Math.cos(theta)*normal[i]);
    const right=tangent.map((v,i)=>rightSign*(Math.cos(theta)*v+Math.sin(theta)*normal[i]));
    const snap={state,U:[1,0,0,0],E:[[0,...right],[0,...vertical.map(v=>v*upSign)],[0,...forward]],coordinateTime:time,properTime:last.properTime+n/60,mode:'static'};
    return {snap,along,outDistance};
  }
  function lens(n){
    // Interpolate focal length logarithmically for an even optical zoom.
    const rad=Math.PI/360;
    const span=Math.log(Math.tan(97*rad))+
      Math.log(Math.tan(15*rad)/Math.tan(97*rad))*cue(n,304,450)+
      Math.log(Math.tan(.038*rad)/Math.tan(15*rad))*cue(n,755,995)+
      Math.log(Math.tan(97*rad)/Math.tan(.038*rad))*cue(n,1046,1160);
    return 2*Math.atan(Math.exp(span))*180/Math.PI;
  }
  function trace(s,fov,n){
    const receiver=shape(s.state,B,s.coordinateTime),rays=[],stats=[];
    for(let i=0;i<15;i++){
      const pixel=(i-7)/7;
      const angle=lerp(pixel*47*Math.PI/180,Math.atan(pixel*Math.tan(fov*Math.PI/360)),cue(n,0,75));
      let st=s.state,t=s.coordinateTime,m=B,k=[-1,...s.E[2].slice(1).map((x,j)=>Math.cos(angle)*x+Math.sin(angle)*s.E[0][j+1])];
      const line=[];let rimSteps=0,sections=0,oldChart=st.chart;
      const centerOrbit=i===7 && n>=447 && n<=1431;
      const limit=centerOrbit?Math.ceil(lap/.025):Math.ceil((2.35*lap+4)/.025);
      for(let j=0;j<=limit;j++){
        if(st.pair&&st.chart!==0)break;
        const p=shape(st,m,t);
        if(Math.abs(p[0])>3.45||p[1]<-4.35||p[1]>6.84)break;
        line.push([...p,j*.025,st.chart]);
        if(st.chart>=3)rimSteps++;
        if((st.chart===1||st.chart===2)&&oldChart>=3)sections++;
        oldChart=st.chart;
        const next=g.advance4(st,t,k,.025);
        if(!next.ok)throw Error('ray '+i+' step '+j+' '+next.reason);
        if(next.state.chart===0&&st.chart!==0){
          const norm=i=>Math.hypot(...g.localPoint(i,next.state.q,next.time));
          m=norm(0)<norm(1)?0:1;
        }
        st=next.state;t=next.time;k=next.k;
      }
      let closure=null;
      if(centerOrbit){
        const p=shape(s.state,B,s.coordinateTime);
        closure=Math.hypot(...line.at(-1).slice(0,3).map((x,i)=>x-p[i]));
        if(closure>.052)throw Error('Waist trace did not return to the observer '+n+' '+closure);
      }
      rays.push(line);stats.push([rimSteps,sections,closure]);
    }
    const front=rays[7][1].slice(0,3).map((v,j)=>v-receiver[j]);
    return {rays,receiver,front,a,h,R,stats};
  }
  function diagram(n,rec){
    const approach=cue(n,0,296),close=cue(n,540,734),back=cue(n,1046,1225),leave=cue(n,1435,1624);
    const initialAim=[.34,.145+.46*(localStart[2]-.18),-.55*h];
    const initialEye=[initialAim[0]-6.26*Math.cos(.089),initialAim[1]-6.26*Math.sin(.089),initialAim[2]-6.26*Math.tan(44*Math.PI/180)];
    let aim=mix(initialAim,[.12,0,0],approach),eye=mix(initialEye,[-.48,-.12,-5.10],approach);
    // Hold the horizontal diameter and stay below the paper, facing its inner rim.
    aim=mix(aim,[.56,.01,0],close);eye=mix(eye,[-.04,-.16,-3.56],close);
    aim=mix(aim,[.62+.34*rec[0],0,0],back);
    eye=mix(eye,[-.56+.32*rec[0],-.10,-3.92],back);
    const finalAim=[.34,.46*rec[1],-.55*h];
    const finalEye=[finalAim[0]-5.75*Math.cos(.089),finalAim[1]-5.75*Math.sin(.089),finalAim[2]-5.75*Math.tan(43*Math.PI/180)];
    return {eye:world(mix(eye,finalEye,leave)),target:world(mix(aim,finalAim,leave)),fov:62};
  }
  window.rayPanel=trace(last,97,0);
  window.diameterFrame=n=>{
    const {snap,along}=stage(n),fov=lens(n),desk=rayDesk.contentWindow;
    C.install(camera,n===0?last:snap);settings.fov=fov;
    draw({rect:[0,0,960,1080],origin:[0,0],size:[960,1080]},true);
    ctx.drawImage(canvas,0,0,960,1080,0,0,960,1080);
    const data=trace(n===0?last:snap,fov,n);
    desk.followCamera=diagram(n,data.receiver);desk.flowTime=(1380+n)/60;
    desk.markOpacity=1;
    const cam=desk.followCamera.eye;
    desk.eyeOnPaper=[(1-cam[0])/scale,(16.36-cam[1])/scale,(cam[2]-midZ)/scale];
    desk.orbitAccent=cue(n,420,470)*(1-cue(n,1175,1260));
    desk.setRayGeometry(data);
    ctx.drawImage(desk.paintDiameter((1380+n)/60),960,0);
    ctx.fillStyle='#f5f5f0';ctx.fillRect(958,0,4,1080);
    window.frameDiagnostics={n,chart:snap.state.chart,q:snap.state.q,fov,along,center:data.stats[7],rightSign,upSign};
    return out.toDataURL('image/jpeg',.975).split(',')[1];
  };
  return {localStart,rightSign,upSign,lap,duration:1628};
};
