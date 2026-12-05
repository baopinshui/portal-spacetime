from pathlib import Path
from shutil import copyfile

w=Path(__file__).resolve().parent
prior=w.parent/'chapter-five-matched-motion'
root=w.parents[1]

def replace(text,old,new):
    assert old in text,old[:120]
    return text.replace(old,new)

timing=(prior/'timing.js').read_text('utf8').replace('k-530','k-405').replace('/130','/150').replace('area=130','area=150').replace('k-660','k-555')
scene=(prior/'field.js').read_text('utf8')
i=scene.index('  let A=oldA;')
j=scene.index('  studioExportSize=',i)
scene=scene[:i]+'  const A=oldA; await prepareFilmTracks();\n'+scene[j:]
i=scene.index("  if(mode==='sync')")
j=scene.index('  const full=',i)
scene=scene[:i]+'''  const check=ProperPortal.validate(geometry);
  if(!check.ok||!tracks.every(t=>t.fromFilm))throw Error('Invalid authored tracks');
  const motionAudit=[164,184,214,240].map(t=>{
    const [a,b]=tracks.map(tr=>tr.centerAt(t)),[m,n]=ProperPortal.data(geometry,0,b.tau).map(ProperPortal.unfold);
    const mismatch=Math.max(norm(sub(m.a,n.a)),norm(sub(m.w,n.w)));
    if(mismatch>1e-4)throw Error('Differing unfolded motions at '+t+': '+mismatch);
    return {t,displacement:sub(b.z,a.z).slice(1),mismatch};
  });
'''+scene[j:]
scene=replace(scene,'tau-=(x[0]+norm(d)-t)/(lapse*(body.F[0][0]+dot(v,body.F[0].slice(1))));',
'''const tangent=add(mul(body.F[0],lapse),ProperPortal.sum(body.F.slice(1),cross(body.w,local)));
      tau-=(x[0]+norm(d)-t)/(tangent[0]+dot(v,tangent.slice(1)));''')
scene=replace(scene,'center=railCenter(middleB,t)','center=tracks[1].centerAt(t).z.slice(1)')
scene=replace(scene,'focus=[.15,-.12,-.25]','focus=[3.18-.75*Math.cos(.074*(t-175)+.10),.02,.42]')
scene=replace(scene,'16.1*Math','18.2*Math')
scene=replace(scene,'pivot};','pivot,check,motionAudit};')
code=(root/'portal_realtime_v3_3.html').read_text('utf-8-sig')
code=replace(code,'constructor(m,radius,shape){this.m=m;', 'constructor(m,radius,shape){if(window.loadFilmTrack && m.motion){window.loadFilmTrack(this,m,radius,shape);return;}this.m=m;')
code=replace(code,'function properKeyColumns(tr,t,m){','''function properKeyColumns(tr,t,m){
 if(tr.fromFilm){
  const s=tr.samples[Math.round((t-tr.start)/tr.dt)];
  const polar=v=>m%2?[-v[0],v[1],v[2]]:[v[0],v[1],-v[2]];
  const axial=v=>m%2?[v[0],-v[1],-v[2]]:[-v[0],-v[1],v[2]];
  return [[...polar(s.a),0],[...axial(s.w),0],[...polar(s.ad),-1],[...axial(s.wd),0]];
 }''')
code=replace(code,'if(second.w>0.){float x=u-a.w;', '''if(second.w<0.){
    float x=u-float(j),h=info.w,xx=x*x,xxx=xx*x;
    vec4 nextA=pmTex(row+1,16),nextW=pmTex(row+1,17);
    vec3 wd=pmTex(row,19).xyz,adNext=pmTex(row+1,18).xyz,wdNext=pmTex(row+1,19).xyz;
    vec4 v=vec4(2.*xxx-3.*xx+1.,(xxx-2.*xx+x)*h,-2.*xxx+3.*xx,(xxx-xx)*h);
    vec4 d=vec4((6.*xx-6.*x)/h,3.*xx-4.*x+1.,(6.*x-6.*xx)/h,3.*xx-2.*x);
    C.a=v.x*a.xyz+v.y*second.xyz+v.z*nextA.xyz+v.w*adNext;
    C.w=v.x*w.xyz+v.y*wd+v.z*nextW.xyz+v.w*wdNext;
    C.ad=d.x*a.xyz+d.y*second.xyz+d.z*nextA.xyz+d.w*adNext;
    C.wd=d.x*w.xyz+d.y*wd+d.z*nextW.xyz+d.w*wdNext;return C;}
 if(second.w>0.){float x=u-a.w;''')
end='syncParameters();syncCameraUI();initialize();'
code=replace(code,end,'(()=>{'+(w/'import.js').read_text('utf8')+timing+scene+'})();\n'+end)
(w/'field.html').write_text(code,'utf8')
driver=(prior/'render.cjs').read_text('utf8')
i=driver.index(":(mode==='old'?")
j=driver.index(';',i)
driver=driver[:i]+':range(0,1764)'+driver[j:]
(w/'render.cjs').write_text(driver,'utf8')
for name in ('a.png','depth.png','eq.png'):copyfile(prior/name,w/name)
