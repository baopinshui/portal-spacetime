from pathlib import Path
d=Path('tmp/seam-audit')
def weld(h):
 a=h.index("  range('sheet',()=>{",h.index('function meshes(g)'))
 b=h.index('  for(const upper of [true,false])',a)
 h=h[:b]+'''  // Use a physical opening once the cut is complete. Its rim uses the same
  // 80 segments per semicircle as the collar, so coverage agrees per MSAA sample.
  range('cutSheet',()=>{
    const bend=Math.PI*h,columns=[[-X,0],[-R-1,0]];
    for(let i=1;i<=40;i++){const a=i*Math.PI/80;columns.push([-R-Math.cos(a),Math.sin(a)]);}
    for(const x of [-.5*R,0,.5*R,R])columns.push([x,1]);
    for(let i=1;i<=40;i++){const a=i*Math.PI/80;columns.push([R+Math.sin(a),i===40?0:Math.cos(a)]);}
    columns.push([X,0]);
    const emit=(x,y,side)=>{const s=side>0?Y+bend-y:y-Y;return [x,s,0,0,0,side,x,s];};
    for(let i=1;i<columns.length;i++){
      const [x0,v0]=columns[i-1],[x1,v1]=columns[i];
      for(const side of [-1,1])for(const half of [-1,1]){
        quads(1,1,(u,v)=>{const x=u===0?x0:x1,edge=u===0?v0:v1;
          return emit(x,half*(v===0?edge:Y),side);});
      }
      quads(1,72,(u,v)=>{const x=u===0?x0:x1,s=v*bend;return [x,s,0,0,0,0,x,s];});
    }
  });
'''+h[b:]
 h=h.replace('...ranges.sheet','...(s.cut===1?ranges.cutSheet:ranges.sheet)')
 h=h.replace('kind==1 && build.x>0. && abs(leaf)','kind==1 && build.x>0. && build.x<1. && abs(leaf)').replace('if(cut>0. && abs(leaf)>.99 && r<0.)discard','if(cut>0. && cut<1. && abs(leaf)>.99 && r<0.)discard')
 return h
if __name__=='__main__':
 q=d/'fold';(q/'weld.html').write_text(weld((q/'fix.html').read_text(encoding='utf8')),encoding='utf8');(q/'weld.js').write_bytes((q/'scene.js').read_bytes())
