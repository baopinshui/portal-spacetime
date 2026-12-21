from pathlib import Path
w=Path(__file__).resolve().parent
s=(w/'shot.html').read_text('utf8')
s=s.replace('float shade=.90+', 'float shade=.90+') 
target='solidColor=chapterPalette(stress/uSolidRange.x);'
s=s.replace(target,'''solidColor=fields.w>.5?vec3(.04,.97,.12):vec3(.98,.05,.92);''').replace('if(fields.z>.5)solidColor=chapterPalette(0.);','if(fields.z>.5)solidColor=vec3(.98,.92,.04);')
(w/'mask.html').write_text(s,'utf8')
r=(w/'render.cjs').read_text('utf8').replace('18714/shot.html','18714/mask.html')
(w/'mask.cjs').write_text(r,'utf8')
