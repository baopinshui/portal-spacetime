from pathlib import Path
r=Path('tmp/paper-collapse')
p=r/'desk.html';s=p.read_text(encoding='utf-8')
a=s.index('vec3 cageWorld(');b=s.index('vec4 cageClip',a)
s=s[:a]+'''// The box has a fixed envelope. Coordinate planes travel inward by one
// cell per phase; after a full cycle the identical family is re-indexed.
vec3 flowingCoords(vec3 p,vec3 tangent,out float visibility){
  vec3 count=vec3(4.,3.,2.);
  visibility=1.;
  for(int a=0;a<3;a++){
    if(tangent[a]>.5)continue;
    if(abs(p[a])>1.5){p[a]=sign(p[a]);continue;}
    float cell=abs(p[a])*count[a]-fract(cageState.x);
    p[a]=sign(p[a])*cell/count[a];
    visibility*=smoothstep(0.,.18,cell)*smoothstep(0.,.18,count[a]-cell);
  }
  return p;
}
vec3 cageWorld(vec3 q){
  vec3 p=vec3(q.x*8.56,.175+q.y*6.01,.08+q.z*(q.z<0.?1.20:4.16));
  float interior=max(0.,1.-q.x*q.x)*max(0.,1.-q.y*q.y);
  float well=exp(-dot(q.xy*vec2(1.60,1.75),q.xy*vec2(1.60,1.75)))*interior;
  float bend=smoothstep(0.,1.1,cageState.x);
  p.xy*=1.-.36*bend*well;
  p.z-=bend*well*(.48+1.82*max(q.z,0.));
  p.z+=paperLift;
  return mix(vec3(0.,stock.w+1.57079632679*stock.y,.045-stock.y),p,.5);
}
'''+s[b:]
s=s.replace('vec4 q=cageClip(position),a=cageClip(position-.025*normal),b=cageClip(position+.025*normal);','float visibility;vec3 node=flowingCoords(position,normal,visibility);\n    leaf=visibility;vec4 q=cageClip(node),a=cageClip(node-.002*normal),b=cageClip(node+.002*normal);')
s=s.replace('cageState.y*mix(.82,1.,uv.y)','cageState.y*leaf*mix(.82,1.,uv.y)')
a=s.index('  const dims=[7,5,3]');b=s.index('      for(let i=0;i<40',a)
s=s[:a]+'''  const halfCells=[4,3,2],data=[];
  const coords=halfCells.map(n=>{
    const pts=[-2,2]; // Fixed boundary planes, plus both incoming streams.
    for(let i=1;i<=n;i++)pts.push(-i/n,i/n);
    return pts;
  });
  for(let axis=0;axis<3;axis++){
    const j=(axis+1)%3,k=(axis+2)%3,n=[0,0,0];n[axis]=1;
    for(const u of coords[j])for(const v of coords[k]){
      const edge=Number(Math.abs(u)>1.5 && Math.abs(v)>1.5);
      function vertex(t,side){
        let p=[0,0,0];p[axis]=2*t-1;p[j]=u;p[k]=v;
        data.push(...p,...n,side,edge);
      }
'''+s[b:]
p.write_text(s,encoding='utf-8')
p=r/'scene.js';s=p.read_text(encoding='utf-8')
s=s.replace('   const phase=Math.max(0,(k-737)/554);\n   const inward=1.08*phase*phase/(phase+.08);','   const elapsed=Math.max(0,k-737);\n   const flow=(elapsed-16*(1-Math.exp(-elapsed/16)))/112;')
s=s.replace('cage:[inward,ease(737,827,k)]','cage:[flow,ease(737,827,k)]')
s=s.replace('166+7*drift+8.5*orbit','166+7*drift+4.5*orbit').replace('5.65+5.55*ease(737,866,k)-2.30*travel(866,1360,k,.18)','5.65+6.50*ease(737,842,k)')
s=s.replace('1690-158*inward,432+50*inward','1740,444')
p.write_text(s,encoding='utf-8')
p=r/'render.cjs';s=p.read_text(encoding='utf-8-sig').replace('large-grid.mp4','flow-grid.mp4').replace('[620,737,800,865,950,1070,1200,1291]','[620,800,865,950,1070,1200,1291]')
p.write_text(s,encoding='utf-8')
