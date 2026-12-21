from survey import *
def pairList():
 for p in sorted((w/'ab').glob('*_0.png')):
  n,f,s=p.stem.split('_')
  k=int(f)
  if n=='pocket-orbit' and k>=858:continue
  first=rows[{'clock-edges':325,'clock-normal':325,'backout':332,'future':333,'zoom-chain':341,'pocket-orbit':342,'zero-pair':346,'wave-follow':353,'ray-chain':357,'shrinking-gate':361}[n]][1]
  if n=='zero-pair' and k>=65:first+=480
  pos=first+k
  j=next(j for j,row in enumerate(rows) if row[0]==1 and row[1]<=pos<row[2])
  a,b=[cv2.imread(str(p.with_name(f'{n}_{k}_{i}.png'))) for i in (0,1)]
  diff=cv2.absdiff(a,b).max(axis=2)
  yield pos,j,(n,k),a,b,float((diff>8).mean()*100)
if __name__=='__main__':
 allimg=[]
 for pos,j,(n,k),a,b,percent in sorted(pairList()):
  v,start,end,o,p,_,_=rows[j]
  cp=cv2.VideoCapture(p);cp.set(cv2.CAP_PROP_POS_FRAMES,o+pos-start);ret,s=cp.read();cp.release()
  assert ret
  s=cv2.resize(s,(640,360),interpolation=cv2.INTER_AREA)
  print(tc(pos),j,n,k,round(percent,2),'d',round(cv2.absdiff(a,s).mean(),1),round(cv2.absdiff(b,s).mean(),1),flush=True)
  if (n,k) in [('clock-edges',0),('clock-edges',731),('future',619),('zoom-chain',216),('wave-follow',-36),('shrinking-gate',143)]:
   allimg.append(cv2.resize(np.hstack([s,a,b]),(912,171),interpolation=cv2.INTER_AREA))
 cv2.imwrite('match.jpg',np.vstack(allimg))
