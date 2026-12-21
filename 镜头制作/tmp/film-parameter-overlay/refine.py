from pathlib import Path
w=Path(__file__).resolve().parent
p=w/'plan.py';s=p.read_text('utf8')
s=s.replace('if i in (6,43):c=299792458','if i==6:c=299792458\n  if i==43:h=2*a/math.pi;freq=True')
s=s.replace('if i==103:\n  edge=round(960*ease(k,0,85))\n  x=min(0,edge-960);hi=edge','if i==103:mode=S')
s=s.replace('if k>0:extra=(0,540,\'cam\',F)',"""if k>0:
   mode=F;extra=(0,540,'cam',S)
  if k>=121:freq=False""")
s=s.replace('if i==121:\n  top=',"if i==121:\n  freq=k>=1\n  top=")
s=s.replace('if i in (125,126,127):mode=F',"""if i==126:
  edge=round(960*ease(k,698,784)*(1-ease(k,1358,1450)))
  mode=F if 619<k<1549 or k>=1688 else S
  if edge>0:
   extra=(edge,0,'cam',F);mode=S
 if i==127:mode=F""")
s=s.replace('24<=k<250','24<=k<=414')
s=s.replace('if k<426:return []','if k<480:return []')
s=s.replace('mode=F if k<=171 else S','mode=F')
s=s.replace('mode=F if k<72 else S',"""edge=round(960*(1-ease(k,0,84)))
   if edge>0:
    x=edge-960;hi=edge;mode=F
    if k>=72:extra=(edge,0,'cam',S)
   else:mode=S""")
s=s.replace("else:h=2*a/math.pi;mat='尘埃'","else:h=2*a/math.pi;mat='尘埃'\n  if i==260 and lattice[k]['dust'][1]==0:mat=None")
s=s.replace("if i>=262:\n   mode=F;motion=", "if i==261 and k>=1246:\n   motion='门绕距门心 3 m 的轴翻转';omega='ω ≈ 0.133 rad/s'\n  if i>=262:\n   mode=F;motion=")
s=s.replace('ARCHIVE={}',"""ARCHIVE={i:[('archive',0,'场景参数：原录屏未附设置')] for i in (7,8,9)}""")
p.write_text(s,'utf8')
p=w/'make.py';s=p.read_text('utf8').replace('if i in (240,251):return (0,156,1300,205)','if i in (126,240,251):return (0,156,1300,206)').replace('return (0,156,336,205)','return (0,156,336,206)')
p.write_text(s,'utf8')
