from pathlib import Path
d=Path('tmp/w-sweep');p=d/'desk.html';desk=p.read_text('utf8')
desk=desk.replace('gl.activeTexture(gl.TEXTURE3);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,c);','window.contactImg=c;gl.activeTexture(gl.TEXTURE3);gl.texImage2D(gl.TEXTURE_2D,0,gl.RGB,gl.RGB,gl.UNSIGNED_BYTE,c);')
i=desk.index('function paperTexture(gl)');desk=desk[:i]+desk[i:].replace('const tex=gl.createTexture();','window.fibreImg=c;const tex=gl.createTexture();',1)
desk=desk.replace('window.shellEnvironment={data:desk.data','window.lamp=desk;window.shellEnvironment={data:desk.data')
p.write_text(desk,'utf8')
p=d/'bvh.js';s=p.read_text('utf8');j=s.rindex('}')
s=s[:j]+'''
 for(const [slot,name,canvas] of [[3,"contacts",window.contactImg],[4,"fibres",window.fibreImg]]){
  bind(slot,name);sg.texImage2D(sg.TEXTURE_2D,0,sg.RGBA,sg.RGBA,sg.UNSIGNED_BYTE,canvas);
  sg.texParameteri(sg.TEXTURE_2D,sg.TEXTURE_MAG_FILTER,sg.LINEAR);sg.generateMipmap(sg.TEXTURE_2D);sg.texParameteri(sg.TEXTURE_2D,sg.TEXTURE_MIN_FILTER,sg.LINEAR_MIPMAP_LINEAR);
 }
'''+s[j:];p.write_text(s,'utf8')
p=d/'v33.frag';s=p.read_text('utf8')
a=s.index('vec3 deskColor(vec3 ro');b=s.index(' vec3 rgb=vec3',a)
base=s[a:b].replace('vec3 deskColor(vec3 ro,vec3 rd)','int sceneHit(vec3 ro,vec3 rd,inout float best,out vec2 bary)').replace('float best=1.e5;vec2 bary=vec2(0.);','bary=vec2(0.);')+'return id;}\n'
light=desk[desk.index('void areaLight('):desk.index('vec2 sheetChart(')]
light=light.replace('void areaLight(vec3 n','void areaLight(vec3 world,vec3 n').replace('vec3 vis=vec3(shadow(n,0),shadow(n,1),shadow(n,2));','''vec3 vis=vec3(1.);
 for(int j=0;j<3;j++){vec3 delta=mix(barA,barB,.11270167+float(j)*.38729833)-world;vec2 bary;float range=length(delta)-.025*roomScale;
 int id=sceneHit(world+n*.012*roomScale,normalize(delta),range,bary);if(id>=0&&int(face(id+3).w+.5)!=5)vis[j]=0.;}''')
body=desk[desk.index('    int material=int(surface.w+.5);'):desk.index('  if(kind==3){\n    const float baseRadius=')]
body=body.replace('color=focusOnly?vec4(.35,.34,.29,1.):vec4(1.,.945,.814,1.);return;', 'return vec3(1.,.945,.814);').replace('vec3 n=normalize(N),v=normalize(eye-world);','vec3 n=N,v=-rd;').replace('areaLight(n,v,','areaLight(world,n,v,').replace('texture(stationery,uv)','texture(art,uv)')
a1=body.index('    if(material==1 && n.z>.94){');b1=body.index('    vec3 toShelf=',a1);body=body[:a1]+body[b1:]
body=body.replace('color=vec4(focusOnly?mix(vec3(.055,.072,.075),deskColor,.29):deskColor,1.);return;','return deskColor;')
extra='''
uniform vec3 barA,barB,aim,shelfLight;uniform float roomScale;uniform sampler2D contacts,fibres;
float noisePaper(vec2 p){return texture(fibres,p).r-.5;}
'''
material='''vec3 deskColor(vec3 ro,vec3 rd){
 float best=1.e5;vec2 bary;int id=sceneHit(ro,rd,best,bary);
 if(id<0)return vec3(.09,.098,.096);
 vec3 world=ro+rd*best;vec4 surface=face(id+3),co=face(id+4);
 vec2 uv=vec2(face(id).w,face(id+1).w)+co.xy*bary.x+co.zw*bary.y;
 vec3 N=normalize(cross(face(id+1).xyz,face(id+2).xyz));if(dot(rd,N)>0.)N=-N;
'''
s=s[:a]+base+extra+light+material+body+s[s.index('void main()',b):];p.write_text(s,'utf8')
p=d/'optics.js';s=p.read_text('utf-8-sig');a=s.index('   const env=window.shellEnvironment;');b=s.index('   og.disable(',a)
s=s[:a]+'''   const lights=window.lamp,shift=[0,0,deskZ];og.uniform1f(loc('roomScale'),lights.scale);
   for(const [name,v] of Object.entries({barA:add(lights.emitterA,shift),barB:add(lights.emitterB,shift),shelfLight:add(lights.shelfLight,shift),aim:unit(sub(lights.aim,mix(lights.emitterA,lights.emitterB,.5)))}))og.uniform3fv(loc(name),v);
'''+s[b:];p.write_text(s,'utf8')
p=d/'scene.js';s=p.read_text('utf8')
a=s.index(' function linked(');b=s.index(' function gate(',a);s=s[:a]+s[b:]
s=s.replace("   return composite;\n };","""   if(k<24){
     window.showPaper=true;ctx.save();ctx.globalAlpha=1-ease(5,24,k);
     ctx.drawImage(render(cam,'normal'),0,0);ctx.restore();
   }
   return composite;
 };""")
p.write_text(s,'utf8')
