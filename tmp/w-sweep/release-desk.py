from pathlib import Path
import re
d=Path('tmp/w-sweep');s=(d/'v33.frag').read_text('utf8');desk=s[s.index('uniform highp sampler2D nodes'):s.index('void main(){',s.index('uniform highp sampler2D nodes'))]
release=Path('portal_realtime_v3_3.html').read_text('utf8')
s=re.search(r'<script id="fragmentShader"[^>]*>(.*?)</script>',release,re.S).group(1)
s=s.replace('void throatToExternal4(', 'int lastExit=-1;\nvoid throatToExternal4(').replace('m+=2*rayPair;float kap=', 'm+=2*rayPair;lastExit=m;float kap=')
a=s.index('void main(){',s.index('float scene4('));s=s[:a]+desk+'''
in vec2 radialParam,meridianParam;in vec2 diskParam;uniform int entryPatch;
'''+s[a:]
s=s.replace('float ts=chart>=3?FAR:scene4(chart,q,shadeK.yzw,rayTime,shadeK.x);','float ts=FAR;')
start=s.index('      float tp=FAR;int hitMouth=0;',s.index('void main(){',a))
s=s[:start]+'''
      if(events==0){
        int m=selectedMouth;vec3 local,norm;
        if(entryPatch==0){
          vec2 er=normalize(radialParam),mer=normalize(meridianParam);
          norm=vec3(mer.x*er,mer.y);
          local=vec3((uParams.x+uParams.y*mer.x)*er,uParams.y*mer.y);
        }else{
          float side=entryPatch==1?1.:-1.;
          local=vec3(diskParam*uParams.x,side*uParams.y);norm=vec3(0.,0.,side);
        }
        q=center(m)+basis(m)*local;
        if(dot(norm,transpose(basis(m))*v)>=0.||q.z>cutHeight)discard;
        rayTime+=rayDT*length(q-uCamQ);
        externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,m);
        if(chart==3)p=v*rimScale(q);events++;continue;
      }
'''+s[start:]
s=s.replace('float tm=pmHit(q,v,rayTime,rayDT,m,min(ts,tp));','if(m==lastExit)continue;float tm=pmHit(q,v,rayTime,rayDT,m,min(ts,tp));')
a=s.index('      if(tp>=ts||tp>FAR*.5){',start);b=s.index('      if(uDebug==8)',a)
s=s[:a]+'''      if(tp>=ts||tp>FAR*.5){outColor=vec4(deskColor(q,v),1.);return;}\n'''+s[b:]
(d/'release-desk.frag').write_text(s,'utf8')
(d/'mask.frag').write_text(s.replace('outColor=vec4(deskColor(q,v),1.);','outColor=vec4(1.);'),'utf8')
p=d/'render.cjs';r=p.read_text('utf8').replace("process.env.OPT_SHADER||'v33.frag'","process.env.OPT_SHADER||'release-desk.frag'");p.write_text(r,'utf8')
p=d/'optics.js';r=p.read_text('utf8')
a=r.index('     og.attachShader(opticsProgram,shader(og.VERTEX_SHADER,');b=r.index('     og.attachShader(opticsProgram,shader(og.FRAGMENT_SHADER',a)
r=r[:a]+'''     og.attachShader(opticsProgram,shader(og.VERTEX_SHADER,`#version 300 es
 precision highp float;precision highp int;
 layout(location=0) in vec2 uv;
 uniform vec3 uParams,uCenters[16],uCamQ;uniform mat3 uBases[16];
 uniform vec4 uCamRight,uCamForward,uCamUp;uniform float uTanHalfFov,sweepPart,azimuth0;
 uniform int entryPatch,selectedMouth;
 out vec2 radialParam,meridianParam,diskParam;
 void main(){
  float phi=azimuth0+3.14159265358979*sweepPart*uv.x;
  radialParam=vec2(cos(phi),sin(phi));float angle=3.14159265358979*(uv.y-.5);
  meridianParam=vec2(cos(angle),sin(angle));diskParam=uv.y*radialParam;
  vec3 local=entryPatch==0?vec3((uParams.x+uParams.y*meridianParam.x)*radialParam,uParams.y*meridianParam.y):vec3(uParams.x*diskParam,(entryPatch==1?1.:-1.)*uParams.y);
  vec3 d=uCenters[selectedMouth]+uBases[selectedMouth]*local-uCamQ;
  float z=dot(d,uCamForward.yzw);
  gl_Position=vec4(dot(d,uCamRight.yzw)/uTanHalfFov,dot(d,uCamUp.yzw)*16./(9.*uTanHalfFov),1.0004*z-.041,z);
 }`));
'''+r[b:]
r=r.replace('og.useProgram(opticsProgram);bindDesk(og,opticsProgram);','''og.useProgram(opticsProgram);bindDesk(og,opticsProgram);
     const verts=[],indices=[],n=160,m=32;
     for(let j=0;j<=m;j++)for(let i=0;i<=n;i++)verts.push(i/n,j/m);
     for(let j=0;j<m;j++)for(let i=0;i<n;i++){const a=j*(n+1)+i;indices.push(a,a+1,a+n+1,a+1,a+n+2,a+n+1);}
     og.bindVertexArray(og.createVertexArray());og.bindBuffer(og.ARRAY_BUFFER,og.createBuffer());og.bufferData(og.ARRAY_BUFFER,new Float32Array(verts),og.STATIC_DRAW);
     og.enableVertexAttribArray(0);og.vertexAttribPointer(0,2,og.FLOAT,false,0,0);og.bindBuffer(og.ELEMENT_ARRAY_BUFFER,og.createBuffer());og.bufferData(og.ELEMENT_ARRAY_BUFFER,new Uint16Array(indices),og.STATIC_DRAW);''')
r=r.replace('og.drawArrays(og.TRIANGLES,0,3);',"""for(const half of [0,pi]){og.uniform1f(loc('azimuth0'),half);for(let part=0;part<3;part++){og.uniform1i(loc('entryPatch'),part);og.drawElements(og.TRIANGLES,160*32*6,og.UNSIGNED_SHORT,0);}}""")
p.write_text(r,'utf8')
