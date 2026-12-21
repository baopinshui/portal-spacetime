"""Highlight the original STIX ink in place. Times are local to the second caption."""
import numpy as np
import cv2 as cv
yellow=(255,230,35)
def ease(k,a,b):
    t=max(0,min(1,(k-a)/(b-a)))
    return t**3*(10+t*(6*t-15))

# x bounds, y bounds, underline, start, end of primary emphasis, sustained amount.
# Read across the scale row from the free input, then link dimensions and boundary
# embedding to the time derivative and both occurrences of the shift in g.
chain=[
    ((1282,1379,355,408),413,  0, 53,1.00), # lambda_sigma(tau)
    ((1029,1233,355,406),413, 42, 88, 0.0), # d tau_sigma
    ((468,748,355,435), 440, 83,150, 1.0), # log f
    ((448,708,130,185),   0,103,148, 0.0), # spatial branch of the same f
    ((140,548,767,819), 824,140,233,1.00), # R,a,h on each side
    ((1199,1238,835,880),884,162,223,1.0), # embedding at that boundary
    ((797,984,355,409), 413,219,281,1.00), # H = time derivative of log f
    ((1109,1172,200,256),258,253,309,1.00), # expansion contribution H rho
    ((803,852,197,255),  0,273,308,1.0), # beta^i
    ((448,513,28,114),  116,295,370,1.00), # conformal factor
    ((1079,1149,28,114),116,295,370,1.00), # beta^i
    ((1426,1497,28,114),116,295,370,1.00), # beta^j
]
def mark(original,k):
    out=original.copy()
    for (x,r,y,b),u,start,end,hold in chain:
        rise=ease(k,start,start+18)
        if not rise:continue
        fall=ease(k,end,end+20)
        opacity=rise*(1-(1-hold)*fall)
        ink=original[y:b,x:r,:3]
        # The original ink (251,250,246) lies over a dark stroke (11,17,21).
        # Only change the ink contribution. Preserve the alpha of the typeset edges.
        amount=np.maximum((ink[:,:,0].astype('f')-11)/240,0)*opacity
        # The comma sits under the overhang of the italic f in H.
        if x==797:amount[382-y:,978-x:]=0
        dst=out[y:b,x:r,:3]
        dst[:]=np.rint(ink+amount[:,:,None]*np.array([4,-20,-211],np.float32)).clip(0,255).astype('u1')
        if u and fall<1:
            # Match the centred 3px underline and 6px dark backing in the free-release shot.
            t=ease(k,start+3,start+27)
            if not t:continue
            if x==797:r=978
            dx=(r-x)*.5*t
            x0,x1=round((x+r)/2-dx),round((x+r)/2+dx)
            line=out[u-7:u+8,x0-5:x1+6]
            patch=line.copy()
            cv.line(patch,(5,7),(x1-x0+5,7),(15,20,34,255),6,cv.LINE_AA)
            cv.line(patch,(5,7),(x1-x0+5,7),(*yellow,255),3,cv.LINE_AA)
            alpha=rise*(1-fall)
            cv.addWeighted(patch,alpha,line,1-alpha,0.,dst=line)
    return out
