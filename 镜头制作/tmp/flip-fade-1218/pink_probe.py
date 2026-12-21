from render import *
import re, concurrent.futures
def test(shot):
 n,h,c,k,t=shot
 d=w/('new-'+n)
 s=(d/'interior.html').read_text('utf8')
 def mod(m):
    txt=m.group()
    if 'float D=exp2(-energyExponent)/sourceEnergy;' not in txt or 'if(uColorShift)col=shiftRGB' not in txt:return txt
    txt=txt.replace('float D=exp2(-energyExponent)/sourceEnergy;', '''float D=exp2(-energyExponent)/sourceEnergy;
      if(uDebug==4){
       float logcode=floor(32768.+4096.*log2(D)+.5);
       outColor=vec4(floor(logcode/256.),mod(logcode,256.),min(dot(unshifted,vec3(.3,.6,.1)),1.)*255.,255.)/255.;return;
      }''')
    txt=txt.replace('return mix(spectral,hue*','if(uDebug==3&&D>1.)return spectral;\n  return mix(spectral,hue*').replace('if(uDebug==3&&done)col=.5+.5*unit(v);','').replace('uDebug==0&&','(uDebug==0||uDebug==3)&&')
    return txt
 s=re.sub(r'<script id="[^"]+" [^>]+>.*?</script>',mod,s,flags=re.S)
 print(n,s.count('float logcode'),flush=True)
 (d/'pinkProbe.html').write_text(s,'utf8')
 ctrl=(d/'interior.cjs').read_text('utf8').replace("'interior.html'","'pinkProbe.html'")
 ctrl=re.sub(r'for \(const entry of .*?\)\{','for (const entry of [[768,4096,4],[768,4096,3],[768,4096,0]]){',ctrl)
 (d/'pinkProbe.cjs').write_text(ctrl,'utf8')
 sp.run(['node','pinkProbe.cjs','pinkProbe','--frames='+str(k)],cwd=d,timeout=160,check=True)
 print(n,'ok',flush=True)
with concurrent.futures.ThreadPoolExecutor(2) as pool:list(pool.map(test,shots))
