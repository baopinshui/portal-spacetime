from build import *
sys.path.insert(0,str(d.parent/'chapter-six-intuition'))
from captions import captions
p=d.parent/'chapter-eight-pocket-return'
c=captions(d/'before.prproj')
assert [(a,b) for a,b,t in c[437:441]]==[(123531,123756),(123756,124059),(124059,124272),(124272,124615)]
print(c[437:441])
s=(p/'install.jsx').read_text('utf-8-sig').replace(p.name,d.name)
s=s[:s.index('var prev=')]+"""var prev=clips(0,123755,123756),next=clips(0,124272,124273);
if(prev.length!==1||!eq(prev[0],[0,122743,123756,'第八节_口袋维度_延续答案桌面.mp4',0,1013])||next.length!==1||!eq(next[0],[0,124272,124615,'第八节_不可能的_延续答案桌面.mp4',0,343]))throw Error('Reference shots changed');
var left=clips(1,123755,123756),right=clips(1,124272,124273);
if(left.length!==1||!eq(left[0],[1,122930,123756,'第八节_口袋维度引片淡出.mov',0,826])||right.length!==1||!eq(right[0],[1,124272,124615,'第八节_口袋维度引片淡出.mov',826,1169]))throw Error('Adjacent windows changed');
var priorSelected=prev[0].isSelected();
"""+s[s.index('var v,i,j,r,c,'):]
s=s.replace('clips(v,122743,123756).length||clips(v,124272,124615).length','clips(v,123756,124272).length')
s=s.replace(' s.setPlayerPosition(cursor);save();',' if(priorSelected&&!prev[0].isSelected())prev[0].setSelected(1,1);s.setPlayerPosition(cursor);save();')
assert 'clips(v,123756,124272).length' in s
(d/'install.jsx').write_text(s,encoding='utf-8-sig')
assert rows==json.loads((d/'rows.json').read_text('utf8'))
assert not (media/name).exists()
os.link(d/'window.mov',media/name)
print((media/name).stat().st_size)