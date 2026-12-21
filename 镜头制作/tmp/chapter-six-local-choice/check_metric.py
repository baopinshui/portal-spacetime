# coding: utf-8
"""Check the metric actually printed on the foreground, on the comparison surface u=v=0."""
import sympy as s
x,y,u,v,b,L,k,eta=s.symbols('x y u v b L k eta', real=True)
A=eta/L-k*y
q=[x,y,u,v];dx,dy,du,dv=s.symbols('dx dy du dv')
D=[dx,dy,du,dv]
line=dx**2+dy**2-(du+u*A*dx)*(dv-v*A*dx)
g=s.hessian(line,D)/2
assert g.det().simplify()==-s.Rational(1,4)
on={u:0,v:0}
G=g.subs(on).inv()
for i in range(2):
    for a in range(4):
        for j in [2,3]:
            value=sum(G[a,r]*(g[r,j].diff(q[i])+g[r,i].diff(q[j])-g[i,j].diff(q[r]))/2 for r in range(4)).subs(on).simplify()
            want=(A if j==2 else -A) if i==0 and a==j else 0
            assert s.simplify(value-want)==0
# A translated patch requires only a rapidity change of its two normal null coordinates.
r=s.exp(-k*b*x)
translated=line.subs({y:y-b,u:r*u,v:v/r,du:r*(du-k*b*u*dx),dv:(dv+k*b*v*dx)/r},simultaneous=True)
assert s.simplify(line-translated)==0
assert s.simplify(s.integrate(A.subs(y,0),(x,0,L))-eta)==0
assert -s.diff(A,y)==k
print('Metric Lorentzian, equal patch forms, both Levi-Civita boosts verified.')

