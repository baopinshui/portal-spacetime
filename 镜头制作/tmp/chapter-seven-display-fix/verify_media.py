from check_pixels import image,error
from correct import info,w,rows,dest,scope,curve
from pathlib import Path
import json,numpy as np
# Samples include pure simulation, the three mixed transitions, and the native volume segment.
samples={111663:120,113147:90,113265:41,113562:22,113598:255,114153:88,114297:20,114337:110,114931:290,116056:22,116971:22,117438:96,117729:180,118020:85,118337:195,118654:225,119105:124,119432:390,120155:175,120455:32}
tests=[]
for v,a,b,ip,src,*_ in rows:
    out=dest/Path(src).name
    orig,done=info(src),info(out)
    assert all(orig[k]==done[k] for k in ('nb_frames','width','height','avg_frame_rate'))
    k=samples[a];A=image(src,k);B=image(out,k)
    h,z=A.shape[:2];(x,y,X,Y),bars=scope(a,k,z,h)
    expected=curve(A[::3,::3,:]/255)
    mask=np.zeros((h,z),bool);mask[y:Y,x:X]=1
    for x,y,X,Y in bars:mask[y:Y,x:X]=0
    mask=mask[::3,::3]
    smallA=A[::3,::3];smallB=B[::3,::3]
    if a==117729:
        nat=image(w/'volume.mp4',291+k-155);ref=image(w/'untreated-volume.mp4',291+k-155)
        expected=np.clip(smallA.astype(np.int16)+nat[::3,::3].astype(np.int16)-ref[::3,::3],0,255)
    fit=error(smallB[mask],expected[mask]);change=error(smallA[mask],smallB[mask])
    assert fit<3.5 and change>3,(a,fit,change)
    e=0
    if a in (116056,116971,120455):
        e=error(smallA[~mask],smallB[~mask]);assert e<2.5,(a,e)
    tests.append([a,k,fit,change,e]);print(a,k,fit,change,e,flush=True)
(w/'verified-media.json').write_text(json.dumps(tests),'utf8')
