from pathlib import Path
import sys,json
p=Path(__file__).resolve().parent
prior=p.parent/'chapter-eight-ray-chain'
sys.path.insert(0,str(prior))
import camera as move
# Retain the sheet, phase, speed and lens of the outgoing shot throughout the reveal.
idx=list(range(291))
data={str(k):move.frame(move.N+k) for k in idx}
for k in (0,144,290):
    f=data[str(k)]
    print(k,f['time'],f['rate'],f['camera']['state']['q'],f['fov'])
(p/'background.json').write_text(json.dumps(data,separators=(',',':')),'utf8')
(p/'pending.json').write_text(json.dumps(dict(id='background',frames=idx,w=1920,ss=2)),'utf8')
(p/'pending.json').rename(p/'job.json')
