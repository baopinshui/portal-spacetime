from pathlib import Path
w=Path(__file__).resolve().parent;old=w.parent/'chapter-six-outline-return'
file='第七节_凝胶法向断面应力与章节标题.mp4'
s=(old/'insert.jsx').read_text('utf8').replace('start=107400,end=107826','start=107826,end=108551').replace('chapter-six-outline-return/before.prproj','chapter-seven-gel-title/before.prproj').replace('第六节_从问号描边拉远回到构造原则.mp4',file).replace('at(0,106028)','at(0,107400)').replace('第六节_自由飞入B门蓝移侧至测地线终点.mp4','第六节_从问号描边拉远回到构造原则_双门静止镜头环绕.mp4')
(w/'insert.jsx').write_text(s,'utf8')
dest=w/'program';dest.mkdir(exist_ok=True)
s=(old/'proof-orbit.jsx').read_text('utf8').replace('chapter-six-outline-return/orbit-program','chapter-seven-gel-title/program')
i=s.index('var frames=');j=s.index(';',i);ks=[-1,0,60,190,270,344,420,477,518,724]
s=s[:i]+'var frames='+str([107826+k for k in ks])+s[j:];(w/'proof.jsx').write_text(s,'utf8')
