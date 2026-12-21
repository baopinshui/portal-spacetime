from pathlib import Path
p=Path(__file__).resolve().parent/'plan.py'
s=p.read_text('utf8').replace('freq=k>=1\n  top=','freq=k>121\n  top=').replace("s=ease((k-43)*53/32,0,53);mode=S","s=ease((k-43)*53/32,0,53);mode=F")
s=s.replace("""if i==253:""","""if i in (240,251) and 0<edge<680:
   # Once the shared list has left with the outgoing view, inherit it on the
   # opening pane and let it travel to its full-screen position.
   x=edge;lo=edge;hi=1920;mode=F if i==251 or k<72 else S
   opacity=round(255*(1-ease(edge,430,680)));extra=None
  if i==253:""")
s=s.replace('if i==254:\n   if k<480:return []\n   c=299792458;a=.09;h=2*a/math.pi','if i==254:return []')
s=s.replace('if i==265 and 0<k<502:return []','if i==265:return []')
p.write_text(s,'utf8')

