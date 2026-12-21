from pathlib import Path
d=Path(__file__).resolve().parent
s=(d.parents[1]/'Weyl-3+1D.html').read_text(encoding='utf8')
def rep(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b)
rep('  const chairStart=data.length;chair();','''  slab(.65,1,.030,1288/138,936/138,.025,0,[.91,.885,.80],13,.018);
  contacts.push([.65,1,1288/138,936/138,0]);
  const chairStart=data.length;chair();''')
rep('    if(material==1){','''    if(material==13){albedo*=.993+.014*noisePaper(p.xy*26.);gloss=10.;spec=.014;}
    if(material==1){''')
rep('gl.uniformMatrix3fv(loc.seatAxes,false,[x,-y,0,y,x,0,0,0,1]);','gl.uniformMatrix3fv(loc.seatAxes,false,a.axes??[x,-y,0,y,x,0,0,0,1]);')
rep('Math.max(0,a.pos[2]/u-chairShape.half)','a.gap==null?Math.max(0,a.pos[2]/u-chairShape.half):a.gap/u')
rep(' prepareChair(group);',''' prepareChair(group);
 window.chairGeometry={...chairShape,vertices:Array.from({length:group.length/12},(_,j)=>chairVertex(group,j*12))};''')
rep(' c*=1.-.075*dot(xy,xy)/(1.+dot(xy,xy));',''' if(h.id==WALL||h.id==FLOOR||h.id==TOP)c*=.95;''')
(d/'take.html').write_text(s,encoding='utf8')
