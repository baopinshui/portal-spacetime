from finish import *
from montage import montage
import numpy as np,cv2 as cv
import os
prev=d.parent/'chapter-eight-chair-flow'
review1=project/'视频输出'/'第八节_左甩椅子与顺时针绕行_频移_走时修正_含侧标.mp4'
joined=project/'视频输出'/'第八节_绕行与纯类空测地线_连看.mp4'
def continuity():
    f=json.loads((prev/'flight.json').read_text())
    old=json.loads((prev/'prior-to-clock-repair'/'flight.json').read_text())
    assert all({k:a[k] for k in a if k!='time'}=={k:b[k] for k in b if k!='time'} for x,y in zip(old,f) for a,b in zip(x,y))
    poses=[a[len(a)//2] for a in f]+frames
    t=np.array([x['time'] for x in poses])
    scale=np.array([x['scale'] for x in poses])
    phi=np.unwrap(np.arctan2(*np.array([x['eye'][:2] for x in poses]).T[::-1]))
    assert np.max(abs(scale-2**((phi[0]-phi)/(2*np.pi))))<1e-11
    err=np.abs(np.diff(t)*60-(scale[1:]+scale[:-1])*.5)
    print('room time',t[[0,355,356,-1]],'rate error',err.max(),'cut',60*(t[356]-t[355]))
    assert err.max()<.00003 and np.allclose(np.diff(t[337:]),1/30)
    for key in ('eye','basis','hfov','scale'):assert np.allclose(poses[355][key],poses[356][key])
    assert all(a['chair']==poses[355]['chair'] and a['c']==299792458 and a['hfov']==119 for a in frames)
    assert all(a['restTime']==0 and a['spacelike'] and not a['shift'] for a in frames[finish:])
    assert all(np.linalg.norm(np.array(a['basis']).reshape(3,3)@np.array(a['basis']).reshape(3,3).T-np.eye(3))<1e-12 for a in frames)
    suffix='corrected/355.png'
    cut=cv.absdiff(cv.imread(str(prev/suffix)),cv.imread('corrected/000.png')).mean()
    print('cut error',cut)
    assert cut<.5
    diffs=[]
    for k in [0,51,75,90,115,140,159,186,205,233,271,305,337,355]:
        last=cv.imread(str(prev/'final'/f'{k:03d}.png'))
        now=cv.imread(str(prev/'corrected'/f'{k:03d}.png'))
        change=np.max(cv.absdiff(last,now),axis=2)
        diffs.append((change>2).mean())
    print('max changed fraction',max(diffs))
    assert max(diffs)<.04
    a=cv.imread('corrected/581.png')[540,860:1060]
    edges=np.where(np.diff((a[:,2]<135).astype(int)))[0]+860
    print('pillar outline',edges,'center',edges.mean()+.5)
    assert len(edges)==2 and abs(edges.mean()+.5-960)<=1.
def combine():
    lst=d/'preview-list.txt'
    lst.write_text(''.join(f"file '{f.as_posix()}'\nduration {n/60:.10f}\n"for f,n in [(review1,356),(preview,N)]),'utf8')
    out=d/'combined.mp4'
    assert not joined.exists()
    sp.run([ff,'-v','error','-y','-f','concat','-safe','0','-i',lst,'-c:v','copy','-an','-movflags','+faststart',out],check=True)
    data=json.loads(sp.check_output([ff.with_name('ffprobe.exe'),'-v','error','-of','json','-select_streams','v:0','-show_entries','stream=width,height,avg_frame_rate,color_space:frame=best_effort_timestamp_time',out]))
    t=np.array([float(a['best_effort_timestamp_time']) for a in data['frames']])
    assert len(t)==938 and np.max(abs(t-np.arange(938)/60))<.00001
    print('preview',data['streams'],len(t))
    proc=sp.Popen([ff,'-v','error','-xerror','-i',out,'-vf','scale=320:180:in_color_matrix=bt709:flags=area,format=bgr24','-f','rawvideo','-'],stdout=sp.PIPE)
    frames=np.frombuffer(proc.stdout.read(),np.uint8).reshape(-1,180,320,3)
    assert proc.wait()==0 and len(frames)==938
    luma=frames.mean(axis=(1,2,3))
    change=np.array([cv.absdiff(a,b).mean() for a,b in zip(frames,frames[1:])])
    print('brightness range',luma.min(),luma.max(),'cut',change[355], 'max in new clip',change[356:].max(),np.argmax(change[356:]))
    assert min(luma)>45 and change[355]<2
    out.rename(joined)
def prove():
    sys.path.insert(0,str(d.parent/'chapter-six-intuition'))
    os.chdir(project)
    from captions import captions
    os.chdir(d)
    docs=[captions(f) for f in (project/'剪辑'/'传送门.prproj',d/'before-live.prproj',prev/'before-clock-live.prproj')]
    assert docs[0]==docs[1]==docs[2]
    print('captions unchanged',len(docs[0]),[x for x in docs[0] if 130996<=x[0]<131578])
    files=sorted(d.glob('qa-*.png'))
    assert len(files)==16,len(files)
    assert np.array_equal(cv.imread('before-131578.png'),cv.imread('qa-131578.png'))
    montage(files,'pr.jpg',355,4)
    delta=[]
    for file in files[:-1]:
        k=int(file.stem.split('-')[-1])-130996
        src=cv.imread(str((d if k>=0 else prev)/'corrected'/f'{k if k>=0 else k+356:03}.png'))
        actual=cv.imread(str(file))
        visual=cv.absdiff(actual,src)[:940,340:].mean()
        frame=np.frombuffer(sp.check_output([ff,'-v','error','-ss',str((k+356)/60),'-i',joined,'-frames:v','1','-vf','scale=in_color_matrix=bt709:in_range=tv:out_range=pc,format=bgr24','-f','rawvideo','-']),np.uint8).reshape(1080,1920,3)
        err=cv.absdiff(frame,actual)
        delta.append([visual,err[:950].mean(),err[161:478,0:310].mean()])
    print('PR vs RGB,preview,panels',np.round(np.array(delta).max(0),2))
    assert (np.max(np.array(delta),axis=0)<[3.,5.,8.]).all()
    plate=np.hstack([cv.imread(f'qa-{k}.png')[152:495,:322]for k in [130995,130996,131020,131577]])
    cv.imwrite('pr-panels.png',plate)
if __name__=='__main__':
    for arg in sys.argv[1:]:globals()[arg]()