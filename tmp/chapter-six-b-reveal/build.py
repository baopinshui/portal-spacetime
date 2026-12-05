from pathlib import Path
import json,os,re
w=Path(__file__).resolve().parent
prior=w.parent/'chapter-six-a-still'
transit=(w/'transit.js').read_text('utf8')
for name in ('scene.html','probe.html'):
    src=(prior/name).read_text('utf8')
    mark='  const middle=rig(mid),entry=rig(approach),last=rig(lastFrame);'
    assert src.count(mark)==1
    (w/name).write_text(src.replace(mark,transit+'\n'+mark).replace('return {approachClearance,delay','return {transitAudit,approachClearance,delay'),'utf8')
driver=(prior/'render.cjs').read_text('utf8').replace("'followFrame('+i+')'","'transitFrame('+i+')'").replace('range(0,593)','range(511,1024)')
(w/'render.cjs').write_text(driver,'utf8')
(w/'delivery').mkdir(exist_ok=True)
for k in range(406,511):
    name=f'f{k:04d}.jpg'
    if not (w/'delivery'/name).exists():os.link(prior/'delivery'/name,w/'delivery'/name)
cuts=[(406,593,'第六节_A门红移与穿门至B'),(593,799,'第六节_B门正面回望'),(799,1024,'第六节_B门频移_原速')]
encode=(prior/'encode.py').read_text('utf8')
(w/'encode.py').write_text(re.sub(r'^cuts=.*$',f'cuts={cuts!r}',encode,flags=re.M),'utf8')
edits=json.loads((prior/'edits.json').read_text('utf8'))
edits[-1][3]=cuts[0][2]+'.mp4'
(w/'edits.json').write_text(json.dumps(edits,ensure_ascii=False),'utf8')
(w/'relink.jsx').write_text((prior/'relink.jsx').read_text('utf8').replace('chapter-six-a-still','chapter-six-b-reveal'),'utf-8-sig')
install=(w.parent/'chapter-six-a-frequency/install.jsx').read_text('utf-8-sig').replace('chapter-six-a-frequency','chapter-six-b-reveal').replace('第六节_A门匀速翻转与静止B门.mp4',edits[-1][3]).replace('a===78597&&b===78874','a===79280&&b===79467').replace('a<79467&&b>78874','a<79898&&b>79467')
new=[[78874+a,78874+b,n+'.mp4'] for a,b,n in cuts[1:]]
(w/'append.jsx').write_text(re.sub(r'var edits=.*?;',f'var edits={json.dumps(new,ensure_ascii=False)};',install),'utf-8-sig')
