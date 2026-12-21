from arrival import *
for dr in (-1,1):
 for args in [(8,45,0,10,145,8,45),(30,69,0,5,150,30,69),(54,94,0,7,170,54,94),(81,125,0,7,160,81,125),(116,161,0,7,160,116,161),(54,94,-1,7,170,54,94),(130,176,-1,4,150,130,176),(190,235,0,4,150,190,235)]:
  fr=design(*args,dr); vals=np.array([nested(s) for s in fr]);inds=np.flatnonzero(vals>2);print(dr,args[:3],len(inds),round(vals.max()),np.split(inds,np.where(np.diff(inds)>1)[0]+1) and [(g[0],g[-1]) for g in np.split(inds,np.where(np.diff(inds)>1)[0]+1) if len(g)],flush=True)
