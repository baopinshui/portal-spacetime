from compose import *
import shutil
previewName='第八节_光路束缚态与四动量红移_带前镜预览.mp4'
dest=root/'视频输出'/previewName
movie=w/'preview.mp4'
lead=38
n=edges[-1]+lead
def join():
    cmd=args+['-y','-filter_complex_threads','5']
    sub=captions_now()
    for j in range(2):
        txt='ffconcat version 1.0\n'
        for row in [prev]+plan:
            path=Path(row[j+2]) if row is prev else out/Path(row[j+2]).name
            txt+="file '"+path.as_posix()+"'\nduration %.10f\n"%((row[1]-row[0])/60)
        file=w/('render%d.ffconcat'%j)
        file.write_text(txt,'utf8')
        cmd+=['-threads','3','-f','concat','-safe','0','-i',file]
    cut=330-lead
    filters=[f'[0:v]trim=start_frame={cut},settb=1/60,setpts=N,scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24[bg];[1:v]trim=start_frame={cut},settb=1/60,setpts=N,format=rgba[fg];[bg][fg]overlay=format=rgb:shortest=1']
    for a,b,t in [(-lead,0,'看向大门方向时，出现了一块被红移区包裹的黑色区域。')]+sub:
        filters+=["drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':text='%s':fontsize=41:fontcolor=white:x=(w-tw)/2:y=1008-th/2:borderw=3:bordercolor=black@0.95:enable='between(n,%d,%d)'"%(t,a+lead,b+lead-1)]
    filters+=['scale=1280:720:flags=lanczos+accurate_rnd:in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[shot]']
    sp.run(cmd+['-filter_complex',','.join(filters),'-map','[shot]','-r','60']+h264(n,'veryfast',13)[2:]+[movie],check=True)
def review():
    for i,(a,b) in enumerate(zip(edges,edges[1:])):
        for k in [a,(a+b)//2,b-1]:
            layer=read_frame(staged(i,1),k-a,False)
            assert np.array_equal(layer,fg(k)),k
            de=cv.absdiff(read_frame(staged(i,0),k-a),bg(k)).mean()
            assert de<3,(k,de)
    print('master and alpha samples match')
    cap=cv.VideoCapture(str(movie))
    assert cap.isOpened() and abs(cap.get(cv.CAP_PROP_FPS)-60)<.0001
    prevImg=None
    diffs=[]
    samples=[-1,0,20,52,105,182,196,217,229,280,337,396,440,491,541,569,588,608,628,660,670,695,727,745,783,806,839,840,856,896,898,930,955,972,994,1006]
    thumbs=[]
    for j in range(n):
        k=j-lead
        ok,img=cap.read()
        assert ok and img.shape==(720,1280,3),k
        if prevImg is not None:diffs.append(cv.absdiff(prevImg[:640],img[:640]).mean())
        prevImg=img
        if k in samples:thumbs.append(cv.resize(img,(384,216),interpolation=cv.INTER_AREA))
        if k in [185,540,668,838,952]:cv.imwrite('proof-%04d.jpg'%k,img,[cv.IMWRITE_JPEG_QUALITY,96])
    assert not cap.read()[0]
    cap.release()
    for i in [0,1]:
        frames=thumbs[i*18:(i+1)*18]
        sheet=np.vstack([np.hstack(frames[j:j+3]) for j in range(0,len(frames),3)])
        cv.imwrite('review%d.jpg'%i,sheet,[cv.IMWRITE_JPEG_QUALITY,95])
    print('decoded',n,'largest change',np.argmax(diffs)+1-lead,round(max(diffs),3),'cuts',[(k,round(diffs[k+lead-1],3)) for k in edges[:-1]])
    assert max(diffs)<24
    assert max(diffs[k+lead-1] for k in edges[:-1])<2.
    for k in range(follow,arrive+1):
        view=View(k)
        assert np.linalg.norm(view.anchor-tip)<1.e-8
        assert abs((view.r@np.array([1,slope]))[1])<1.e-7
    assert np.max(np.abs(np.diff([position(k) for k in range(edges[-1])])))<.021
    print('fixed front and continuous angles verified')
    (w/'plan.json').write_text(json.dumps(plan,ensure_ascii=False,indent=1),'utf8')
def publish():
    assert json.loads((w/'plan.json').read_text('utf8'))==plan
    captions_now()
    links=[(staged(i,t),Path(plan[i][2+t])) for i in range(4) for t in [0,1]]+[(movie,dest)]
    for a,b in links:
        assert a.is_file() and (not b.exists() or os.path.samefile(a,b)),b
    for a,b in links:
        if not b.exists():os.link(a,b)
        assert b.is_file() and os.path.samefile(a,b)
        print(b)
if __name__=='__main__':
    if 'publish' in sys.argv:publish()
    else:
        if 'inspect' not in sys.argv:join()
        review()
