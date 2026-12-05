from pathlib import Path
d=Path('tmp/cone-readability')
source=Path('tmp/cone-cutout')
frames=[26835,26836,27043,27071,27188,27235,27236,27463,27712,27947]
s=(source/'proof.jsx').read_text('utf-8-sig').replace('cone-cutout','cone-readability').replace('26835,26836,26880,26962,27056,27297,27402,27577',','.join(map(str,frames)))
(d/'proof.jsx').write_text(s,'utf-8-sig')
s=(source/'verify.py').read_text('utf-8-sig').replace('cone-cutout','cone-readability').replace('26836,26880,26962,27056,27297,27402,27577',','.join(map(str,frames[1:]))).split('from PIL import Image')[0]
(d/'verify.py').write_text(s,'utf8')
