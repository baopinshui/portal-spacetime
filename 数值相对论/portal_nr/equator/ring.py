"""Euclidean vector and cubic interpolation helpers."""
from pathlib import Path
import numpy as np

HERE = Path(__file__).resolve().parent
STEPS = [0, 758, 1014, 1036, 1270, 1484]
L = np.pi/2
H, R = .30/L, 2.


def dot(u,v):
    return np.einsum("...i,...i->...",u,v)


def norm(u):
    return np.sqrt(dot(u,u))


def unit(u):
    return u/norm(u)[...,None]


def nextj(u):
    return np.roll(u,-1,axis=1)


def herm(a,b,da,db,t):
    return a+(b-a)*((3-2*t)*t*t)+t*(1-t)*((1-t)*da-t*db)
