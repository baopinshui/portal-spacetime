from pathlib import Path
import re
w=Path(__file__).resolve().parent
def reuse(folder,file):
 return (w.parent/folder/file).read_text('utf-8-sig').replace(folder,w.name)
def src(file):
 return reuse('chapter-eight-pocket',file)
s=reuse('chapter-eight-gel-split','relink.jsx').replace('edits.json','relinks.json')
(w/'relink.jsx').write_text(s,'utf8')
s=src('install.jsx').replace("0,138652,138904,'第八节_钢块反弹_应力与塑性应变.mp4'","0,138904,140073,'第八节_钢块叠化至纸面.mp4'").replace('before.prproj','appending.prproj').replace('口袋维度引片及红叉','有限厚度门与尺度和乐')
(w/'install.jsx').write_text(s,'utf8')
keys=[139929,139997,140031,140052,140072,140073]+[140073+i for i in [153,292,342,387,437,541,974,1147,1315,1545,1819,2090,2278,2374,2458,2609,2760,2900,3160]]
s=re.sub(r'var samples=\[.*?\]','var samples='+str(keys),src('check.jsx'))
(w/'check.jsx').write_text(s,'utf8')
s=src('review.py').replace('assert not a-b and b-a==Counter(video_row(v,l,r,name) for l,r,name,_,v in rows)',"""relinks=json.loads((w/'relinks.json').read_text('utf8'))
assert a-b==Counter(video_row(v,l,r,old) for l,r,old,n,v in relinks)
assert b-a==Counter(video_row(v,l,r,name) for l,r,name,_,v in rows)+Counter(video_row(v,l,r,n) for l,r,old,n,v in relinks)""").replace('cap[495:499]','cap[499:510]').replace('if j<2:',"if j in (4,5):").replace('if j==1:',"if j==5:").replace('sheet=Image.new',f'assert len(files)=={len(keys)}\nsheet=Image.new')
(w/'review.py').write_text(s,'utf8')
