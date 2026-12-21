"""Short CUDA checks, no production files."""
from solver import *

def test_steel():
    reduced=Solver('steel',12,True)
    full=Solver('steel',12,False)
    for s in (reduced,full):
        s.ballistic(FRONT)
        # Test a nonuniform mirror-symmetric deformation, away from the null solution.
        q=s.a['q']
        q[:,2]+=.0005*(q[:,0]**2+q[:,1]**2)
        q[:,0]*=1.0002
        q[:,1]*=1.0002
        s.advance(48)
    for key in ('q','p','acc'):
        a=full.a[key].get()[reduced.reps]
        b=reduced.a[key].get()
        error=np.max(np.abs(a-b))/(1.+np.max(np.abs(a)))
        print(key,'D4 error',error)
        assert error<1.e-6
    print('steel comparison passed')

def test_cross():
    for name in ['soft','gel']:
        s=Solver(name,16);s.ballistic(FRONT)
        assert abs(float(s.a['q'][:,2].max())+A)<1.e-12
        assert s.summary()['lambda_A']==1
        broken=0;l=1.
        for j in range(40):
            s.advance(s.config['substeps'])
            data=s.summary()
            assert .5<=data['lambda_A']<=l
            assert data['broken']>=broken
            if data['tail_min_s']>=-A:assert data['lambda_A']==.5
            if data['tail_min_s']<-A-.001:assert data['lambda_A']>.5
            broken=data['broken'];l=data['lambda_A']
        assert data['tail_entry_B_clock']>FRONT and data['tail_min_s']>=-A
        if name=='soft':assert broken==0 and data['max_damage']==0
        print(name,'small grid crossing',data)

def test_uniform():
    # The common-coordinate mesh and the transported unit must dilate together.
    s=Solver('soft',8,False)
    s.ballistic(FRONT)
    a=s.a
    a['q'][:,2]-=2.
    a['q']*=1.25
    a['g'][0]=.8
    s.advance(4)
    assert s.summary()['max_vm_Pa']<1.e-8
    # Exact last-state retention if the domain check fails inside a launch batch.
    s.a['q'][0,0]=R0+.1;s.a['q'][0,2]=0.
    n=s.summary()['steps']
    try:s.advance(7)
    except ArithmeticError:assert s.summary()['steps']==n
    else:raise RuntimeError('domain test failed')
    print('uniform scale and cutoff passed')

if __name__=='__main__':
    test_uniform()
    test_steel()
    test_cross()
