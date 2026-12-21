from pathlib import Path
w=Path(__file__).resolve().parent
source=w.parent/'chapter-five-winding-motion'
s=(source/'desk.html').read_text('utf8')
def swap(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
swap('world=vec3(d*mix(inner,outer,position.y),.045+normal.z*stock.y);','world=vec3(d*mix(inner,outer,position.y)+(1.-position.y)*holeShift,.045+normal.z*stock.y);')
swap('N.xy=rot*N.xy;world.xy=rot*world.xy;','N.xy=rot*N.xy;world.xy=rot*world.xy+holeShift;')
swap('uniform vec4 winding;uniform float leafAlpha;', 'uniform vec4 winding;uniform vec2 holeShift;uniform float leafAlpha;')
swap("const names='winding leafAlpha", "const names='holeShift winding leafAlpha")
swap('gl.uniform4fv(U.winding,wind);','gl.uniform2fv(U.holeShift,window.holeShift);gl.uniform4fv(U.winding,wind);')
swap('const shadowKey=[...wind,isolated,','const shadowKey=[...window.holeShift,...wind,isolated,')
a=s.rindex('    let az=(360');b=s.index('    window.showPaper',a)
s=s[:a]+'''    const t=k/60,phase=-.9+.47*t;
    window.holeShift=[1.14*Math.sin(phase),.61*Math.sin(.68*phase+.4)];
    const angle=.06+.42*t;
    window.wind=[angle,angle,1,.62];
    const aim=sheetAim.slice();aim[2]+=.34;const el=34*radians,dist=distance*.93;
    window.filmCamera={eye:toWorld([aim[0]+dist*.10,aim[1]-dist*Math.cos(el),aim[2]+dist*Math.sin(el)]),target:toWorld(aim),fov:37};
'''+s[b:]
s=s.replace('return PortalPaperRender.frame(1920,1080,paperOpts);','return PortalPaperRender.frame(1344,756,paperOpts);')
(w/'desk.html').write_text(s,'utf8')
d=(w.parent/'chapter-six-embedded-return/desk.cjs').read_text('utf8')
d=d.replace("cache=path.join(os.tmpdir(),'portal-ch6-embedded-return')","cache=dir")
a=d.index("await ev(fs.readFileSync(path.join(dir,'right.js')");b=d.index('ws.close();',a)
d=d[:a]+'''const out=path.join(dir,'paper');fs.mkdirSync(out,{recursive:true});
const frames=process.argv.includes('--scout')?[0,120,250,390]:Array.from({length:402},(_,i)=>i);
for(const k of frames){const file=path.join(out,'f'+String(k).padStart(4,'0')+'.jpg');
if(!fs.existsSync(file))fs.writeFileSync(file,Buffer.from(await ev("limitFrame("+k+").toDataURL('image/jpeg',.976).split(',')[1]"),'base64'));
}
'''+d[b:];(w/'desk.cjs').write_text(d,'utf8')

