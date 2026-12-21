from release import *
# Q_j = B^j (T_j - T_light) for the j-th exit at the upper face.
# Use the conserved local energy for an entire layer. No iterations in the rays.
def audit(z,half):
    lo,hi=A+z-half,A+z+half
    assert lo>D and hi<U and B*lo>hi
    # For each release radius the positive first-arrival derivative is followed
    # only by negative time-of-flight derivatives. Bound all prefixes from below
    # on short radius intervals, including the uncomputed geometric tail.
    def lower_bound(v0,v1):
        d=A/sqrt(v1*v1-D*D)
        for j in range(30):
            k=v0*B**j
            if j:
                d-=A*B**j/v0*(1/sqrt(1-(U/k)**2)-1/sqrt(1-(D/k)**2))
            t=(A*N/k)**2
            d-=B**j/v0*a*(w@(t/(N*(1-t)**1.5)))
        d-=(A*log(U/D)+a*(w@(1/N)))*(U/v0)**2/v0*B**(-30)/(1-1/B)*1.01
        return d/5
    r=np.linspace(lo,hi,121)
    deriv=min(lower_bound(i,j) for i,j in zip(r,r[1:]))
    assert deriv>0
    # Each subsequent copy is faster than the preceding one at the same point.
    # Thus separation in arrival time is smallest at the end of a circuit.
    early=np.array(list(sequence(z-half)))
    late=np.array(list(sequence(z+half)))
    margins=early[1:]/B-late[:-1]
    # Beyond round 30 bound the positive correction to the later edge of the earlier copy.
    tail=(A*log(U/D)+a*(w@(1/N)))*(U/hi)**2*B**-30/(1-1/B)/5
    margin=min(margins[:29].min(),early[29]/B-late[29]-tail)
    print('z range',lo-A,hi-A,'min within-turn derivative',deriv,'scaled gap bound',margin,'tail',tail)
    assert margin>0 and late[-1]<0
    return True
if __name__=='__main__':
    audit(Z,HALF)
    print('at 4 m for comparison',q(4-HALF)/B-q(4+HALF))
    print('at 4 m point',q(4))
    print('light limit',L/5)
