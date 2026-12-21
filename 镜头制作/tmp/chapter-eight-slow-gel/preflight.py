from overhead import *
import subprocess as sp,os,re,shutil
jobs=[[137553,137929,'第八节_凝胶门内径向_俯视断面.mp4',new[0],0],[137929,138253,'',new[1],0]]
def prep():
    (wd/'edits.json').write_text(json.dumps(jobs,ensure_ascii=False),'utf8')
    s=(base/'check.jsx').read_text('utf-8-sig').replace(base.as_posix(),wd.as_posix())
    keys=[137928,137929,137553,137855,137870,137898,137953,137986,138021,138064,138114,138150,138191,138225,138252]
    s=re.sub(r'var samples=\[.*?\]','var samples='+str(keys),s)
    (wd/'check.jsx').write_text(s,'utf-8-sig')
    v=(base/'review.py').read_text('utf8').replace('old) for l,r,old,name,v in rows)','old) for l,r,old,name,v in rows if old)').replace('cap[477:479]','cap[490:493]')
    v=v.replace('if j<2:', 'if file.stem in ("pr-137928","pr-137929"):').replace('if j==1:', 'if file.stem=="pr-137929":')
    v=v.replace('sheet=Image.new','assert len(files)==15\nsheet=Image.new')
    (wd/'review.py').write_text(v,'utf8')
    shutil.copy2(base/'match.py',wd/'match.py')
def check_captions():
    os.chdir(wd.parents[1])
    sys.path.insert(0,str(wd.parent/'chapter-six-intuition'))
    from captions import captions
    caps=captions('剪辑/传送门.prproj')
    print('subtitle',caps[491]);assert caps[491][:2]==(137929,138253) and '10cm/s' in caps[491][2]
    os.chdir(wd)
def verify():
    for idx,(a,b,_,name,v) in enumerate(jobs):
        stats=np.loadtxt(wd/f'log{idx}.csv',delimiter=',')
        assert np.isfinite(stats).all() and np.array_equal(stats[:,0],np.arange(b-a))
        assert stats[:,2].max()<.001 and stats[:,3].min()>0
        print(idx,stats.max(axis=0))
        proof(wd/name,b-a,(1920,1080))
        cap=cv2.VideoCapture(str(wd/name))
        assert cap.get(cv2.CAP_PROP_FPS)==60
        if idx==0:
            prevCap=cv2.VideoCapture(str(media/jobs[0][2]))
            maxdiff=0
        shifts=[]
        for j in range(b-a):
            ok,img=cap.read();assert ok
            now=cv2.resize(img,(480,270),interpolation=3)
            if j or idx:shifts.append(cv2.absdiff(last,now).mean())
            if idx==0 and j<=300:
                ok,p=prevCap.read();assert ok
                maxdiff=max(maxdiff,cv2.absdiff(now,cv2.resize(p,(480,270),interpolation=3)).mean())
            last=now
        if not idx:
            prevCap.release()
            print('unchanged part max delta',maxdiff)
            assert maxdiff<2
        else:
            print('seam MAE',shifts[0]);assert shifts[0]<1.8
        print('max interframe',np.argmax(shifts),max(shifts))
        cap.release()
    j=wd/'join.txt'
    j.write_text(''.join("file '"+name+"'\n" for name in new),'utf8')
    out=wd/'分屏退出与低速正俯视.mp4'
    if not out.exists():sp.run([ff,'-v','error','-n','-f','concat','-safe','0','-i',j,'-c','copy','-movflags','+faststart',out],check=True)
    proof(out,700,(1920,1080))
    for name in new:
        if not (media/name).exists():shutil.copy2(wd/name,media/name)
        assert (media/name).read_bytes()==(wd/name).read_bytes()
prep()
check_captions()
if 'stage' in sys.argv:verify()
