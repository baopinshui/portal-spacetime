from pathlib import Path
w=Path(__file__).resolve().parent
p=w/'prepare.py';s=p.read_text('utf-8-sig');a=s.index(" q=np.array(p['q']);look=");b=s.index('def packets(',a)
s=s[:a]+""" return np.nan_to_num(final,nan=0.)
"""+s[b:];s=s.replace("dest=w/'mesh'","dest=w/'mesh-title'").replace("[:,:3,:2]=uv[ids];a['material'][:,3:,:2]=uv[ids]","[:,:3,:3]=uv[ids];a['material'][:,3:,:3]=uv[ids]")
s=s.replace("[['第七节',665,235,62],['一切问题的解答',600,330,107],['动态弯曲时空背景下的',643,534,77],['相对论性有限元模拟',747,650,79]]","[['第七节',452,141,88],['一切问题的解答',466,257,150],['动态弯曲时空背景下的',533,488,109],['相对论性有限元模拟',639,638,112]]")
p.write_text(s,'utf8')
b=w/'build.py';s=b.read_text('utf-8-sig').replace('"\'mesh/\'"','"\'mesh-title/\'"')
pos=s.index("s=s.replace('window.gelMounted")
s=s[:pos]+'''import numpy as np
end=json.loads((w/'poses.json').read_text('utf8'))[-1]
eye=np.array(end['q']);fw=np.array(end['aim'])-eye;dist=np.linalg.norm(fw);fw/=dist;rr=np.cross(fw,end['up']);rr/=np.linalg.norm(rr);uu=np.cross(rr,fw)
G=lambda v:'vec3('+','.join(f'{n:.10f}' for n in v)+')'
focal=.5/np.tan(np.deg2rad(end['fov'])/2)
# Divide homogeneous surface coordinates at the physical fragment hit.
# Depth of relief produces a bounded parallax, expressed in output pixels.
surface=f"""vec3 reference=mix(attr.xyz,point.xyz,smoothstep(.475,.493,uRimTime.x));
 vec3 d=reference-{G(eye)};
 float depth=dot(d,{G(fw)});
 vec2 uv=vec2(.5)+vec2(1.,-1.777777778)*{focal:.10f}*vec2(dot(d,{G(rr)}),dot(d,{G(uu)}))/depth;
 float relief=tanh(3.0*(depth-{dist:.9f}));
 uv+=vec2(.0042,-.0076)*relief;"""
s=s.replace('vec2 uv=attr.xy;',surface)
''' +s[pos:]
b.write_text(s,'utf8')
