from arrival import *
import arrival
for j,par in enumerate([(75,115,0,85,220,75,115,-1),(140,180,0,105,180,140,180,-1),(54,94,0,7,170,54,94,-1)]):
 for lift in [2.5,4,6,8]:
  arrival.LIFT=lift;fr=design(*par);case=f'h{j}_{lift}';(w/(case+'.json')).write_text(json.dumps(fr,separators=(',',':')),'utf8')
