from path import *
# Integrate over a 144-degree shutter in the room, retaining the exact mid-exposure sample
# for each outdoor texture. Outside images are assigned to groups of 3 neighbouring samples.
src=json.loads(Path('samples.json').read_text())
for k in range(6,215):
    count=49 if k<43 else 29 if k<177 else 3*len(src[k])
    out=[]
    for i in range(count):
        t=k+.40*((i+.5)/count-.5)
        m1,_,_=path(t)
        if k>=177:m1.update(outside=src[k][i//3]['outside'])
        out.append(m1)
    src[k]=out
Path('motion.json').write_text(json.dumps(src))
s=Path('render.cjs').read_text().replace("'samples.json'","'motion.json'").replace('gl.RGBA8,w,h,9','gl.RGBA8,w,h,49')
s=s.replace('frames[k].map(o=>o.outside!=null?', 'frames[k].map((o,i)=>o.outside!=null&&i%3===0?')
Path('motion.cjs').write_text(s)
