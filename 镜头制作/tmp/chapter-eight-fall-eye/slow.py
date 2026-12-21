from film import *
from plot import ft
import shutil
saved=work/'slow'
saved.mkdir(exist_ok=True)
length=flight.count+120
first=229
origin=start+release
finish=origin+length
target='第八节_双向自由落体_固有时渐慢.mp4'
ref=[0,14,59,186,227,228,229,230,241,249,257,266,287,304,319,335,355,360,369,374,375,376]
def clock(n):
    if n<=first:return n/60
    # Make the remaining proper time decay exponentially, with unit derivative
    # at the join and a small quadratic exponent correction to hit the same final sample.
    rest=flight.limit-first/60
    span=(length-1-first)/60
    x=(n-first)/60
    delta=math.log(rest/(flight.limit-(flight.count-1)/60))-span/rest
    return flight.limit-rest*math.exp(-x/rest-delta*(x/span)**2)
def render_raw():
    cam=Camera(2)
    (saved/'rgb').mkdir(exist_ok=True)
    with (saved/'metrics.csv').open('a',newline='') as f:
        for j in range(first+1,length):
            path=saved/'rgb'/f'{j}.rgb'
            if path.exists():continue
            im,m=cam.image(release+j,proper=clock(j))
            im.tofile(path.with_suffix('.part'))
            path.with_suffix('.part').rename(path)
            csv.writer(f).writerow([j,*m])
            if j%20==0 or j==length-1:print(j,m,flush=True);f.flush()
    x=np.loadtxt(saved/'metrics.csv',delimiter=',')
    assert np.array_equal(x[:,0],np.arange(first+1,length))
    assert np.isfinite(x).all() and x[:,5].min()>0 and x[:,7].max()<.001 and x[:,8].min()>0
    assert np.array_equal(x[:,1],[clock(i) for i in range(first+1,length)])
    assert clock(length-1)==(flight.count-1)/60
    print('end frame diff',cv2.absdiff(np.fromfile(path,np.uint8),np.fromfile(raw/'449.rgb',np.uint8)).mean())
    steps=np.diff([clock(j) for j in range(first-1,length)])
    assert np.all(steps>0) and np.all(np.diff(steps)<0)
    print('rate:',steps[0]*60,steps[-1]*60,'range',x[:,7].max(),x[:,8].min(),x[:,9].max())
def tag(t):
    im=Image.new('RGBA',(880,172))
    d=ImageDraw.Draw(im)
    # STIX's tabular digits keep the position and width fixed.
    d.text((440,84),'τ = %.5f s'%t,anchor='mm',fill=(255,254,249),font=ft(58),stroke_width=6,stroke_fill=(22,26,31))
    return im.resize((440,86),Image.Resampling.LANCZOS)
def compose(n):
    path=raw/f'{release+n}.rgb' if n<=first else saved/'rgb'/f'{n}.rgb'
    im=Image.frombytes('RGB',(1920,1080),path.read_bytes())
    paste(im,params(n<30),(13,165))
    paste(im,panels.gravity(),(0,0),smooth(n,-1,14))
    strip=im.crop((956,0,964,96))
    draw_divider(im,960,release+n-split)
    u=smooth(n,-1,9)
    mask=Image.new('L',(8,96))
    d=ImageDraw.Draw(mask)
    for i in range(96):
        d.line((0,i,7,i),fill=round(255*u*(1-smooth(i,75,96))))
    im.paste(strip,(956,0),mask)
    paste(im,tag(clock(n)),(740,6),u)
    return im
def encode():
    dst=saved/target
    if not dst.exists():
        with encoder(dst,length,crf=13) as enc:
            for n in range(length):
                im=compose(n)
                enc.write(im.tobytes())
                if n in ref:im.resize((480,270),Image.Resampling.LANCZOS).save(saved/f'ref{n}.png')
                if n%60==0:print(n,clock(n),flush=True)
    proof(dst,length,(1920,1080))
if __name__=='__main__':
    render_raw()
    for n in [229,340,376]:
        compose(n).crop((550,0,1370,210)).save(saved/f'header{n}.png')
    encode()
