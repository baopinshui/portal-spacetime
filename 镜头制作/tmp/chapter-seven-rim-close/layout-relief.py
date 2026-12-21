exec(open(__file__.replace('layout-relief.py','read-depth.py'),encoding='utf-8-sig').read().split('for txt,')[0])
from PIL import ImageFont,ImageDraw
bad=(x<1.82)
rows=json.loads((w/'layout.json').read_text('utf8'))
for row in rows[:2]:
 txt,l,t,sz=row;best=None
 for dy in range(-28,41,4):
  for dx in range(-24,65,4):
   miss=[]
   for i,ch in enumerate(txt):
    j=l+i*sz;mask=ink[t:t+sz,j:j+sz];miss.append(bad[t+dy:t+dy+sz,j+dx:j+dx+sz][mask].mean())
   # Let the foreground intersect both glyphs. Preserve their recognizable strokes.
   if len(txt)==7:
    score=max(0,miss[1]-.59)+max(0,.21-miss[1])+max(0,miss[2]-.45)+max(0,.08-miss[2]) + .5*max(0,max(miss[3:])-.22)
   else:score=max(miss)
   score+=.00012*(abs(dx)+abs(dy))
   if best is None or score<best[0]:best=score,dx,dy,miss
 _,dx,dy,miss=best;row[1]+=dx;row[2]+=dy;print(txt,dx,dy,[round(float(v),2) for v in miss])
(w/'layout.json').write_text(json.dumps(rows,ensure_ascii=False),'utf8')
from prepare import ink as stamp
stamp(rows)
