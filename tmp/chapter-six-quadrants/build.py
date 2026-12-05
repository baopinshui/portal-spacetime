from pathlib import Path
w=Path(__file__).resolve().parent
root=w.parents[1]
prev=w.parent/'chapter-five-matched-motion'
field=(prev/'field.js').read_text('utf8')
old=field[field.index('  const R=1.72'):field.index('  let A=oldA;')]
script=(w/'shot.js').read_text('utf8').replace('/*previous shot*/',old)
script=(prev/'timing.js').read_text('utf8')+'\n'+script
html=(root/'portal_realtime_v3_3.html').read_text('utf-8-sig')
# Distant cameras can no longer represent the last few micrometres of a
# mouth bound in a float measured from the lens. March the bounded interval
# in coordinates relative to its entry and return the original ray distance.
import re
def local_hit(match):
    s=match[0]
    if 'float l=lo,tauSeed=0.;' not in s:return s
    return (s.replace('float l=lo,tauSeed=0.;','vec4 entry=X+lo*K;float span=hi-lo,travel=0.,l=lo,tauSeed=0.;')
             .replace('if(l>hi)break;','if(travel>span)break;')
             .replace('pmLocateSeed(m,X+l*K','pmLocateSeed(m,entry+travel*K')
             .replace('min(hi-l+2.e-6','min(span-travel+2.e-6')
             .replace('l+=step;tauSeed','travel+=step;l=lo+travel;tauSeed'))
def local_spin(match):
    s=match[0]
    return (s.replace(' float M=2.*w*speed', ' float entry=lo;p=pmRotate(p+entry*rest.yzw,axis,-rate*entry);rest.yzw=pmRotate(rest.yzw,axis,-rate*entry);hi-=entry;lo=0.;\n float M=2.*w*speed')
             .replace('?(l>2.e-5','?(entry+l>2.e-5')
             .replace('||root>2.e-5','||entry+root>2.e-5')
             .replace('return root;', 'return entry+root;')
             .replace('min(mouthUnresolvedDistance,lo)','min(mouthUnresolvedDistance,entry)'))
html=re.sub(r'float pmSteadyHit\([^{]+\)\{.*?\n\}',local_spin,html,flags=re.S)
html=re.sub(r'float pmHit\([^{]+\)\{.*?\n\}',local_hit,html,flags=re.S)
anchor='syncParameters();syncCameraUI();initialize();'
assert html.count(anchor)==1
(w/'scene.html').write_text(html.replace(anchor,'(()=>{'+script+'})();\n'+anchor),'utf8')
driver=(w.parent/'chapter-five-vertical-hinges/render.cjs').read_text('utf8')
driver=driver.replace("file=path.join(dir,mode==='desk'?'desk.html':'field.html')","file=path.join(dir,'scene.html')")
a=driver.index("if(mode!=='desk')");b=driver.index('const range=',a)
driver=driver[:a]+'''let state;
for(let j=0;j<900;j++){await delay(250);state=await ev('window.portalDebug?.getState().render');if(state?.ready||state?.stopped)break;}
if(!state?.ready)throw Error('Native renderer '+JSON.stringify(state));
const audit=await ev('beginSix('+JSON.stringify(process.argv.includes('--half')?960:1920)+')');
fs.writeFileSync(path.join(out,'scene.json'),JSON.stringify(audit,null,2));
'''+driver[b:]
driver=driver.replace('range(0,1764)','range(0,393)').replace("(mode==='desk'?'deskFrame':'fieldFrame')+'('+i+')'","'sixFrame('+i+')'").replace("slice(0,900)","slice(0,3500)")
(w/'render.cjs').write_text(driver,'utf8')
