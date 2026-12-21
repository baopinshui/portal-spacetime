from video import *
def fetch(path):
    return Image.open(path).convert('RGB')
def small(pic):
    return pic.resize((480,270),Image.Resampling.LANCZOS)
def measure(a,b):
    return cv2.absdiff(np.asarray(a)[:235],np.asarray(b)[:235]).mean()
sheet=Image.new("RGB",(1440,810))
sel=[-232,-1,0,450,590,910,1048,1160,1594]
err=[]
for k in frames:
    im=small(fetch(work/f'pr-{base+k}.png'))
    if k in sel:
        j=sel.index(k);sheet.paste(im,(480*(j%3),270*(j//3)))
    if k>=-60:
        diff=measure(im,fetch(work/'A'/f'ref{k}.png'))
        err.append((diff,k))
    if k>=496:
        # Exclude the three-pixel support of the Lanczos kernel at the divider.
        r=(243,0,480,270)
        assert np.array_equal(np.asarray(fetch(work/'A'/f'ref{k}.png').crop(r)),np.asarray(fetch(work/'B'/f'ref{k}.png').crop(r)))
print('max err',max(err))
sheet.save(work/'pr.jpg',quality=96)
for name,a,b in [('fall',0,1595),('orbit',-664,0),('approach',354,1595)]:
    x=np.loadtxt(work/(name+'.csv'),delimiter=',')
    print(name,len(x),x[:,2].max(),x[:,3].min(),x[:,4].max())
    assert np.array_equal(x[:,0],np.arange(a,b)) and np.isfinite(x).all()
    if name=='approach':assert np.diff(x[:,5]).min()>0
assert max(err)[0]<4
