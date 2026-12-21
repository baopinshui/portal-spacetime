"""CPU parity for the packed solver diagnostic, including event ordering."""
from types import SimpleNamespace
import numpy as np
import pytest
import face_stability as fs
import fast_surface
from solver import Solver,Config,Mesh,FAIL
import ale


def _new(mx=9,my=13,nz=11):
    data=np.full((2,2*(mx+my),nz,4,6),np.nan)
    packed=np.eye(3)[np.triu_indices(3)]
    # Interior face slots and the two azimuthal slots at x-face corners.
    # Leave all padding as NaNs so a wrong index cannot silently pass.
    for width,offset in ((my,0),(mx,2*my)):
        for bank in range(2):
            origin=offset+bank*width
            data[:,origin+1:origin+width-1]=packed
    data[:,[0,my-1,my,2*my-1],:,:2]=packed
    return data,np.zeros((3,mx,my)).transpose(1,2,0)


def _matrix(rows):
    B=np.zeros((len(rows),3,3))
    i,j=np.triu_indices(3)
    B[:,i,j]=rows
    B[:,j,i]=rows
    return B


def _reference(data,ref):
    mx,my=ref.shape[:2]
    nz=data.shape[2]
    output={}
    hits=[]
    edge=fs.edge(_matrix(data[:,[0,my-1,my,2*my-1],:,:2].reshape(-1,6)))
    output.update(edge_gamma_max=edge['gamma'].max(),edge_margin_min=edge['margin'].min(),
                  edge_deviation_max=edge['deviation'].max())
    eta=z=np.inf
    traction=0.
    for axis,(width,start) in enumerate(((my,0),(mx,2*my))):
        states=[]; coefficients=[]
        for ph in (0,1):
            for side in (0,1):
                for j in range(1,width-1):
                    law=ref[-side,j] if axis==0 else ref[j,-side]
                    states.append(data[ph,start+side*width+j].reshape(-1,6))
                    coefficients.append(np.diag(3.+(1-2*ph)*law))
        B=_matrix(np.concatenate(states))
        C=np.repeat(coefficients,nz*4,axis=0)
        obs=fs.evaluate(B,C,axis)
        eta=min(eta,obs['eta'].min())
        z=min(z,obs['impedance'].min())
        traction=max(traction,obs['traction'].max())
        i=int(obs['impedance'].argmin())
        if obs['impedance'][i]<=0.:
            ph,side,j,k,slot=map(int,np.unravel_index(i,(2,2,width-2,nz,4)))
            hits.append(dict(axis=axis,side=side,tangent=j+1,phase=1-2*ph,z=k,slot=slot,
                             B=B[i].tolist(),C=C[i].tolist(),
                             **{key:float(a[i]) for key,a in obs.items()}))
    output.update(face_eta_min=eta,face_impedance_min=z,face_traction_max=traction)
    return output,hits


def _compare(data,ref):
    out,event,stop=fast_surface.inspect(data,ref,strict=False)
    truth,hits=_reference(data,ref)
    assert not stop
    assert out==pytest.approx(truth,rel=1.e-13,abs=1.e-14)
    assert event==(hits[0] if hits else None)
    return out,event


def test_packed_diagonal_law_ale_and_deformed_faces():
    q=Mesh(Config(sx=16,sy=14,nz=13))
    q.info['ale_axes']=[a+.12*np.sin(2*a) for a in (q.rx,q.ry)]
    coeff=ale.coefficients(q)
    ref=(coeff[2:5]/coeff[5]).transpose(1,2,0)
    data,_=_new(*q.body)
    mask=np.isfinite(data[...,0])
    rng=np.random.default_rng(12345)
    for scale in (.01,1.,2.):
        a=np.eye(3)+scale*rng.normal(size=(mask.sum(),3,3))
        B=a@a.swapaxes(1,2)+.001*np.eye(3)
        i,j=np.triu_indices(3)
        data[mask]=B[:,i,j]
        _compare(data,ref)


@pytest.mark.parametrize('axis',[0,1])
@pytest.mark.parametrize('stretch',[.5443047372,.5443047374])
def test_marginal_sign_and_last_ring_slot(axis,stretch):
    data,ref=_new()
    mx,my=ref.shape[:2]
    border=my+4 if axis==0 else 2*my+mx+4
    b=stretch**-2
    diag=np.full(3,b)
    diag[axis]=2*b/(1+b*b)
    data[1,border,-1,3]=np.diag(diag)[np.triu_indices(3)]
    out,event=_compare(data,ref)
    if stretch<.5443047373:
        assert event['impedance']<0. and event['axis']==axis and event['phase']==-1
        assert (event['side'],event['tangent'],event['z'],event['slot'])==(1,4,10,3)
    else:
        assert out['face_impedance_min']>0. and event is None


def test_first_event_even_if_other_axis_worse():
    data,ref=_new()
    data[0,4,0,1:]=[8./17,0.,0.,4.,0.,4.]
    data[0,2*ref.shape[1]+1,0,1]=[6.,0.,0.,12./37,0.,6.]
    out,event=_compare(data,ref)
    assert out['face_impedance_min']<event['impedance']
    assert event['axis']==0 and event['slot']==1
    s=SimpleNamespace(faces=SimpleNamespace(get=lambda:data),reference_R=ref,
                      step=17,warn_surface=True,surface_warning=None,event=None)
    Solver._surface(s,'test')
    hit=dict(code=15,where='test',reason=FAIL[15],step=17,**event)
    assert s.surface_warning==hit
    Solver._surface(s,'next')
    assert s.surface_warning==hit
    s.warn_surface=False
    with pytest.raises(FloatingPointError,match=FAIL[15]):
        Solver._surface(s,'test')
    assert s.event==hit


@pytest.mark.parametrize('v',[-1.,np.inf,np.nan])
def test_invalid_used_face_slot(v):
    data,ref=_new()
    data[1,5,6,2,3]=v
    with pytest.raises(ValueError):
        fast_surface.inspect(data,ref,strict=False)

