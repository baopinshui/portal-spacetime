import sympy as s

t, u, v, w = x = s.symbols("ct theta beta phi", real=True)
h, a, R = s.symbols("h a R", positive=True)
b = a - h*s.cos(u)
rho = R + b*s.cos(v)
d = [-1, h*h, b*b, rho*rho]
g = s.diag(*d)

def christ(i,j,k):
    return (g[i,j].diff(x[k]) + g[i,k].diff(x[j]) - g[j,k].diff(x[i])) / (2*d[i])

Gamma = [[[christ(i,j,k) for k in range(4)] for j in range(4)] for i in range(4)]
rc = s.Matrix(4,4,lambda i,j: sum(
    Gamma[k][i][j].diff(x[k]) - Gamma[k][i][k].diff(x[j]) +
    sum(Gamma[k][k][l]*Gamma[l][i][j] - Gamma[k][j][l]*Gamma[l][i][k] for l in range(4))
    for k in range(4)))
k1,k2,k3 = 1/h, -s.cos(u)/b, -s.cos(u)*s.cos(v)/rho
scale = [1,h,b,rho]
scalar=sum(rc[i,i]/d[i] for i in range(4))
pred=s.diag(k1*k2+k2*k3+k3*k1,-k2*k3,-k3*k1,-k1*k2)
for i in range(4):
    for j in range(4):
        diff=(rc[i,j]-scalar*g[i,j]/2)/(scale[i]*scale[j])-pred[i,j]
        assert s.trigsimp(s.factor(diff))==0,(i,j)
print("All 16 orthonormal Einstein tensor components verified directly from the metric.")
