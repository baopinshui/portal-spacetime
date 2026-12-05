from pathlib import Path
d=Path('tmp/thin-deep-flip');p=Path('tmp/orbit-back-follow')
oldname='第二节_厚门框零内长_分面跟拍.mp4';newname='第二节_薄门面与固有长度_翻纸环绕.mp4'
def src(n):return (p/n).read_text('utf-8-sig')
def put(n,s):(d/n).write_text(s,'utf8')
for n in ['insert.jsx','check.jsx']:
 s=(Path('tmp/thick-zero-orbit')/n).read_text('utf-8-sig').replace('26294','26836').replace('25535','26294').replace('26300','26840').replace('24962','25534').replace('第二节_厚门框零内长_等半径环绕.mp4',newname).replace('第二节_从外缘穿过门框_B到A.mp4',oldname)
 put(n,s)
s=src('render.cjs')
start=s.index('check?[');end=s.index(']:Array',start)
s=s[:start]+'check?[0,40,80,115,150,185,220,263,300,345,360,378,395,414,431,445,460,480,520,541'+s[end:]
put('render.cjs',s)
s=src('frames.jsx').replace('tmp/orbit-back-follow','tmp/thin-deep-flip');i=s.index('frames=[');j=s.index('];for',i);put('frames.jsx',s[:i]+'frames=[26293,26294,26409,26557,26672,26708,26739,26835'+s[j:])
s=src('desk.js').replace('/a+', '/.6+').replace('/a,','/.6,')
# Ray and marker coordinates are now in fixed units independent of aperture width.
s=s[:s.index('    if(mode===3){')]+'''    window.paperState.lift=23.7;
'''+s[s.index('    if(window.followCamera)'):]
put('desk.js',s)
s=src('desk.html')
s=s.replace('const R=params.R/params.a,h=params.h/params.a,X=(3.5+5*(params.a-.3))/params.a,Y=4.5/params.a,','const R=params.R/.6,h=params.h/.6,w=params.a/.6,X=5/.6,Y=4.5/.6,')
s=s.replace('return {R,h,X,Y,perimeter,rim,path,','return {R,h,w,X,Y,perimeter,rim,path,')
s=s.replace('const {X,Y,R,h}=g,data','const {X,Y,R,h,w}=g,data')
s=s.replace('[-R-1,0]','[-R-w,0]').replace('[-R-Math.cos(a),Math.sin(a)]','[-R-w*Math.cos(a),w*Math.sin(a)]').replace('columns.push([x,1])','columns.push([x,w])').replace('[R+Math.sin(a),i===40?0:Math.cos(a)]','[R+w*Math.sin(a),i===40?0:w*Math.cos(a)]').replace('g.rim(turn,1-h*sn)','g.rim(turn,w-h*sn)')
s=s.replace('next=[params.R/params.a,params.h/params.a]','next=[params.R,params.a,params.h]')
s=s.replace("const names='receiverSheet", "const names='pageFlip throatWidth nearCut receiverSheet")
s=s.replace('uniform vec4 lens,stock;', '''uniform vec4 lens,stock;
uniform float pageFlip;
vec3 flipVec(vec3 v){float c=cos(pageFlip),s=sin(pageFlip);return vec3(v.x,c*v.y+s*v.z,-s*v.y+c*v.z);}''')
# Physical center of rotation is shared by all rendered geometry, arrowheads, and the triangle.
s=s.replace('  if(sliceMode!=0 && (kind==1||kind==2)){','''  if(kind!=0){
    vec3 pivot=vec3(1.,15.34,7.8372);
    world=pivot+flipVec(world-pivot);
    if(kind!=6)N=flipVec(N);
  }
  if(sliceMode!=0 && (kind==1||kind==2)){''')
s=s.replace('vec3 dir=normal*vec3(-1.,-1.,1.);','vec3 dir=flipVec(normal*vec3(-1.,-1.,1.));')
s=s.replace('uniform vec4 stock;','uniform vec4 stock;uniform float throatWidth,nearCut;')
s=s.replace('  bool upper=unscaledPaper.z','  if((kind==1||kind==2||kind==6) && unscaledPaper.x<nearCut)discard;\n  bool upper=unscaledPaper.z')
s=s.replace('float edge=rr-1.,aa=', 'float edge=abs(rr-throatWidth),aa=')
s=s.replace('    gl.uniform4f(U.stock,g.R', '''    gl.uniform1f(U.nearCut,window.nearCut??-100);
    gl.uniform1f(U.pageFlip,window.pageFlip||0);
    gl.uniform1f(U.throatWidth,g.w);
    gl.uniform4f(U.stock,g.R''')
s=s.replace('const shadowKey=[next,','const shadowKey=[next,window.pageFlip,window.nearCut,')
put('desk.html',s)
s=src('orbit.js').replace('(1628+572)/60','(1628+572+759)/60').replace('frames=759','frames=542').replace('3.48+5*(a-.3)','4.98')
s=s.replace('const heading=g.gluingVector(s.side,g.localVector(s.side,s.E[2].slice(1)),true);\n    const front=[heading[0],heading[2],0];', '''let front;
    if(s.state.chart===0){const v=g.gluingVector(s.side,g.localVector(s.side,s.E[2].slice(1)),true);front=[v[0],v[2],0];}
    else{const v=s.E[2].slice(1),th=s.state.q[2]/h;front=[v[0],-Math.sin(th)*v[2],Math.cos(th)*v[2]];}''')
i=s.index('  const first=');j=s.index('    PortalStudioCore.install',i)
s=s[:i]+'''  const alpha0=95*Math.PI/180, deep=.6, innerLen=Math.PI*deep;
  const entry=R*(alpha0+Math.PI), total=2*Math.PI*R+innerLen;
  const pivot=[1,15.34,7.8372];
  function spinWorld(v,angle){
    const c=Math.cos(angle),sn=Math.sin(angle),y=v[1]-pivot[1],z=v[2]-pivot[2];
    return [v[0],pivot[1]+c*y+sn*z,pivot[2]-sn*y+c*z];
  }
  window.orbitFrame=n=>{
    const change=ease(n/204),nextA=deep*(1-change),nextH=deep*change;
    if(params.a!==nextA||params.h!==nextH){
      window.ballSize=0;setParameters({R,a:nextA,h:nextH},false);g=geometry;a=g.a;h=g.h;
    }
    const distance=total*lap(n/(frames-1));
    const inside=distance>=entry && distance<entry+innerLen;
    const fromB=distance<entry,side=fromB?1:inside?(distance-entry<innerLen/2?1:0):0;
    const theta=inside?-Math.PI:alpha0-(distance-(fromB?0:innerLen))/R;
    const fx=-Math.cos(theta),fz=-Math.sin(theta),x=R+R*Math.cos(theta);
    const time=clock0+n/60,handed=fromB?1:-1;
    let actual;
    if(inside){
      const axial=g.L-(distance-entry);
      actual={state:{chart:2,pair:0,q:[0,0,axial]},side,E:[[0,0,0,1],[0,0,1,0],[0,1,0,0]]};
    }else{
      const local=[x,0,handed*(a+R*Math.sin(theta))];
      if(Math.hypot(Math.max(0,Math.abs(x)-R),local[2])+1e-8<a)throw Error('Outside path entered solid');
      const map=v=>g.worldVector(side,g.gluingVector(side,[v[0],v[1],handed*v[2]]));
      actual={state:{chart:0,pair:0,q:g.worldPoint(side,g.gluingVector(side,local),time)},side,
        E:[map([fz,0,-fx]),map([0,1,0]),map([fx,0,fz])].map(v=>[0,...v])};
    }
    Object.assign(actual,{mode:'static',coordinateTime:time,properTime:time,U:[1,0,0,0]});
'''+s[j:]
i=s.index('    const broad=');j=s.index('    desk.markOpacity',i)
s=s[:i]+'''    const flip=Math.PI*ease(n/205);
    const follow=ease(n/216), close=ease((n-270)/90)*(1-ease((n-465)/72));
    const point=[rec[0],rec[1],-rec[2]];
    const startEye=[point[0]-4.55,point[1]-.53,-4.2];
    const startAim=[.70*point[0],.60*point[1],0];
    const normalZ=point[2];
    // A side view through a moving longitudinal cutaway reveals both sheets
    // and the half-cylinder in between when their exterior slot closes.
    const eyeOnPaper=[mix(startEye[0],point[0]-mix(4.5,2.95,close),follow),
      mix(startEye[1],point[1]+mix(-1.2,-.92,close),follow),
      mix(startEye[2],mix(-3.3,normalZ-.48,close),follow)];
    const lookAt=[mix(startAim[0],.76*point[0]+.16,follow),
      mix(startAim[1],mix(.55*point[1],point[1]*.85,close),follow),normalZ*.78*follow];
    desk.nearCut=mix(-10,-.58,close)/.6;
    desk.pageFlip=flip;
    desk.followCamera={eye:spinWorld(world(eyeOnPaper),flip),target:spinWorld(world(lookAt),flip),fov:62};
    desk.eyeOnPaper=eyeOnPaper;desk.flowTime=(3580+759+n)/60;desk.activeSide=eyeOnPaper[2]<0?1:0;
'''+s[j:]
s=s.replace('const data=trace(actual,97,n), rec=data.receiver;','const data=trace(actual,97,n), rec=data.receiver;')
s=s.replace('{n,a,h,rays:data.rays.length,theta,side,eyeOnPaper,rayAudit:desk.rayAudit,rad,clearance,x,z:local[2],fov:settings.fov}', '{n,a,h,flip,distance,side,chart:actual.state.chart,position:actual.state.q,eye:desk.followCamera.eye,rays:data.rays.length,rayAudit:desk.rayAudit}')
put('orbit.js',s)
