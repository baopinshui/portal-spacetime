from deliver import *
def join():
    cmd=args+['-y','-filter_complex_threads','5']
    sub=lines()
    for j in range(2):
        txt='ffconcat version 1.0\n'
        for row in [old]+plan:
            path=Path(row[j+2]) if row is old else staged(plan.index(row),j)
            txt+="file '"+path.as_posix()+"'\nduration %.10f\n"%((row[1]-row[0])/60)
        file=p/('render%d.ffconcat'%j)
        file.write_text(txt,'utf8')
        cmd+=['-threads','3','-f','concat','-safe','0','-i',file]
    start=old[1]-old[0]-lead
    filters=[f'[0:v]trim=start_frame={start},settb=1/60,setpts=N,scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24[bg];[1:v]trim=start_frame={start},settb=1/60,setpts=N,format=rgba[fg];[bg][fg]overlay=format=rgb:shortest=1']
    for a,b,t in sub:
        filters+=["drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':text='%s':fontsize=41:fontcolor=white:x=(w-tw)/2:y=1008-th/2:borderw=3:bordercolor=black@0.95:enable='between(n,%d,%d)'"%(t,max(0,a-first+769+lead),b-1-first+769+lead)]
    filters+=['scale=1280:720:flags=lanczos+accurate_rnd:in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[shot]']
    sp.run(cmd+['-filter_complex',','.join(filters),'-map','[shot]','-r','60']+h264(N+769+lead,'veryfast',12)[2:]+[movie],check=True)
def review():
    cap=cv.VideoCapture(str(movie));assert abs(cap.get(cv.CAP_PROP_FPS)-60)<1.e-6
    diffs={};prev=None;thumbs=[]
    seams=[-769,-643,-642,-641,-518,-517,-265,0,74,212,239,385,428,530,604,768,967,1084]
    ids=[-770,-769,-695,-650,-644,-643,-642,-637,-625,-603,-588,-552,-530,-518,-517,-473,-452,-430,-398,-360,-322,-284,-269,-265,-249,-232,-210,-168,-121,-66,-12,-1,0,32,59,74,91,115,130,150,178,201,212,238,239,293,335,375,385,399,415,428,456,530,557,580,604,650,716,748,768,786,817,848,874,912,945,967,985,1016,1050,1084]
    for k in range(-lead-769,N):
        ok,img=cap.read()
        assert ok and img.shape==(720,1280,3),k
        if prev is not None:diffs[k]=round(cv.absdiff(prev[:640],img[:640]).mean(),3)
        if k in ids:thumbs.append(cv.resize(img,(384,216),interpolation=cv.INTER_AREA))
        if k in [-643,-642,-637,-550,-451,-224,0,151,224,399,467,597,962,1084]:cv.imwrite('proof-%04d.jpg'%k,img,[cv.IMWRITE_JPEG_QUALITY,97])
        prev=img
    assert not cap.read()[0];cap.release()
    for i in range(4):
        chunk=thumbs[i*18:(i+1)*18]
        while len(chunk)%3:chunk.append(np.zeros_like(chunk[-1]))
        cv.imwrite('review%d.jpg'%i,np.vstack([np.hstack(chunk[j:j+3]) for j in range(0,len(chunk),3)]),[cv.IMWRITE_JPEG_QUALITY,96])
    print('decoded',N+769+lead,'peak',sorted(diffs.items(),key=lambda kv:-kv[1])[:8])
    print('seams and cuts',[(k,diffs[k]) for k in seams])
    print('peaks per line',[(k,max(diffs[k] for k in range(lo,hi))) for k,(lo,hi) in enumerate(zip(local,local[1:]))])
    (p/'diffs.json').write_text(json.dumps(diffs),'utf8')
    assert diffs[0]<.65 and diffs[-769]<.65
def publish():
    lines()
    s=(p/'install-template.jsx').read_text('utf8').replace('JOBS_ARRAY',json.dumps(plan,ensure_ascii=False)).replace('ORIGINAL_ARRAY',json.dumps(prev,ensure_ascii=False))
    (p/'install.jsx').write_text(s,'utf-8-sig')
    (p/'plan.json').write_text(json.dumps(plan,ensure_ascii=False),'utf8')
    pairs=[(staged(i,j),Path(row[j+2])) for i,row in enumerate(plan) for j in (0,1) if not(j and i<3)]+[(movie,sample)]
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
