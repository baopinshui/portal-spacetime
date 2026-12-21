from pathlib import Path
import json
w=Path(__file__).resolve().parent;prev=w.parent/'chapter-six-outline-return'
s=(w.parents[1]/'portal_realtime_v3_3.html').read_text('utf8')
s=s.replace('uniform int uRimEnabled,uRimNodes','uniform highp sampler2D uChapterInk;\nuniform float uChapterAmount;\nuniform int uRimEnabled,uRimNodes')
s=s.replace('else if(uSolidColor==1)solidColor=esPalette(fields.y,uSolidRange.x);','''else if(uSolidColor==1){
   float stress=max(0.,fields.y);
   if(fields.w>.5 && uChapterAmount>0.){
    vec2 uv=attr.xy;
    float weight=texture(uChapterInk,clamp(uv,0.,1.)).r*uChapterAmount;
    stress=mix(stress,uSolidRange.x,weight);
   }
   solidColor=esPalette(stress,uSolidRange.x);
 }''')
s=s.replace("function rimBind(){","function rimBind(){gl.activeTexture(gl.TEXTURE0+15);gl.bindTexture(gl.TEXTURE_2D,window.chapterTexture);uniform('uChapterInk','uniform1i',15);uniform('uChapterAmount','uniform1f',window.chapterAmount||0);")
# Stop scheduled prefetch at the next complete interpolation group for this sequential film.
s=s.replace("prisms+=cost;out.push(rimWindow(d,start,b));","prisms+=cost;out.push(rimWindow(d,start,b));break;")
s=s.replace("solidColor=esPalette(stress,uSolidRange.x);","solidColor=chapterPalette(stress/uSolidRange.x);")
s=s.replace('uniform int uRimEnabled,uRimNodes',"""#define GEL_ATLAS 1
vec3 chapterPalette(float t){
 vec3 c0=vec3(107,175,208)/255.,c1=vec3(160,220,223)/255.,c2=vec3(251,223,145)/255.,c3=vec3(238,116,52)/255.,c4=vec3(181,12,32)/255.;
 float a=clamp(t,0.,1.)*4.;return a<1.?mix(c0,c1,a):a<2.?mix(c1,c2,a-1.):a<3.?mix(c2,c3,a-2.):mix(c3,c4,a-3.);
}
uniform int uRimEnabled,uRimNodes""")
s=s.replace('if(uDebug==1&&!singular',"""
#ifdef GEL_ATLAS
if(uDebug==0&&done&&!singular&&!failed&&solidNearest&&uRimEnabled!=0&&uSolidColor==1){
 vec3 hue=solidColor;float shade=.90+.10*abs(dot(normalize(solidNormal),normalize(vec3(-.4,.85,.3))));outColor=vec4(hue*shade,1.);return;
}
#endif
if(uDebug==1&&!singular""")
s=s.replace("if(fields.z>.5)solidColor=(uSolidColor==1||uSolidColor==2||uSolidColor==4)?esPalette(0.,uSolidColor==1?uSolidRange.x:uSolidRange.y):vec3(1.,.48,.12);","if(fields.z>.5)solidColor=chapterPalette(0.);")
s=s.replace('const label=p[1]>0;', 'const label=p[1]>0;')
s=s.replace("const ev=geometry.worldEvent(i,0,p),U=", """const owner=window.gelMounted?1-i:i,original=window.gelMounted?shotCfg.mouths[owner]:null;
      const ev=original?{q:original.center.map((x,j)=>x+p.reduce((v,c,k)=>v+c*original.basis[k][j],0)),time:0}:geometry.worldEvent(i,0,p),U=""")
s=s.replace("E=[[0,1,0,0],[0,0,1,0],[0,0,0,1]].map(v=>geometry.worldFour(i,v));","E=original?original.basis.map(e=>[0,...e]):[[0,1,0,0],[0,0,1,0],[0,0,0,1]].map(v=>geometry.worldFour(i,v));")
s=s.replace("style:label?i%2:2","style:label?owner%2:2")
old=json.loads((prev/'orbit.html').read_text('utf8').split('const {cfg,last,specs,targets}=')[1].split(';\n')[0])['cfg']
old['mouths']=json.loads((prev/'orbit/scene.json').read_text('utf8'))['mouths']
s=s.replace('syncParameters();syncCameraUI();initialize();', "const shotCfg="+json.dumps(old,ensure_ascii=False)+";\n"+(w/'shot.js').read_text('utf8')+'\nsyncParameters();syncCameraUI();initialize();')
(w/'shot.html').write_text(s,'utf8')
t=(prev/'render_orbit.cjs').read_text('utf8').replace("pathToFileURL(file).href","'http://127.0.0.1:18714/shot.html'").replace("range(0,426)","range(0,518)").replace("mode==='probe'","false").replace("if(mode==='full')frames=frames.filter(i=>i<43||i>=2694);","")
t=t.replace("frames=option?","frames=option?").replace("if(i%100===0)console.log('frame',i)","if(i%10===0||option)console.log('frame',i,Date.now())")
t=t.replace('const audit=await ev(', '''if(mode==='clear')await ev('window.cleanPlate=true');const audit=await ev(''')
(w/'render.cjs').write_text(t,'utf8')
