from deliver import *
def join():
    cmd=args+['-y','-filter_complex_threads','5']
    sub=lines()
    for j in range(2):
        txt='ffconcat version 1.0\n'
        for row in [old]+plan:
            path=Path(row[j+2]) if row is old else out/Path(row[j+2]).name
            txt+="file '"+path.as_posix()+"'\nduration %.10f\n"%((row[1]-row[0])/60)
        file=p/('render%d.ffconcat'%j)
        file.write_text(txt,'utf8')
        cmd+=['-threads','3','-f','concat','-safe','0','-i',file]
    start=old[1]-old[0]-lead
    filters=[f'[0:v]trim=start_frame={start},settb=1/60,setpts=N,scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24[bg];[1:v]trim=start_frame={start},settb=1/60,setpts=N,format=rgba[fg];[bg][fg]overlay=format=rgb:shortest=1']
    for a,b,t in sub:
        filters+=["drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':text='%s':fontsize=41:fontcolor=white:x=(w-tw)/2:y=1008-th/2:borderw=3:bordercolor=black@0.95:enable='between(n,%d,%d)'"%(t,max(0,a-first+lead),b-1-first+lead)]
    filters+=['scale=1280:720:flags=lanczos+accurate_rnd:in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[shot]']
    sp.run(cmd+['-filter_complex',','.join(filters),'-map','[shot]','-r','60']+h264(N+lead,'fast',10)[2:]+[movie],check=True)
def review():
    cap=cv.VideoCapture(str(movie));assert abs(cap.get(cv.CAP_PROP_FPS)-60)<1.e-6
    diffs={};prev=None;thumbs=[]
    seams=[0,9,10,11,30,32,34,39,70,71,192,193,194,215,216,217,218,230,274,278,279,283,296,315,316,317,318,334,355,424]
    ids=[-1,0,9,16,23,33,41,51,59,66,72,81,104,124,148,166,183,193,200,216,217,228,237,246,255,263,273,282,294,305,316,317,328,338,353,424]
    for k in range(-lead,N):
        ok,img=cap.read()
        assert ok and img.shape==(720,1280,3),k
        if prev is not None:diffs[k]=round(cv.absdiff(prev[:640],img[:640]).mean(),3)
        if k in ids:thumbs.append(cv.resize(img,(384,216),interpolation=cv.INTER_AREA))
        if k in [0,15,29,51,76,105,173,192,215,217,240,265,284,311,317,333,424]:cv.imwrite('proof-%04d.jpg'%k,img,[cv.IMWRITE_JPEG_QUALITY,97])
        prev=img
    assert not cap.read()[0];cap.release()
    for i in range(2):
        chunk=thumbs[i*18:(i+1)*18]
        cv.imwrite('review%d.jpg'%i,np.vstack([np.hstack(chunk[j:j+3]) for j in range(0,len(chunk),3)]),[cv.IMWRITE_JPEG_QUALITY,95])
    print('decoded',N+lead,'peak',sorted(diffs.items(),key=lambda kv:-kv[1])[:8])
    print('seams and cuts',[(k,diffs[k]) for k in seams])
    print('peaks',[(lo,sorted([(k,diffs[k]) for k in range(lo,hi)],key=lambda x:-x[1])[:3]) for lo,hi in [(0,33),(33,72),(72,217),(217,317),(317,425)]])
    (p/'diffs.json').write_text(json.dumps(diffs),'utf8')
    assert diffs[0]<.65 and diffs[317]<1.0
def publish():
    lines()
    pairs=[(staged(i,j),Path(row[j+2])) for i,row in enumerate(plan) for j in (0,1)]+[(movie,sample)]
    for a,b in pairs:assert a.stat().st_size>0 and (not b.exists() or os.path.samefile(a,b)),b
    for a,b in pairs:
        if not b.exists():os.link(a,b)
        assert os.path.samefile(a,b)
        print(b)
if __name__=='__main__':
    if 'publish' in sys.argv:publish()
    else:
        if 'review' not in sys.argv:join()
        review()
