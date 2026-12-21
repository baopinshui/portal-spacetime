from pathlib import Path
w=Path(__file__).resolve().parent
s=(w/'shot.html').read_text('utf8')
s=s.replace('if(fields.z>.5)solidColor=(uSolidColor==1||uSolidColor==2||uSolidColor==4)?esPalette(0.,uSolidColor==1?uSolidRange.x:uSolidRange.y):vec3(1.,.48,.12);','if(fields.z>.5)solidColor=vec3(1.,1.,0.);')
s=s.replace('solidColor=esPalette(stress,uSolidRange.x);','solidColor=fields.w>.5 ? vec3(.01,1.,.02) : vec3(1.,.01,1.);')
(w/'mask.html').write_text(s,'utf8')
(w/'mask.cjs').write_text((w/'render.cjs').read_text('utf8').replace('18715/shot.html','18715/mask.html'),'utf8')
