from pathlib import Path
d=Path('tmp/overhead-desk')
s=Path('tmp/editorial1129/relink.jsx').read_text('utf-8-sig').replace("e[0]+'.mp4'","e[0]+'_无角注.mp4'").replace("newFile=File(base+e[0]+'_无角注.mp4')","newFile=File(base+e[0]+'_桌面俯视.mp4')")
(d/'relink.jsx').write_text(s,'utf-8-sig')
s=Path('tmp/editorial1129/proof.jsx').read_text('utf-8-sig').replace('27070,27089,27590,28200','27056,27297,27402,27577').replace('tmp/editorial1129','tmp/overhead-desk')
(d/'proof.jsx').write_text(s,'utf-8-sig')
