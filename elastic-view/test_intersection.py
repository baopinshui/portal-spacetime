"""Check the analytic worldline-shear solve against known 4D simplex hits."""
import numpy as np,json,pathlib
rng=np.random.default_rng(4701);worst=0.;tested=0
for trial in range(20000):
 p=rng.normal(size=(3,3));p[1:]=p[0]+rng.normal(size=(2,3))*.08;v=rng.normal(size=(3,3))*.2;ev=np.empty((6,4));ev[:3,:3]=p;ev[3:,:3]=p+v/30;ev[:3,3]=p[:,2]*.4;ev[3:,3]=1+(p[:,2]+v[:,2]/30)*.4
 part=trial%3;idx=[[0,1,2,5],[0,1,4,5],[0,3,4,5]][part];A,B,C,D=ev[idx];e,f,g=(B-A,C-A,D-C) if part==0 else (B-A,D-C,C-B) if part==1 else (C-B,D-B,B-A)
 w=rng.random(4);w/=w.sum();hit=w@ev[idx];K=rng.normal(size=4);K[3]=[0,-30,35][trial%3];distance=rng.uniform(.01,4);X=hit-distance*K
 velocity=g[:3]/g[3];ep=e[:3]-velocity*e[3];fp=f[:3]-velocity*f[3];r=(X-A)[:3]-velocity*(X[3]-A[3]);direction=K[:3]-velocity*K[3];h=np.cross(direction,fp);det=ep@h
 if abs(det)<1e-6*np.linalg.norm(ep)*np.linalg.norm(h):continue
 alpha=r@h/det;cross=np.cross(r,ep);beta=direction@cross/det;lam=fp@cross/det;u=(X[3]-A[3]+lam*K[3]-alpha*e[3]-beta*f[3])/g[3]
 got=np.array([1-alpha-beta,alpha,beta-u,u] if part==0 else [1-alpha,alpha-u,u-beta,beta] if part==1 else [1-u,u-alpha-beta,alpha,beta]);error=max(abs(lam-distance),np.max(abs(got-w)));worst=max(worst,error);tested+=1
assert worst<1e-7,worst
out={'randomKnownIntersections':tested,'worstAbsoluteError':worst,'causalDirections':'spacelike, null-scale and timelike-scale; oblique simultaneity planes'};print(out);pathlib.Path(__file__).with_name('intersection-verification.json').write_text(json.dumps(out,indent=2))
