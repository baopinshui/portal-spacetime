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
    start=first-old[0]-lead
    # Keep the exact leading frames; the old clip has a tail beyond the new cut.
    span=old[1]-old[0]
    filters=[f"[0:v]select='between(n,{start},{first-old[0]-1})+gte(n,{span})',settb=1/60,setpts=N,scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24[bg];[1:v]select='between(n,{start},{first-old[0]-1})+gte(n,{span})',settb=1/60,setpts=N,format=rgba[fg];[bg][fg]overlay=format=rgb:shortest=1"]
    for a,b,t in sub:
        filters+=["drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':text='%s':fontsize=41:fontcolor=white:x=(w-tw)/2:y=1008-th/2:borderw=3:bordercolor=black@0.95:enable='between(n,%d,%d)'"%(t,max(0,a-first+lead),b-1-first+lead)]
    filters+=['scale=1280:720:flags=lanczos+accurate_rnd:in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[shot]']
    sp.run(cmd+['-filter_complex',','.join(filters),'-map','[shot]','-r','60']+h264(N+lead,'veryfast',12)[2:]+[movie],check=True)
def review():
    cap=cv.VideoCapture(str(movie));assert abs(cap.get(cv.CAP_PROP_FPS)-60)<1.e-6
    diffs={};prev=None;thumbs=[]
    seams=[0,1,65,67,134,239,270,330,355,356,404,448,474,502]
    ids=[-20,-1,0,14,34,54,65,80,108,132,152,172,190,204,225,231,239,246,254,265,274,287,295,303,318,330,345,355,367,378,399,415,437,457,474,502]
    for k in range(-lead,N):
        ok,img=cap.read()
        assert ok and img.shape==(720,1280,3),k
        if prev is not None:diffs[k]=round(cv.absdiff(prev[:640],img[:640]).mean(),3)
        if k in ids:thumbs.append(cv.resize(img,(384,216),interpolation=cv.INTER_AREA))
        if k in [0,155,212,269,370,502]:cv.imwrite('proof-%04d.jpg'%k,img,[cv.IMWRITE_JPEG_QUALITY,97])
        prev=img
    assert not cap.read()[0];cap.release()
    for i in (0,1):
        chunk=thumbs[i*18:(i+1)*18]
        while len(chunk)%3:chunk.append(np.zeros_like(chunk[-1]))
        cv.imwrite('review%d.jpg'%i,np.vstack([np.hstack(chunk[j:j+3]) for j in range(0,len(chunk),3)]),[cv.IMWRITE_JPEG_QUALITY,96])
    print('decoded',N+lead,'peak',sorted(diffs.items(),key=lambda kv:-kv[1])[:8])
    print('seams and cuts',[(k,diffs[k]) for k in seams])
    print('peaks per line',[(k,max(diffs[k] for k in range(lo,hi))) for k,(lo,hi) in enumerate(zip(cuts,cuts[1:]))])
    (p/'diffs.json').write_text(json.dumps(diffs),'utf8')
    # The cut occurs during fast orbital rotation. Test it against the
    # same frame of the previous take and the neighbouring angular steps.
    oldAtCut=read_frame(old[2],first-old[0])
    err=cv.absdiff(oldAtCut,read_frame(staged(0,0),0)).mean()
    print("cut match",float(err))
    assert err<1.0 and abs(diffs[0]-(diffs[-1]+diffs[1])/2)<.5 and max(diffs.values())<15
def publish():
    lines()
    s=(p/'install-template.jsx').read_text('utf-8-sig')
    s=s.replace('JOBS_JSON',json.dumps(plan,ensure_ascii=False)).replace('OLD_JSON',json.dumps(old,ensure_ascii=False))
    (p/'install.jsx').write_text(s,'utf-8-sig')
    (p/'plan.json').write_text(json.dumps(plan,ensure_ascii=False),'utf8')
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
