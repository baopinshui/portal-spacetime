from audit import *
from make import state,pixels
jobs={104:[200,480],107:[200],120:[440],121:[30,60],126:[218,246,710,1250],128:[5,58],129:[240,450],133:[170,245],138:[60,165,266],139:[6],238:[170,310],239:[200],240:[28]}
out=[]
for i,ks in jobs.items():
 c=base[i]
 for k,im in zip(ks,frames(c,[c['a']+k for k in ks])):
  n=k+c['a'];v=state(i,k);v=[(*r[:-1],tuple((*line,0) for line in r[-1])) for r in v]
  ink=pixels(v,(0,0,1920,1080));q=Image.fromarray(im).convert('RGBA');q.alpha_composite(ink)
  ll=q.crop((0,0,650,460));ll.thumbnail((310,218))
  tile=Image.new('RGB',(310,240),'#222222');tile.paste(ll);ImageDraw.Draw(tile).text((5,219),str(i)+'+'+str(k)+'  '+tc(n),font=font);out.append(tile)
for a in range(0,len(out),12):
 q=Image.new('RGB',(310*4,240*((min(12,len(out)-a)+3)//4)));[q.paste(tile,((k%4)*310,(k//4)*240)) for k,tile in enumerate(out[a:a+12])];q.save(w/f'extra{a}.jpg',quality=93)
