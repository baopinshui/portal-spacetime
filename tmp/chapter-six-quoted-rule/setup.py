import json
from pathlib import Path

w=Path(__file__).resolve().parent
prior=w.parent/'chapter-six-thought-sweep'
# Replay all three lines of the original conclusion. Align the old and new
# lead-ins first, then play the statement and its qualification together.
def sample(k,n,start,length):
    return start+round(k*(length-1)/(n-1))
source=[sample(k,134,82507,239) for k in range(134)]
source += [sample(k,356,82746,621) for k in range(356)]
assert len(set(source))==490 and source[134]==82746 and source[-1]==83366
(w/'source.json').write_text(json.dumps(source))
s=(prior/'film.js').read_text('utf8')
s=s.replace('const velocity=.018,offset=(frame-169)*velocity;', 'const offset=-169*.018+frame*.0065;')
(w/'film.js').write_text(s,'utf8')
r=(prior/'render.cjs').read_text('utf8').replace("path.join(dir,'desk.html')","path.resolve(dir,'../chapter-six-thought-sweep/desk.html')")
(w/'render.cjs').write_text(r,'utf8')
