from arrival import *
import arrival, warnings
warnings.filterwarnings("ignore")
results=[]
# Precompute camera and A states independently of B; evaluate at interactive stride.
for lift in [0,1.1,2.]:
 arrival.LIFT=lift
 for a0,a1 in [(10,130),(105,180),(35,210),(85,220),(110,255),(150,255),(200,300),(6,72)]:
  for b0 in [12,34,53,80,110,140,165,195,220,244]:
   for delay in [0,-35]:
    par=(b0,b0+40,0,a0,a1,max(0,b0+delay),b0+40+delay,-1)
    fr=design(*par);vals=np.array([nested(v) for v in fr[::5]]);score=sum(np.sqrt(vals))
    results.append((score,lift,par)); 
    if score<.1:
     fine=np.array([nested(v) for v in fr])
     if fine.max()<2: print('CLEAR',lift,par,flush=True);sys.exit()
 print('BEST',sorted(results)[:3],flush=True)
print('all',sorted(results)[:20])
