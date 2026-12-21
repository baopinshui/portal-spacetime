"""One display law for all geometry, material and optical transfer programs."""
import re
from pathlib import Path
def control(s):
    return Path(__file__).with_name('frequency.'+s).read_text('utf8')

# Null transport is homogeneous. Only a hit fixes the emitter's four-velocity.
# Keep the binary exponent out of all geometry and intersection arithmetic.
def with_energy(s):
    return s.replace('uniform float uRayMix,uRadiometry;', """uniform float uRayMix,uRadiometry;
uniform vec2 uTraceRange;
float energyExponent=0.;
bool stopTrace(float E){
 if(uTraceRange.x==0.||uRayMix!=0.)return false;
 E*=exp2(energyExponent);
 return E>=uTraceRange.x||E<=uTraceRange.y;
}
void normalizeEnergy(inout float a){
 if(a>65536.||a<1./65536.){
  uint bits=floatBitsToUint(a),e=bits>>23;
  if(e>0u&&e<255u){
   a=uintBitsToFloat((bits&0x7fffffu)|0x3f800000u);
   energyExponent+=float(int(e)-127);
  }
 }
}""")

def transport(s,vertex):
    s=with_energy(s)
    loop='for(int iter='+('previousSteps' if vertex else '0')+';iter<uBudget'
    at=s.index('{',s.index(loop))+1
    stop='failed=true;' if vertex else 'nearestRow=-1;sourceEnergy=-rayDT*rayScale;done=true;traceStopped=true;totalSteps=iter;'
    s=s[:at]+"""
    normalizeEnergy(rayScale);
    if(iter>0&&chart==0&&stopTrace(-rayDT*rayScale)){"""+stop+"""break;}"""+s[at:]
    if not vertex:s=s.replace(loop,'bool traceStopped=false;\n  '+loop)
    # Every exterior direction has unit spatial norm. Reconstruct the past
    # null component exactly; a repeated boost amplifies even a single ulp
    # of norm error in K.x until a nearly axial photon can change time sign.
    s=s.replace('rayDT=K.x/speed;', 'rayDT=uRayMix==0.?-1.:K.x/speed;')
    s=s.replace('kt=K.x/speed;', 'kt=uRayMix==0.?-1.:K.x/speed;')
    if 'void pgMotionTransit(' in s:
        # Momenta, frame, first and second derivatives have degrees 1,1,1,2.
        s=s.replace('Z=z;Z[si]/=thickness;F=frame;', 'float affineWeight=1.;Z=z;Z[si]/=thickness;F=frame;')
        s=s.replace('Z=next;p=momentum;distance+=h*thickness;', 'Z=next;p=momentum;distance+=h*thickness*affineWeight;')
        s=s.replace('if(boundary||segmentOnly)break;', """if(boundary||segmentOnly)break;
  if(uRayMix==0.&&(abs(F.x)>256.||abs(F.x)<.00390625)){
   float e=floor(log2(abs(F.x))),gain=exp2(-e);
   p*=gain;v0*=gain;d0*=gain*gain;F*=gain;
   affineWeight*=gain;energyExponent+=e;
  }""")
    if vertex:
        # A coarse transfer texture stores actual float32 K. Outside its useful
        # range, invalidate the cell and let the full-resolution kernel trace it.
        s=s.replace('properOutK=vec4(rayDT,v)*rayScale;', """if(abs(energyExponent+log2(rayScale))>63.)failed=true;
  properOutK=failed?vec4(0.):vec4(rayDT,v)*rayScale*exp2(energyExponent);""")
    else:
        s=s.replace('float D=1./max(sourceEnergy,1.e-8);','float D=exp2(-energyExponent)/sourceEnergy;')
        s=s.replace('if(uDebug==7){outColor=vec4(rayDT,v)*rayScale;', 'if(uDebug==7){outColor=vec4(rayDT,v)*rayScale*exp2(energyExponent);')
        # A floor on the mantissa would be multiplied by the carried exponent.
        s=s.replace('max(1.e-8,-rayDT*rayScale)','uRayMix==0.?-rayDT*rayScale:max(1.e-8,-rayDT*rayScale)')
        s=s.replace('return max(1.e-8,rayScale*','return (rayScale*')
        s=s.replace('if(solidNearest){esShade(K,rayScale,color,sourceEnergy);return;}', 'if(solidNearest){esShade(K,rayScale,color,sourceEnergy);if(esDataColor())energyExponent=0.;return;}')
        s=s.replace('if(uDebug==6){outColor=vec4(rayTime,q);return;}', '''if(uDebug==10){
    float status=singular?1.:(unresolvedMouth?4.:(failed?3.:(done?0.:2.)));
    outColor=vec4(status==0.?log2(sourceEnergy)+energyExponent:0.,traceStopped?5.:status,float(totalSteps),float(nearestRow));return;
  }
  if(uDebug==6){outColor=vec4(rayTime,q);return;}''')
    return s

def photometry(m):
    name,s=m[2],m[3]
    if 'uniform float uRayMix,uRadiometry;' not in s:return m[0]
    pocket=name=='weylShader'
    vertex='properOutMeta=' in s
    code=control('glsl')
    if vertex:return m[1]+transport(s,True)+'</script>'
    if pocket:
        s=with_energy(s.replace('uniform float uRayMix,uRadiometry;', 'uniform float uRayMix,uRadiometry;\n'+code.replace('uniform vec2 uTraceRange;','')))
    else:
        s,n=re.subn(r'float frequencyLimitColor\(float frequency\)\{.*?\n\}',lambda _:code,s,flags=re.S)
        assert n==1,name
    if 'vec3 shiftRGB(' in s:
        # The central part retains v3.3's three wavelength samples. Match
        # their outer hues continuously to the two requested end colours.
        s=s.replace('vec3 shiftRGB(vec3 color,float D){','''vec3 shiftRGB(vec3 color,float D){
  D=clamp(D,uFrequency.y,uFrequency.x);''')
        s=s.replace('return shifted*(originalStrength/max(shiftedStrength,.001));','''vec3 spectral=shifted*(originalStrength/max(shiftedStrength,.001));
  float edge=smoothstep(.70,1.,abs(log2(D))*uFrequencyLog.x);
  vec3 hue=D<1.?vec3(1.,0.,0.):vec3(.55,0.,1.);
  return mix(spectral,hue*(originalStrength/dot(hue,vec3(.3,.6,.1))),edge);''')
    if pocket:
        s=s.replace('steps=loop+1;', '''steps=loop+1;
   if(loop>0&&!inRim&&uTraceRange.x>0.&&stopTrace(scale*exp2(float(wind)-uLogRuler))){source=scale;status=0;traceStopped=true;break;}''')
        s=s.replace('bool inRim=uCamChart','bool traceStopped=false;bool inRim=uCamChart')
        s=s.replace('0.,float(status),float(steps)','0.,traceStopped?5.:float(status),float(steps)')
        i=s.index('     // Exact constant tails')
        j=s.index('    }',i)
        s=s[:i]+'''     color=shiftRGB(color,exp2(logD));
'''+s[j:]
        s=s.replace('outColor=vec4(uDebug==0?displayCurve(color):color,1.);','''if(uDebug==0){
   color=displayCurve(color);
   if(status==0){
    float E=source*exp2(float(wind)+energyExponent-uLogRuler);
    color=mix(color,vec3(E<1.?1.:0.),frequencyFade(E));
   }
  }
  outColor=vec4(color,1.);''')
    if 'for(int iter=0;iter<uBudget' in s:
        if name in ('simfragmentShader','fixedScaleShader'):
            call='externalToThroat4(chart,q,v,rayTime,rayDT,rayScale,hitMouth);'
            assert s.count(call)==1
            s=s.replace('void main(){',Path(__file__).with_name('return-region.glsl').read_text('utf8')+'\nvoid main(){')
            s=s.replace(call,call+'''
      if(uRayMix==0.&&emptyReturn(hitMouth,chart,q,v)){
        nearestRow=-2;col=vec3(0.);sourceEnergy=1.;energyExponent=0.;done=true;break;
      }''')
        s=transport(s.replace('uniform vec2 uTraceRange;',''),False)
        # Fade after exposure, the display curve and gamma correction.
        # Transparent matter already in front stays opaque to that extent.
        mat='solidTransmission<1.' in s
        j=s.index('  if(uDebug==0&&done&&!singular&&!unresolvedMouth&&!failed){float endpoint=')
        k=s.index('  vec3 displayRGB=',j)
        end=s.index('\n',s.index('outColor=vec4(uDebug==0&&done',k))
        target='''vec3 endpoint=vec3(E<1.?1.:0.);'''
        if mat:
            target+='''
      if(solidTransmission<1.){
       vec3 fg=1.-exp(-max(solidAccum/(1.-solidTransmission),vec3(0.))*uExposure);
       endpoint=mix(displayCurve(pow(fg,vec3(1./2.2))),endpoint,solidTransmission);
      }'''
        s=s[:j]+'''  vec3 rgb=pow(clamp(col,0.,1.),vec3(1./2.2));
  if(uDebug==0&&done&&!singular&&!unresolvedMouth&&!failed){
   rgb=displayCurve(rgb);
   float E=sourceEnergy*exp2(energyExponent),fade=frequencyFade(E);
   if(fade>0.){
      '''+target+'''
      rgb=mix(rgb,endpoint,fade);
   }
  }
  outColor=vec4(rgb,1.);'''+s[end:]
    elif 'uTransferDebug' in s:
        s=s.replace('for(int phase=0;phase<=uTransferHops;phase++){','''for(int phase=0;phase<=uTransferHops;phase++){
  if(phase>0&&uRayMix==0.&&uTraceRange.x>0.&&(-K.x*rayScale>=uTraceRange.x||-K.x*rayScale<=uTraceRange.y))discard;''')
        s=re.sub(r'float endpoint=frequencyLimitColor\(sourceEnergy\);if\(uTransferDebug==0.*?return;\}', '',s)
        s=s.replace('vec4(displayCurve(displayRGB),1.);','vec4(mix(displayCurve(displayRGB),vec3(sourceEnergy<1.?1.:0.),frequencyFade(sourceEnergy)),1.);')
    elif not pocket:
        # Exterior-only material kernels do not propagate through the throat.
        s=s.replace('float endpoint=frequencyLimitColor(sourceEnergy);if(endpoint>=0.){','float fade=frequencyFade(sourceEnergy);if(fade>0.){float endpoint=sourceEnergy<1.?1.:0.;')
        s=s.replace('outColor=vec4(bg,1.);return;}}','outColor=vec4(mix(displayCurve(pow(clamp(col,0.,1.),vec3(1./2.2))),bg,fade),1.);return;}}')
    return m[1]+s+'</script>'
def all_programs(html):
    return re.sub(r'(<script id="([^"]+)" type="x-shader/[^"]+">)(.*?)</script>',photometry,html,flags=re.S)

