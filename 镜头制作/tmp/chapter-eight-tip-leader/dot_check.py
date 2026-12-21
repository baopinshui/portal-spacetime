from curve import *
v=cv2.VideoCapture(str(here/names[0]))
assert v.isOpened() and v.get(cv2.CAP_PROP_FPS)==60
weak=[]
strength=[]
for k in range(dur):
    ok,im=v.read()
    assert ok
    if k<=launch:continue
    idx,line,tip,_=state(k)
    assert np.array_equal(leader(tip)[-1],tip)
    if k<launch+16:continue
    x,y=np.rint(tip).astype(int)
    tile=im[y-14:y+15,x-14:x+15].astype(np.int16)
    b,g,r=tile.transpose(2,0,1)
    radius=np.hypot(*np.mgrid[-14:15,-14:15])
    assert im[y-2:y+3,x-2:x+3].mean()<82,(k,tip)
    # Look for the orange leader in a narrow annulus just outside the dark tip.
    marker=(r-g>43)&(g-b>26)&(r>150)&(radius>=6)&(radius<=12)
    if marker.sum()<4:weak.append((k,int(marker.sum())))
    strength.append(int(marker.sum()))
assert not v.read()[0]
print('exact geometry',dur-launch-1,'solid raster frames',len(strength),'min contact',min(strength),'exceptions',weak[:25])
assert not weak

