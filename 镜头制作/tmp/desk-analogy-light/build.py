from pathlib import Path
import shutil
d=Path('tmp/desk-analogy-light')
src=Path('tmp/desk-analogy')
s=(src/'desk.html').read_text('utf-8-sig')
def sub(old,new):
    global s
    assert s.count(old)==1,(old,s.count(old))
    s=s.replace(old,new)
sub('vertex(p,n,plain,color,M.matte);\n            }','vertex(p,n,plain,color,side>0?23:24);\n            }')
sub('uniform highp sampler2DShadow depthMap;', '''uniform highp sampler2DShadow depthMap;
uniform vec3 mouthPosition[2],mouthNormal[2];
uniform vec2 throughYaw;''')
sub("const names='layoutPivot", "const names='mouthPosition[0] mouthNormal[0] throughYaw layoutPivot")
mark='    if(layout&&gateState.k!==window.tableFrame){'
sub(mark,'''    if(layout){
      const worldVector=n=>[sx*n[0]-sy*n[1],sy*n[0]+sx*n[1],n[2]];
      const mouths=layout.gates;
      const centers=mouths.map(m=>{
        const q=worldVector(m.c).map(v=>v*desk.scale);
        q[1]+=g.Y+Math.PI*g.h/2;q[2]+=-g.h-.032;
        return q;
      });
      gl.uniform3fv(U['mouthPosition[0]'],centers.flat());
      gl.uniform3fv(U['mouthNormal[0]'],mouths.flatMap(m=>worldVector(m.n)));
      const a=mouths[0].n,b=mouths[1].n;
      gl.uniform2f(U.throughYaw,-C.dot(a,b),a[1]*b[0]-a[0]*b[1]);
    }
'''+mark)
sub('float shadow(vec3 n,int i){\n  vec4 clip=shadowMatrices[i]*vec4(world+n*','float shadowAt(vec3 pos,vec3 n,int i){\n  vec4 clip=shadowMatrices[i]*vec4(pos+n*')
sub('void areaLight(vec3 n,vec3 v,float gloss,out float irradiance,out float highlight){','void areaLightAt(vec3 pos,vec3 n,vec3 v,float gloss,out float irradiance,out float highlight){')
sub('vec3 vis=vec3(shadow(n,0),shadow(n,1),shadow(n,2));','vec3 vis=vec3(shadowAt(pos,n,0),shadowAt(pos,n,1),shadowAt(pos,n,2));')
sub('vec3 delta=(mix(barA,barB,t)-world)/roomScale;', 'vec3 delta=(mix(barA,barB,t)-pos)/roomScale;')
s=s.replace('areaLight(','areaLightAt(world,').replace('shadow(n,','shadowAt(world,n,')
mark='vec2 sheetChart(){'
# Evaluate the same matte BRDF and light sources in both charts, before tone mapping.
sub(mark,'''vec3 rotateThrough(vec3 v,float sine){
  return vec3(throughYaw.x*v.x-sine*v.y,sine*v.x+throughYaw.x*v.y,v.z);
}
vec3 cubeLight(vec3 pos,vec3 n,vec3 v,vec3 albedo){
  float key,shine;areaLightAt(pos,n,v,18.,key,shine);
  vec2 toBar=(pos.xy-.5*(barA.xy+barB.xy))/roomScale;
  float bounced=exp(-.015*dot(toBar,toBar));
  float ambient=.26+.23*max(n.z,0.)+.18*bounced;
  vec3 shelf=(shelfLight-pos)/roomScale;
  float shelfD=dot(shelf,shelf);
  vec3 shelfDir=shelf*inversesqrt(max(.0001,shelfD));
  float accent=19.*max(dot(n,shelfDir),0.)*smoothstep(.1,.85,shelfDir.z)/(1.+shelfD);
  vec3 diffuse=vec3(.81,.88,1.)*ambient
    +vec3(.14,.20,.25)*max(dot(n,normalize(vec3(.5,-.45,.75))),0.)
    +vec3(1.,.80,.58)*1.23*key+vec3(1.,.54,.24)*accent;
  return pow(albedo,vec3(2.2))*diffuse+vec3(1.,.76,.50)*shine*.035;
}
'''+mark)
mark='    if(material==21||material==22){'
sub(mark,'''    if(material==23||material==24){
      int side=material-23;
      float sideSign=side==0?1.:-1.;
      vec3 offset=world-mouthPosition[side];
      float distanceInEntry=sideSign*dot(offset,mouthNormal[side])/roomScale;
      float exitWeight=1.-smoothstep(-.38,.38,distanceInEntry);
      float otherWeight=side==0?exitWeight:1.-exitWeight;
      vec3 n=normalize(N),v=normalize(eye-world);
      vec3 light=cubeLight(world,n,v,surface.rgb);
      if(otherWeight>0.){
        float sine=sideSign*throughYaw.y;
        vec3 pos=mouthPosition[1-side]+rotateThrough(offset,sine);
        vec3 other=cubeLight(pos,rotateThrough(n,sine),rotateThrough(v,sine),surface.rgb);
        light=mix(light,other,otherWeight);
      }
      color=vec4(pow(1.-exp(-1.08*light),vec3(1./2.2)),1.);return;
    }
'''+mark)
(d/'desk.html').write_text(s,'utf8')
for key in ['composite.js','initial.png','prefix.png','factor.png','rest.png','delta.png']:shutil.copyfile(src/key,d/key)
s=(src/'render.cjs').read_text('utf8').replace('[0,48,105,182,230,260,312,381]','[105,199,215,218,219,220,232,246,260,273,274,275,290,305,381]')
(d/'render.cjs').write_text(s,'utf8')
s=Path('tmp/desk-ab-packets/remove-label.jsx').read_text('utf-8-sig')
i=s.index(' var pairs=');j=s.index(' var items=',i)
s=s[:i]+""" var pairs=[[46712,47094,'第四节_同桌对照_门扫过方块','第四节_同桌对照_扫门连续受光']];
"""+s[j:]
(d/'relink.jsx').write_text(s,'utf8')
s=(src/'proof.jsx').read_text('utf-8-sig').replace('46711,46712,46760,46817,46942,46972,47093','46930,46931,46985,46986,47031').replace('tmp/desk-analogy/','tmp/desk-analogy-light/')
(d/'proof.jsx').write_text(s,'utf8')
