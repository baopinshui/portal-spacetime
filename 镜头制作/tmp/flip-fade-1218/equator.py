from batch import *
p=stage/'shot424'
dest=w/'equator';dest.mkdir(exist_ok=True)
def mod(m):
 s=m[0]
 if 'pgMotionTransit(rayScale,' not in s:return s
 i=s.rfind('void main(')
 decl="""
float inspection=-6000.;
void probeEvt(int slot,vec4 val){
 int ix=int(gl_FragCoord.y);
 if(ix/4==slot)inspection=val[ix%4];
}
"""
 a=s[i:].replace('vec3 n=normalize(vec3(pixel','if(uDebug==5){pixel.y=0.;if(gl_FragCoord.y>=384.){outColor=vec4(0.);return;}}vec3 n=normalize(vec3(pixel')
 def log(k,c='0'):
    return f'''probeEvt(1+events*6+{k*3},vec4(rayTime,q));probeEvt(2+events*6+{k*3},vec4(log2(rayScale)+energyExponent,v));probeEvt(3+events*6+{k*3},vec4(float(chart),float({c}),0.,0.));'''
 a=a.replace('if(chart==3)p=v*rimScale(q);','if(chart==3)p=v*rimScale(q);',1)
 a=a.replace('float L=HALFPI*uParams.z;', 'float L=HALFPI*uParams.z;probeEvt(0,vec4(rayTime,q));',1)
 for needle,mouth in [('externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth);','hitMouth'),('throatToExternal4(chart,q,v,rayTime,rayDT,rayScale,q[si]>0.?1:0);','q[si]>0.?1:0'),('rimToFace(chart,q,v,sign(q.y));','3'),('faceToRim(chart,q,v);','3')]:
    if needle not in a:return s
    a=a.replace(needle,log(0,mouth)+needle+log(1))
 a=a.replace('if(uDebug==10){','''if(uDebug==5){
  probeEvt(93,vec4(float(events),float(nearestRow),float(totalSteps),log2(sourceEnergy)+energyExponent));
  probeEvt(94,vec4(rayTime,q));probeEvt(95,vec4(lengthRay,v));
  uint b=uint(clamp(round(inspection*8192.)+8388608.,0.,16777215.));
  outColor=vec4(float((b>>16u)&255u)/255.,float((b>>8u)&255u)/255.,float(b&255u)/255.,1.);return;}
  if(uDebug==10){''')
 return s[:i]+decl+a
s=re.sub(r'<script id="[^"]+" [^>]+>.*?</script>',mod,(p/'scene.html').read_text('utf8'),flags=re.S)
s=s.replace('mul(normal,-6.8)),[0,1.12,0]','mul(normal,-6.8)),[0,0,0]').replace('add(B,[0,.12,0])','add(B,[0,0,0])')
assert 'mul(normal,-6.8)),[0,0,0]' in s
s=s.replace('settings.debug=debug;settings.shiftTraceEnabled=true;', 'settings.debug=debug;if(window.refined){settings.step=.008;settings.budget=2400;}settings.shiftTraceEnabled=true;')
(dest/'scene.html').write_text(s,'utf8')
js=(p/'run.cjs').read_text('utf8').split(' const args=')[0]+'''
for (const key of ['ray','plain','check']){
 const d=key==='plain'?0:5;
 fs.writeFileSync(path.join(out,key+'.png'),Buffer.from(await ev((key==='check'?'window.refined=true;':'')+'compoundFrame(501,'+d+')'),'base64'));console.log(key);}
 ws.close();
}finally{chrome.kill();enc?.kill()}
})().catch(e=>{console.error(e);process.exit(1)});'''
(dest/'run.cjs').write_text(js,'utf8')
sp.run(['node','run.cjs','proof','--yaw=-52'],cwd=dest,timeout=150,check=True)
