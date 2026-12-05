from pathlib import Path
root=Path('.');d=root/'tmp/paper-grid'
src=root/'embedding/paper-render.js';old='''    float ring=uv.x*64.,dw=fwidth(ring),stroke=abs(fract(ring+.5)-.5);
    float pencil=1.-smoothstep(.026-dw*.48,.032+dw*.55,stroke);'''
new='''    // Lines of constant perimeter and meridian distance form the surface chart.
    vec2 grid=uv*vec2(64.,7.),pixel=max(fwidth(grid),vec2(.00001));
    vec2 dist=abs(fract(grid+.5)-.5);
    vec2 lines=1.-smoothstep(vec2(.026)-pixel*.48,vec2(.032)+pixel*.55,dist);
    float pencil=max(lines.x,lines.y);'''
def patch(p):
 data=p.read_bytes();o,n=old.encode(),new.encode()
 if o not in data:o=o.replace(b'\n',b'\r\n');n=n.replace(b'\n',b'\r\n')
 assert data.count(o)==1,p;p.write_bytes(data.replace(o,n))
# Edit the common material plus its compiled entry and the inherited production shot sources.
for f in [src,root/'portal_embedding_studio.html',*[root/'tmp'/f/'desk.html' for f in ['seam-audit/fold','seam-audit/band','induced-metric','metric-orbit','static-observers']]]:patch(f)
for name,source in [('fold','seam-audit/fold'),('observers','static-observers')]:
 q=d/name;q.mkdir(exist_ok=True);s=root/'tmp'/source
 for n in ['scene.js','desk.html']:(q/n).write_bytes((s/n).read_bytes())
 # Reuse the encoder pipe for both shots. Keep the original source JPEG quality.
 r=(root/'tmp/seam-audit/fold/render.cjs').read_text(encoding='utf8')
 if name=='observers':r=r.replace('length:1124','length:464').replace('image/jpeg",.965','image/jpeg",.98').replace("'--headless=new'","'--disable-accelerated-2d-canvas','--headless=new'").replace("'16','-pix_fmt'","'15','-pix_fmt'")
 (q/'render.cjs').write_text(r,encoding='utf8')
