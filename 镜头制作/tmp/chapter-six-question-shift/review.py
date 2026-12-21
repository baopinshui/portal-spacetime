from film import *
os.chdir(root)
sys.path.insert(0,str(p.parent/'chapter-six-intuition'))
from captions import captions
sys.path.insert(0,str(p.parent/'chapter-eight-bound-ray'))
from compose import details,h264
lead=32;tail=93;start=102642;end=start+N
fn=p/'preview.mp4'
sub=[r for r in captions(root/'剪辑/传送门.prproj') if r[1]>start-lead and r[0]<end+tail]
assert [r[0] for r in sub[1:]]==[102642,102919,103197]
def preview():
    for j,f in enumerate([V1,V2]):details(p/f.name,N,j)
    pics=build()
    first=marks_at(0)
    l=Image.fromarray(first)
    cmd=[ff,'-v','error','-y','-filter_complex_threads','4','-f','rawvideo','-pix_fmt','rgb24','-s','1920x1080','-framerate','60','-i','pipe:0','-i',p/V1.name,'-i',p/V2.name,'-ss','7.1','-i',after]
    graphs='[0:v]settb=1/60,setpts=N,setsar=1[b];[1:v]scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24,settb=1/60,setpts=N[c];[2:v]format=rgba,settb=1/60,setpts=N[d];[c][d]overlay=format=rgb:shortest=1,format=rgb24,setsar=1[e];[3:v]trim=end_frame=93,scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24,settb=1/60,setpts=N,setsar=1[f];[b][e][f]concat=n=3:v=1:a=0,settb=1/60,setpts=N'
    for a,b,t in sub:
        graphs+=",drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':text='%s':fontsize=41:fontcolor=white:x=(w-tw)/2:y=1008-th/2:borderw=3:bordercolor=black@0.95:enable='between(n,%d,%d)'"%(t,max(0,a-start+lead),b-1-start+lead)
    graphs+=',scale=1280:720:flags=lanczos+accurate_rnd:in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[shot]'
    enc=sp.Popen(cmd+['-filter_complex',graphs,'-map','[shot]','-r','60']+h264(lead+tail+N,'veryfast',10)[2:]+[fn],stdin=sp.PIPE)
    for k in range(-lead,0):
        v=cv.imread(str(old/'blur'/f'f{k+2696:04}.jpg'))
        v=cv.resize(cv.GaussianBlur(v,(0,0),6.45,borderType=cv.BORDER_REPLICATE),(1920,1080),interpolation=cv.INTER_CUBIC)[:,:,::-1].copy()
        for x,m in zip([487,1433],pics[0]):v[304:746,x-391:x+391]=m
        enc.stdin.write(Image.alpha_composite(Image.fromarray(v).convert('RGBA'),l).convert('RGB').tobytes())
    enc.stdin.close();assert enc.wait()==0
def check():
    c=cv.VideoCapture(str(fn));assert c.get(5)==60
    z={};prev=None;samples=[]
    for k in range(-lead,N+tail):
        ok,im=c.read();assert ok,k
        if prev is not None:z[k]=round(float(cv.absdiff(im[:628],prev[:628]).mean()),3)
        if k in [-1,0,43,158,276,277,283,292,346,425,480,554,555,571,599,640]:
            samples.append(cv.resize(im,(352,198),interpolation=cv.INTER_AREA))
        if k in [0,276,292,554,555]:cv.imwrite(str(p/f'check{k}.jpg'),im,[cv.IMWRITE_JPEG_QUALITY,96])
        prev=im
    assert not c.read()[0];c.release()
    print('preview',len(z)+1,[(k,z[k]) for k in [-1,0,1,276,277,278,292,554,555,556]],'peak',sorted([(v,k) for k,v in z.items() if 0<=k<=N],reverse=True)[:5])
    cv.imwrite(str(p/'report.jpg'),np.vstack([np.hstack(samples[i:i+4]) for i in range(0,len(samples),4)]),[cv.IMWRITE_JPEG_QUALITY,95])
    assert z[0]<4 and z[555]<1.5
if __name__=='__main__':
    if 'publish' in sys.argv:
        for a,b in [(p/V1.name,V1),(p/V2.name,V2),(fn,sample)]:
            assert a.exists() and not b.exists()
        for a,b in [(p/V1.name,V1),(p/V2.name,V2),(fn,sample)]:os.link(a,b);print(b)
    else:
        if 'check' not in sys.argv:preview()
        check()
