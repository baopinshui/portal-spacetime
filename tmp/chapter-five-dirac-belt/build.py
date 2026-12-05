from pathlib import Path
import os, re

w=Path(__file__).resolve().parent
prev=w.parent/'chapter-five-winding-return'
wind=w.parent/'chapter-five-winding-motion'
first,cut,end=67871,68123,68822
fade=196
paper='第五节_分屏退回桌面嵌入全景'
belt='第五节_狄拉克纽带与方块两圈复原'
def replace(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)

s=(wind/'desk.html').read_text('utf8')
s=replace(s,'function geometryBuffer(gl,environment){',(w/'belt.js').read_text('utf8').replace('__BELT_SAMPLES__',(w/'positions.b64').read_text('ascii'))+'\nwindow.DiracBelt=DiracBelt;\nfunction geometryBuffer(gl,environment){')
s=replace(s,'const paper=geometryBuffer(gl,false),environment=geometryBuffer(gl,true),depth=shadowTarget(gl);',
          'const paper=geometryBuffer(gl,false),environment=geometryBuffer(gl,true),belt=geometryBuffer(gl,true),depth=shadowTarget(gl);let beltAngle=null,beltCount=0;')
s=replace(s,'    const shadowKey=[...wind,', '''    const mode=window.shotSubject||'paper',spin=window.shotSpin||0;
    if(mode==='belt' && spin!==beltAngle){
      const points=DiracBelt.mesh(spin,g);beltAngle=spin;beltCount=points.length/12;
      gl.bindBuffer(gl.ARRAY_BUFFER,belt.buffer);gl.bufferData(gl.ARRAY_BUFFER,points,gl.DYNAMIC_DRAW);
    }
    function drawBelt(){gl.bindVertexArray(belt.vao);gl.uniform1i(U.kind,0);gl.drawArrays(gl.TRIANGLES,0,beltCount);}
    const shadowKey=[mode,mode==='belt'?spin:0,...wind,''')
s=replace(s,'      solid();veil();','      if(mode==="paper"){solid();veil();}else if(mode==="belt")drawBelt();')
s=replace(s,'    solid();gl.enable(gl.BLEND);','    if(mode==="belt")drawBelt();\n    if(mode==="paper"){solid();gl.enable(gl.BLEND);')
s=replace(s,'gl.depthMask(false);veil();gl.depthMask(true);gl.disable(gl.BLEND);','gl.depthMask(false);veil();gl.depthMask(true);gl.disable(gl.BLEND);}')
s=replace(s,'const aim=sheetAim.slice();aim[2]+=.30*blend;', 'const reveal=ease(k,1758,1863);const aim=sheetAim.slice();aim[2]+=.30*blend+.19*reveal;')
s=replace(s,'el=30*radians+2*radians*blend;', 'el=(30+2*blend+5.5*reveal)*radians;')
s=replace(s,'    if(material==1){\n      float grit=', '''    if(material==15){
      vec2 footprint=max(fwidth(uv),vec2(.0001));
      vec2 lo=1.-abs(mod(uv-.5*footprint,2.)-1.),hi=1.-abs(mod(uv+.5*footprint,2.)-1.);
      vec2 wave=clamp((hi-lo)/footprint,-1.,1.);
      albedo*=mix(.38,1.,.5-.5*wave.x*wave.y);
      gloss=23.;spec=.08;
    }else if(material==12||material==13){
      float transverse=min(uv.x,1.-uv.x);
      float seam=1.-smoothstep(.012,.023+fwidth(uv.x),abs(transverse-.081));
      float stitch=.42+.58*smoothstep(.22,.43,fract(uv.y*16.));
      albedo=mix(albedo,vec3(.96,.81,.58),.72*stitch*seam);
      albedo*=.98+.035*noisePaper(uv*vec2(.7,2.3));
      gloss=15.;spec=.055;
    }else if(material==1){
      float grit=''')
(w/'desk.html').write_text(s,'utf8')
page="""<!doctype html><meta charset=utf-8><iframe id="desk" src="desk.html"></iframe><script>
const out=document.createElement('canvas');out.width=1920;out.height=1080;
const ctx=out.getContext('2d',{alpha:false});
const ease=x=>{const t=Math.min(1,Math.max(0,x));return t**3*(10+t*(-15+6*t));};
let d;
window.addEventListener('load',()=>{
  d=document.getElementById('desk').contentWindow;
  window.readyToRender=typeof d.limitFrame==='function' && !!d.DiracBelt;
});
function shotFrame(i){
  const k=i+1562;d.shotSpin=d.DiracBelt.angle(i-252);
  function layer(mode,opacity){
    if(opacity<=0)return;
    d.shotSubject=mode;ctx.globalAlpha=opacity;ctx.drawImage(d.limitFrame(k),0,0);
  }
  if(i<252){
    const fade=ease((i-196)/55);
    if(fade<1)layer('paper',1);layer('empty',fade);
  }else{
    const show=ease((i-251)/26);
    if(show<1)layer('empty',1);layer('belt',show);
  }
  ctx.globalAlpha=1;
  return out.toDataURL('image/jpeg',.974).split(',')[1];
}
</script>"""
(w/'scene.html').write_text(page,'utf8')
runner=(wind/'render.cjs').read_text('utf8').replace('Array.from({length:1562},(_,i)=>i)','Array.from({length:754},(_,i)=>i+197)')
(w/'render.cjs').write_text(runner,'utf8')
frames=w/'delivery';frames.mkdir(exist_ok=True)
for i in range(fade+1):
    f=f'f{i:04d}.jpg'
    if not (frames/f).exists():os.link(prev/'delivery'/f,frames/f)
enc=(wind/'encode.py').read_text('utf8').replace('range(1562)','range(951)')
enc=re.sub(r'^clips = .*$', 'clips = '+repr([(0,252,paper+'_纸面淡出'),(252,699,belt)]),enc,flags=re.M)
(w/'encode.py').write_text(enc,'utf8')
install=(prev/'install.jsx').read_text('utf8').replace(prev.name,w.name)
install=replace(install,'第五节_双门异速与孔道累计缠绕_A门特写.mp4',paper+'.mp4')
install=re.sub(r'var edits=\[.*?\];',f'var edits=[[{cut},{end},"{belt}.mp4"]];',install)
install=replace(install,'a===67194&&b===67871','a===67871&&b===68123')
install=replace(install,'previous.fsName)joined=true;', 'previous.fsName){joined=true;paperClip=c;}')
install=replace(install,'var tr=s.videoTracks[0],joined=false','var paperClip=null,paperChanged=false,tr=s.videoTracks[0],joined=false')
install=replace(install,'a<68123&&b>67871','a<68822&&b>68123')
install=replace(install,'    function save(){','''    var fresh=File(base+'第五节_分屏退回桌面嵌入全景_纸面淡出.mp4'),used=0;
    if(!fresh.exists||!paperClip.projectItem.canChangeMediaPath()||Number(paperClip.inPoint.ticks)!==0||Number(paperClip.outPoint.ticks)/T!==252)throw Error('纸面素材状态有变');
    for(var n=0;n<p.sequences.numSequences;n++)for(var v=0;v<p.sequences[n].videoTracks.numTracks;v++){
        var cls=p.sequences[n].videoTracks[v].clips;
        for(var j=0;j<cls.numItems;j++)if(cls[j].projectItem&&cls[j].projectItem.getMediaPath()===previous.fsName)used++;
    }
    if(used!==1)throw Error('纸面镜头有其他引用');
    function save(){''')
install=replace(install,'    try{\n        for','''    try{
        paperClip.projectItem.changeMediaPath(fresh.fsName,true);
        paperChanged=paperClip.projectItem.getMediaPath()===fresh.fsName;
        if(!paperChanged||paperClip.projectItem.getOutPoint(1).ticks/T!==252)throw Error('纸面重连失败');
        for''')
install=replace(install,'    }catch(err){','    }catch(err){\n        if(paperChanged)paperClip.projectItem.changeMediaPath(previous.fsName,true);')
install=replace(install,'pos/T>=67871&&pos/T<68123?pos:String(67919*T)','pos/T>=68166&&pos/T<68822?pos:String(68181*T)')
(w/'install.jsx').write_text(install,'utf8')
proof=(prev/'proof.jsx').read_text('utf8').replace(prev.name,w.name)
(w/'proof.jsx').write_text(re.sub(r'frames=\[.*?\]','frames=[195,222,251,277,423,598,778,950]',proof),'utf8')
