from pathlib import Path
w=Path(__file__).resolve().parent
old=w.parent/'chapter-eight-gel-impact'
s=(old/'gel.glsl').read_text()
s=s.replace('vec4 materials[]','vec4 fields[]').replace('buffer Materials','buffer Stress')
s=s.replace('vec3 gelUV,gelN,gelD;\nbool onCrack;', 'vec3 gelN,gelD;float vm=0.;')
s=s.replace('gelUV=vec3(0.);onCrack=true;', 'vm=0.;')
s=s[:s.index('      vec3 uv=materials')]+'''      vm=mix(fields[i].y,fields[i+3].y,s);
      hit=true;limit=t;
'''+s[s.index('      vec3 scale='):]
s=s[:s.index('vec3 gelColor')]+'''bool isGel=false;
vec3 gelColor(float path){
 isGel=true;
 float u=vm/4500.;
 vec3 color=vec3(.026,.098,.745);
 color=mix(color,vec3(.02,.63,1.),min(1.,4.*u));
 color=mix(color,vec3(.14,.91,.70),clamp(4.*u-1.,0.,1.));
 color=mix(color,vec3(1.,.88,.12),clamp(4.*u-2.,0.,1.));
 color=mix(color,vec3(1.,.055,.03),clamp(4.*u-3.,0.,1.));
 float illum=.65+.26*max(dot(gelN,unit(vec3(-.55,.88,.21))),0.)+.17*abs(dot(gelN,gelD));
 return color*illum+.038*pow(1.-abs(dot(gelN,gelD)),3.);
}
'''+s[s.index('bool throat'):]
(w/'gel.glsl').write_text(s)
s=(old/'shoot.py').read_text()
s=s[:s.index('def test():')].replace('from base_gel import *','from align import *')
s=s.replace("'labels','material'","'labels','fields'").replace('gelUV=(a.p+h.t*a.d-mid)*vec3(-1,1,1);onCrack=false;', 'vm=0.;')
s=s.replace('(a.p-cB)*vec3(-1,-1,1)+vec3(-6,0,0)-lead,a.d*vec3(-1,-1,1)','a.p-cB+vec3(-6,0,0)-lead,a.d')
s=s.replace(' return s\n@lru_cache',""" s=aligned(s)
 s=s[:s.index('void main(){')]+'''
uniform float border,topTan;
uniform vec3 topEye;
void main(){
    float width=uResolution.x,cut=border*width;
    vec2 pixel=gl_FragCoord.xy+jitter;
    bool top=pixel.x<cut;
    vec2 uv=(2.*pixel-uResolution)/width;
    vec3 q,v;
    if(top){
      q=topEye;
      v=normalize(vec3((uv.x+1.5-2.*border)*topTan,-1.,-uv.y*topTan));
    }else{
      q=camera;
      v=normalize(forward+((uv.x-border)*rightDir+uv.y*upDir)*uTanHalfFov);
    }
'''+s[s.index('    float t=0.,dist=0.'):]
 s=s.replace('color=displayCurve(pow(1.-exp(-color*uExposure),vec3(1./2.2)));','if(!isGel)color=displayCurve(pow(1.-exp(-color*uExposure),vec3(1./2.2)));')
 return s
@lru_cache""")
s=s.replace("    self.p['showCaps'].value=False","""    self.p['showCaps'].value=False
    self.p['Bframe'].write(gluing(950).T.astype('f4').tobytes())
 def view(self,pose,eye,topwidth,border,c,t):
    self.p['border'].value=border
    self.p['topEye'].value=tuple(eye)
    self.p['topTan'].value=topwidth/(eye[1]-edge[1])
    im,st=self.render(pose,.09,c,t)
    if self.scale==1:
        assert not st[0],st
        st=[st[1],st[2],st[3],st[3]]
    return im,st""")
(w/'stereo.py').write_text(s)
s=(old/'direct.py').read_text('utf8')
s=s[:s.index('def action(')]+s[s.index('def params('):s.index('def frame(')]
s=s.replace('from shoot import *','from stereo import *')
(w/'overlay.py').write_text(s,'utf8')
