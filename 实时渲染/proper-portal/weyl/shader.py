"""Build the fixed-ratio kernels from the shipping v3.3 kernels at build time.
No source mutation, recompilation or shader string generation in the frame loop.
"""
import re

def change(s,a,b):
    if s.count(a)!=1: raise ValueError((a,s.count(a)))
    return s.replace(a,b)

def scaled(s):
    # The world-tube solver uses physical metres. Geometry in the throat is
    # evaluated in one reference unit. Keep PM/frame table entries physical.
    s=change(s,'uniform vec3 uParams;', '''uniform vec4 uScaleMap[16]; // lambda, reciprocal, offsets to/from the common epoch
uniform float uRulerExponent;
uniform float uInverseRuler;
uniform float uControlSpan[16];
uniform vec3 uParams;''')
    i=s.index('float diskF(')
    j=s.index('float pmHit(')
    stop=s.index('{',j)
    dep=1
    while dep:
        stop+=1
        dep+=(s[stop]=='{')-(s[stop]=='}')
    body=s[i:stop+1].replace('uParams','mouthDim').replace('epsGeo()', 'mouthEps()')
    body=body.replace('int m,float cutoff){if(pmHitMouth','int m,float cutoff){mouthDim=uParams*uScaleMap[m].x;if(pmHitMouth')
    assert 'mouthDim=uParams*uScaleMap' in body
    s=s[:i]+'''vec3 mouthDim;
float mouthEps(){return 2.e-6*min(mouthDim.x,min(mouthDim.y,mouthDim.z));}
'''+body+s[stop+1:]
    if 'void pmMarkerHit(' in s:
        from dynamic import get
        s=change(s,'// Affine tails are ordinary host-generated object segments.', get('markers'))
        s=change(s,'int m=int(obj(row,13).y+.5);vec3 offset=', 'int m=int(obj(row,13).y+.5);mouthDim=uParams*uScaleMap[m].x;vec3 offset=')
        s=change(s,'if(pmMarkerTube(row,m,X,K,best,a,b)){lo=a;hi=b;}', '''if(pmMarkerTube(row,m,X,K,best,a,b)){lo=a;hi=b;
   if(uProperMeta[m].x>.5&&uProperMeta[m].z<.5)markerInterval(m,X,K,offset,lo,hi);
 }''')
    # Events scale contravariantly. Frequency is a covector contraction.
    s=change(s,'vec3 x=X.yzw;float speed=length(K.yzw),rho=', '''vec4 sca=uScaleMap[m];
  X.x=X.x*sca.y+sca.z;rayScale*=sca.x;
  vec3 x=X.yzw*sca.y;float speed=length(K.yzw),rho=''')
    s=change(s,'PM portalFrame=pmAt(m,rayTime);','''vec4 sca=uScaleMap[m];x*=sca.x;rayScale*=sca.y;
  PM portalFrame=pmAt(m,rayTime*sca.x+sca.w);''')
    if 'PC pgCachedControls(' in s:
        s=change(s,'PC pgCachedControls(int m,float t){','PC pgLocalControls(int m,float t){')
        s=change(s,'PC pgControlB(int pair,float t){','''PC pgCachedControls(int m,float t){
 vec4 S=uScaleMap[m]; PC C=pgLocalControls(m,t*S.x+S.w);
 C.a*=S.x; C.w*=S.x; C.ad*=S.x*S.x; C.wd*=S.x*S.x;return C;
}
PC pgControlB(int pair,float t){''')
        s=change(s,'int m=2*pair+side;vec4 r=uProperRanges[m];if(r.y<2.)continue;float end=', '''int m=2*pair+side;vec4 r=uProperRanges[m];if(r.y<2.)continue;
        vec4 S=uScaleMap[m];r.z=(r.z-S.w)*S.y;r.w*=S.y;float end=''')
        s=change(s,'max(delta,4.*r.w)','max(delta,uControlSpan[m]*S.y)')
        s=s.replace('max(uProperControlBounds[2*pair].y,uProperControlBounds[2*pair+1].y)','max(uProperControlBounds[2*pair].y*uScaleMap[2*pair].x,uProperControlBounds[2*pair+1].y*uScaleMap[2*pair+1].x)')
    s=s.replace('rayTime=uCamTime,sourceEnergy=1.;','rayTime=uCamTime,sourceEnergy=1.;rayScale*=uInverseRuler;energyExponent=uRulerExponent;')
    s=s.replace('q=X.yzw;rayTime=X.x;rayScale=length(K.yzw);','q=X.yzw;rayTime=X.x;energyExponent=0.;rayScale=length(K.yzw);')
    s=s.replace('(reading+objectReadingOffset)*uInvC+obj(row,12).w','(reading+objectReadingOffset)*uInvC*obj(row,11).z+obj(row,12).w')
    s=s.replace('nearestAttachedU:obj(row,1),rayScale);','nearestAttachedU:obj(row,1),rayScale)/obj(row,11).z;')
    return s

def variants(src):
    from dynamic import wave
    out=[]
    for name in ('fragmentShader','solidFragmentShader'):
        tag,body=re.search('(<script id="'+name+'"[^>]*>)(.*?)</script>',src,re.S).groups()
        s=scaled(body)
        if name=='fragmentShader':
            out.append(tag.replace(name,'fixedScaleShader')+s+'</script>')
        out.append(tag.replace(name,'sim'+name)+wave(s)+'</script>')
    return '\n'.join(out)
