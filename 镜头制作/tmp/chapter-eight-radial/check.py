from export import *
def audit():
    info=json.loads((root/'impact.json').read_text('utf8'))
    tr=Track()
    states=tr.track
    assert np.isfinite(states).all()
    assert np.allclose(states[0,:,3:],[0,0,0,1])
    assert np.allclose(states[0,:,2],-21.)
    qmax=abs(np.linalg.norm(states[:,:,3:],axis=2)-1).max()
    assert qmax<1e-5
    assert states.shape[0]==1+(endstep-active)*steps
    event=round((info['fired']-active)*steps)
    assert info['gravity']==0 and info['initialSpeeds']==0
    assert (states[:event]==states[0]).all()
    delta=np.diff(states[event:,:,:3],axis=0)
    assert (delta[:,:,2]>0).all(), 'block moved away from camera'
    # Outward-facing frustum planes in world space. A positive gap for any
    # one plane excludes the complete, rotating brick, not only its centre.
    planes=np.array([[1,0,960/focal],[-1,0,960/focal],[0,1,540/focal],[0,-1,540/focal],[0,0,1.]])
    planes/=np.linalg.norm(planes,axis=1)[:,None]
    ts=np.arange(0,len(states),4)
    gap=np.full((len(ts),400),-np.inf)
    for n in planes:
        r=Rotation.from_quat(states[ts,:,3:].reshape(-1,4))
        dist=(states[ts,:,:3]-[0,0,focal])@n
        extent=(np.abs(r.inv().apply(n)).reshape(len(ts),400,3)*tr.packed[None,:,3:6]).sum(2)
        gap=np.maximum(gap,dist-extent)
    last=active+ts[np.where(np.min(gap,axis=1)<=0)[0][-1]]/steps
    assert last<tr.last and last<endstep-12
    print('pulse frame',info['fired'],'all moving forward',delta.shape[1],'last projected',last,'time from contact',(last-info['fired'])/60)
    print('simulation',states.shape,'max norm error',qmax,'direct',info['direct'],'all',info['total'],'pairs',info['pairs'],'last',info['last'])
    for path,frames,start,scale in [(preview,short_out-short_in,short_in-anchor,1),(sideview,300,-10,4),(detail,300,-10,4)]:
        verify(path,frames)
        indices=[-110,-28,0,7,11,14,17,20,24,27,31,35,40,45,54,94,114,123,264,309,350,387,388,450] if scale==1 else [-9,-2,8,10.75,12,14,16,18,21,24,26.5,29,34,40,47,57]
        pics=[];changes={};prev=None
        for j,pic in enumerate(edit.decode(path,0,frames,(384,216))):
            k=j/scale+start
            if k in indices:pics.append(pic)
            if prev is not None:changes[k]=float(cv2.absdiff(prev,pic).mean())
            prev=pic
        assert len(pics)==len(indices)
        tag=path.stem.split('_')[-1]
        save(root/(tag+'.jpg'),np.vstack([np.hstack(pics[i:i+4]) for i in range(0,len(pics),4)]))
        print('rate',scale,'mean abs change',[(k,round(changes.get(k,0),3)) for k in [8,12,17,24,31,46,108,121,388,389]])
    d=still(anchor+387-short_in,preview)
    diff=cv2.absdiff(d[:972],first_frame()[:972])
    print('match to next frame',round(float(diff.mean()),3))
    assert diff.mean()<4.
    img=still(anchor+21-short_in,preview)
    save(root/'sample.jpg',img,1152)
if __name__=='__main__':audit()
