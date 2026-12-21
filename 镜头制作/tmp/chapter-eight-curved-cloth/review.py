from deliver import *
def join():
    cmd=args+['-y','-filter_complex_threads','5']
    sub=lines()
    for j in range(1):
        txt='ffconcat version 1.0\n'
        for row in [old]+plan:
            path=Path(row[j+2]) if row is old else out/Path(row[j+2]).name
            txt+="file '"+path.as_posix()+"'\nduration %.10f\n"%((row[1]-row[0])/60)
        file=p/('render%d.ffconcat'%j)
        file.write_text(txt,'utf8')
        cmd+=['-threads','3','-f','concat','-safe','0','-i',file]
    cmd+=['-threads','2','-i',old[3]]
    start=old[1]-old[0]-lead
    filters=[f'[0:v]trim=start_frame={start},settb=1/60,setpts=N,scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=rgb24[bg];[1:v]trim=start_frame={start},settb=1/60,setpts=N,format=rgba[fg];[bg][fg]overlay=format=rgb:eof_action=pass:repeatlast=0']
    for a,b,t in sub:
        filters+=["drawtext=fontfile='C\\:/Windows/Fonts/msyhbd.ttc':text='%s':fontsize=41:fontcolor=white:x=(w-tw)/2:y=1008-th/2:borderw=3:bordercolor=black@0.95:enable='between(n,%d,%d)'"%(t,max(0,a-first+lead),b-1-first+lead)]
    filters+=['scale=1280:720:flags=lanczos+accurate_rnd:in_range=pc:out_range=tv:out_color_matrix=bt709,setsar=1,format=yuv420p,setparams=range=limited:color_primaries=bt709:color_trc=bt709:colorspace=bt709[shot]']
    sp.run(cmd+['-filter_complex',','.join(filters),'-map','[shot]','-r','60']+h264(N+lead,'veryfast',11)[2:]+[movie],check=True)
def review():
    cap=cv.VideoCapture(str(movie));assert abs(cap.get(cv.CAP_PROP_FPS)-60)<1.e-6
    diffs={};prev=None;thumbs=[]
    seams=[0,11,22,35,43,97,170,240,281,343,510,556,573,773,851,925,926,999,1091,1130,1202,1320,1688]
    ids=[-1,0,8,12,16,20,24,29,34,42,61,91,101,126,144,156,182,199,210,224,237,250,274,297,342,343,376,412,510,540,556,573,697,781,794,820,845,879,924,925,940,961,985,1001,1023,1046,1070,1090,1118,1138,1164,1186,1196,1205,1216,1224,1238,1255,1278,1295,1319,1320,1338,1362,1392,1434,1480,1514,1540,1582,1610,1688]
    for k in range(-lead,N):
        ok,img=cap.read()
        assert ok and img.shape==(720,1280,3),k
        if prev is not None:diffs[k]=round(cv.absdiff(prev[:640],img[:640]).mean(),3)
        if k in ids:thumbs.append(cv.resize(img,(384,216),interpolation=cv.INTER_AREA))
        if k in [0,21,67,137,181,207,284,417,572,789,925,966,1050,1126,1170,1200,1241,1320,1420,1688]:cv.imwrite('proof-%04d.jpg'%k,img,[cv.IMWRITE_JPEG_QUALITY,97])
        prev=img
    assert not cap.read()[0];cap.release()
    for i in range(4):
        chunk=thumbs[i*18:(i+1)*18]
        cv.imwrite('review%d.jpg'%i,np.vstack([np.hstack(chunk[j:j+3]) for j in range(0,len(chunk),3)]),[cv.IMWRITE_JPEG_QUALITY,95])
    print('decoded',N+lead,'peak',sorted(diffs.items(),key=lambda kv:-kv[1])[:8])
    print('seams and cuts',[(k,diffs[k]) for k in seams])
    print('peaks',[(lo,sorted([(k,diffs[k]) for k in range(lo,hi)],key=lambda x:-x[1])[:3]) for lo,hi in [(0,43),(43,343),(343,925),(925,1130),(1130,1320),(1320,1689)]])
    (p/'diffs.json').write_text(json.dumps(diffs),'utf8')
    # Hold shot: check for a level shift as well as spatial error (chroma subsampling).
    prev_bg=Image.fromarray(read_frame(old[2],107)).convert('RGBA')
    prev_fg=Image.fromarray(read_frame(old[3],107,False))
    src=np.array(Image.alpha_composite(prev_bg,prev_fg).convert('RGB'))
    cur=read_frame(staged(0),0)
    delta=np.abs(cur.mean((0,1))-src.mean((0,1)))
    print('seam RGB mean drift',delta, 'average absolute error',cv.absdiff(cur,src).mean())
    assert max(delta)<.25 and cv.absdiff(cur,src).mean()<1.1 and diffs[0]<1
    assert max(diffs[k] for k in [343,556,925])<.20
    # The camera and cloth both move at 1320. Compare the cut with the six
    # adjacent frame intervals on each side and the original render pair.
    ref=np.median([diffs[1320+i] for i in range(-6,7) if i])
    assert abs(diffs[1320]-ref)<.1*ref
    for i,k in ((3,1319),(4,1320)):
        a=read_frame(staged(i),k-cuts[i])
        assert cv.absdiff(a,output(k)).mean()<1.6
def publish():
    lines()
    pairs=[(staged(i),Path(row[2])) for i,row in enumerate(plan)]+[(movie,sample)]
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
