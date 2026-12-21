from pathlib import Path
w=Path(__file__).resolve().parent
p=w.parents[1]/'Weyl-3+1D.html'
s=(w/'source.html').read_text('utf8')
def change(a,b):
 global s
 if s.count(a)!=1:raise Exception((a,s.count(a)))
 s=s.replace(a,b)
def block(a,b,repl):
 global s
 i=s.index(a);j=s.index(b,i+len(a));s=s[:i]+repl+s[j:]
change('Weyl 尺度柱 · 3+1D','Weyl 尺度柱 · 8 m 封闭房间')
block('  <div class="row"><label for="shape"','  <div class="buttonRow"><button id="plus"', '''  <div class="switches"><label><input type="checkbox" id="desk" checked>绿板书桌</label><button class="mini" data-view="5">桌面近景 · 6</button></div>
''')
change('沿墙观察 · 5</button>', '沿墙观察 · 5</button><button class="mini" data-view="0">墙钟与书桌 · 1</button>')
change('高 20 m','高 8 m')
change(' h(z) min',' min')
block('   <p>上下平移对称','   <p>墙面和柱身','''   <p>柱外正绕一圈，尺度变为原来的一半。1 号机位和书桌位于 247.5°，复位时两钟等速。之后经过同一位置，仍保留沿途积累的尺度变化。隐藏中心柱保留几何，恢复柱子时相机会移出柱体。</p>
''')
change('。改变几何只影响之后的输运。','。')
change('uniform bool labels, pillar, openEnd, spacelike, clocks;', 'uniform bool labels, pillar, spacelike, clocks, deskOn;')
change('ROOM=9., H=20., MID=10.;','ROOM=9., H=8.;')
change('SIDE=4, LID=5;', 'SIDE=4, DESK=5;')
block('float heightField(', '// Reparameterize','/*DESK_SHADER*/\n')
change('vec4 rate(vec4 y,float z,float cz,bool core)','vec4 rate(vec4 y,float cz,bool core)')
change('K*m*heightField(z)','K*m')
change('Segment advance(vec4 y,float z,float dz,float h,float cz,bool core)','Segment advance(vec4 y,float h,float cz,bool core)')
s=s.replace('z+.5*dz,cz,core','cz,core').replace('z+dz,cz,core','cz,core')
change('rate(y,z,cz,core)','rate(y,cz,core)')
block('// Shared exact line/surface','// Lorentz boost', '/*TRACE*/\n')
change(' bool low=z<MID;\n float y=low?z:z-MID;', ' float y=z;')
block(' c=mix(c,dark,zone(abs(z-MID)', ' if(labels){', '')
block(' if(h.id==LID){',' float light=.54', ' float e=min(z,H-z);\n')
change('mod(z,10.)-3.25','z-3.25')
change('vec3 column(Hit h,float r,float a,vec2 aa)','vec3 column(Hit h,float a,vec2 aa)')
change('else if(h.id==SIDE||h.id==LID)c=column(h,r,a,fw);','''else if(h.id==SIDE)c=column(h,a,fw);
 else if(h.id>=DESK)c=shadeDesk(h.id-DESK,toLocal(h.p),deskAxes*h.v,deskUV);''')
s=s.replace('MID','H')
change('H=20,H=10,R=9','H=8,R=9')
change('let pillarVisible=true,openEnd=false,','let pillarVisible=true,')
block('const height=()', 'function field(', '')
change('function field([x,y,z],core){\n const strength=K*weight(z)/','function field([x,y],core){\n const strength=K/')
block(' const views=[[4.8',' pose(...views[index]);',''' const views=[[deskView.r,deskView.z,deskBearing,Math.PI,deskView.pitch,deskView.hfov],[2.5,7.45,0,0,-1.38,99],
 [2.85,1.65,.3,0,1.38,99],[4.25,7.2,.75,0,-.57,108],[6.5,3.25,.16,1.05,-.08,107],
 [4.25,2.16,deskBearing,Math.PI,-.385,86]];
''')
change('ceiling=H-eps, capZ=H+eps;', 'ceiling=H-eps;')
change('r<=postR+gap && (!openEnd||z<=capZ+gap)','r<=postR+gap')
block(' const n=outer||post',' // Also resolve',' const n=outer||post ? radial(x):null;\n')
change('post&&n&&pr< -tol&&(!rim||pz<=tol)','post&&pr< -tol')
change('if((floor||rim&&(!n||pr<=tol))&&pz< -tol)','if(floor&&pz< -tol)')
block(' if(post){\n   if(n &&', ' return radius||level',' if(post && held(-vr,-ar))radius=postR;\n')
change('if(!pillarVisible||openEnd)event(cyl(1,core?-1:1),1,0,0,0);','if(!pillarVisible)event(cyl(1,core?-1:1),1,0,0,0);\n   else event(cyl(postR,1),postR,0,-1,0);')
block(' if(pillarVisible){\n   if(lock?.r===postR)', ' const next=t<1?', '')
change('K*weight(sim[0][2])*Math.min','K*Math.min')
change('Math.LN2*weight(z)*','Math.LN2*')
block(" $('subtitle').textContent=openEnd?", " $('pause').textContent=", " $('subtitle').textContent='柱外正绕一圈 × ½　反绕一圈 × 2';\n")
block(" const dr=1+eps-r", " setMode(false);announce('已恢复",''' if(r>=postR)return;
 const radius=postR+1e-8;
 sim[0]=r?[x*radius/r,y*radius/r,z]:[radius,0,z];
''')
block("$('shape').onchange=", "$('pillar').onchange=", "$('desk').onchange=()=>{dirty=true;};\n")
change('Digit[1-5]', 'Digit[1-6]')
change("'spacelike','openEnd'", "'spacelike','deskOn','deskAxes','deskAnchor','deskUnit','letters'")
block('function draw(w,h){','function render(moving){','/*RENDER_API*/\n')
change(' draw(w,h);',' drawView(w,h,liveView());')
change('const $=id=>document.getElementById(id),canvas=$(\'room\');',"""const $=id=>document.getElementById(id),canvas=$('room');
const deskBearing=247.5*Math.PI/180;
const deskView={r:2.08,z:2.72,pitch:-.178,hfov:104};""")
change("try{\n gl=canvas.getContext", "/*DESK_JS*/\ntry{\n gl=canvas.getContext")
change("bind(program);makeAtlas(gl);",'''bind(program);
 gl.activeTexture(gl.TEXTURE6);gl.uniform1i(loc.letters,6);makeAtlas(gl);
 const deskStats=installDesk(gl,program);''')
change("shot(0);since=performance.now();requestAnimationFrame(loop);","""shot(0);since=performance.now();
 const offline=new URLSearchParams(location.search).has('render');
 if(offline){paused=true;hide(2);syncMode();}else requestAnimationFrame(loop);
 publishAPI(deskStats,offline);""")
assert not any(k in s for k in ('openEnd','capZ','MID','LID','weight(','heightField','上区','末端开放'))
(w/'room.html.in').write_text(s,'utf8')
