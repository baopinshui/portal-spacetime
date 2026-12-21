"""Continuous, pressureless 2-D dust in a square struck by a finite-mass disk."""
import numpy as np
from scipy.integrate import cumulative_trapezoid


class DustImpact:
    def __init__(self, side, density_2d, mass, radius, center, speed, damping, end):
        self.L = side
        self.R = radius
        self.mass = mass
        self.rho = density_2d
        self.x, self.y0 = center
        self.v0 = speed
        if abs(self.x) + radius >= side/2 or self.y0 >= -radius or speed <= 0:
            raise ValueError('The incident disk must start above, with both tangent lines inside the square.')
        # Restitution of the previous contact law: damped compression, elastic release.
        if damping > 1:
            peak_time = np.arccosh(damping)/np.sqrt(damping**2-1)
        elif damping < 1:
            peak_time = np.arccos(damping)/np.sqrt(1-damping**2)
        else:
            peak_time = 1.
        self.e = np.exp(-damping*peak_time)
        # V(Y) is analytic. Only t(Y) = integral dY/V(Y) needs quadrature.
        end_y = self.y0 + speed*end
        self.Y = np.unique(np.r_[np.linspace(self.y0, end_y, 32769),
                                 [z for z in (-radius,0.,side-radius,side) if self.y0<z<end_y]])
        self.T = cumulative_trapezoid(1/self.velocity(self.Y), self.Y, initial=0.)

    def _swept(self, y):
        """Integral over b of cos(theta)^2 * max(y+R*cos(theta), 0)."""
        y=np.asarray(y)
        theta=np.arccos(np.clip(-y/self.R,0,1))
        b=self.R*np.sin(theta)
        integ1=b-b**3/(3*self.R**2)
        integ2=self.R**2*(3*theta/8+np.sin(2*theta)/4+np.sin(4*theta)/32)
        return 2*(y*integ1+integ2)

    def velocity(self,y):
        swept=self._swept(y)-self._swept(np.asarray(y)-self.L)
        return self.v0*np.exp(-(1+self.e)*self.rho*swept/self.mass)

    def center_y(self,t):
        return np.interp(t,self.T,self.Y)

    def outgoing(self,t,theta,y_hit):
        sn,cs=np.sin(theta),np.cos(theta)
        dt=t-np.interp(y_hit,self.Y,self.T)
        travel=(1+self.e)*self.velocity(y_hit)*cs*dt
        return np.stack((self.x+(self.R+travel)*sn,
                         y_hit+(self.R+travel)*cs),axis=-1)

    def tracers(self,pts,t):
        xy=np.array(pts,dtype=float)
        b=xy[:,0]-self.x
        inside=np.flatnonzero(abs(b)<self.R)
        theta=np.arcsin(b[inside]/self.R)
        hit=xy[inside,1]-self.R*np.cos(theta)
        active=hit<=self.center_y(t)
        xy[inside[active]]=self.outgoing(t,theta[active],hit[active])
        return xy

    def contours(self,t,samples=401):
        """Boundaries of the stationary and outgoing supports; samples tessellate curves only."""
        Y=self.center_y(t)
        L,R,x=self.L,self.R,self.x
        def rect(left,right,top,bottom):
            return np.array([[left,top],[right,top],[right,bottom],[left,bottom]])
        if Y<=-R:
            return [rect(-L/2,L/2,0,L)]
        polygons=[rect(-L/2,x-R,0,L),rect(x+R,L/2,0,L)]
        halfpi=np.pi/2
        near=np.arccos(np.clip(-Y/R,0,1))
        far=np.arccos(np.clip((L-Y)/R,0,1))
        th=np.unique(np.r_[np.linspace(-halfpi,halfpi,samples),-near,near,-far,far])
        cs=np.cos(th)
        if Y<L:
            # Lower edge of swept material lies on the disk, or terminates on a square edge.
            front=np.c_[x+R*np.sin(th),np.clip(Y+R*cs,0,L)]
            polygons += [np.vstack((front,[x+R,L],[x-R,L]))]
        th=th[(th>=-near)&(th<=near)]
        cs=np.cos(th)
        # In coordinates (normal angle, center at contact), the incoming square
        # has bounds -R*cos(theta) and min(Y, L-R*cos(theta)). Inside this
        # region the outgoing map has a single Jacobian sign (V' <= 0, e > 0).
        first=self.outgoing(t,th,-R*cs)
        last=self.outgoing(t,th,np.minimum(Y,L-R*cs))
        polygons.append(np.vstack((first,last[::-1])))
        return polygons

    def tracks(self,nodes,times):
        y=self.center_y(times)
        vel=self.velocity(y)
        balls=np.column_stack((np.full(len(times),self.x),y))
        tracers=np.stack([self.tracers(nodes,t) for t in times]).astype(np.float32)
        # dK_dust = (1+e)/2 * V * (-M dV). Dust carries the ball's lost momentum.
        delta=self.mass*(self.v0**2-vel**2)
        loss=(1-self.e)*delta/4
        stats=np.column_stack((.5*self.mass*vel**2+(1+self.e)*delta/4, np.zeros(len(y)),
                               np.full(len(y),self.mass*self.v0),np.ones(len(y)),np.zeros(len(y)),loss))
        return tracers,balls,stats
