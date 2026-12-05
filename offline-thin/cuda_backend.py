"""Float64 CUDA backend for the sharp-interface tetrahedra."""
import os
from pathlib import Path
import re
import site

import numpy as np
from build import HERE, material_source

_dll_dirs = [os.add_dll_directory(str(p)) for root in site.getsitepackages()
             for p in Path(root,"nvidia").glob("*/bin")]
import cupy as cp


def device_source(eps, speed, radius, vertices=4):
    material = material_source(consistent_cut_trace=vertices==3).split("constexpr double PI=", 1)[1]
    material = "constexpr double PI=" + material
    material = material.replace("double& operator", "__device__ double& operator")
    material = material.replace("double operator", "__device__ double operator")
    material = re.sub(r"^(V|M|double|Metric|Eval) ", r"THIN_FN \1 ", material, flags=re.M)
    material = material.replace("std::memcpy(a.x,p,24);", "for(int i=0;i<3;i++)a.x[i]=p[i];")
    material = material.replace("std::memcpy(a.x,p,72);", "for(int i=0;i<9;i++)a.x[i]=p[i];")
    constants = f"constexpr double run_eps={eps:.17e},run_speed={speed:.17e},run_radius={radius:.17e};"
    return "\n".join(("#define THIN_FN __device__ __forceinline__", material,
                       (HERE/"element.hpp").read_text(encoding="utf8"), constants,
                       f"constexpr int K={vertices};", (HERE/"thin_cuda.cu").read_text(encoding="utf8"),
                       (HERE/"diameter.cu").read_text(encoding="utf8") if vertices==3 else ""))


class CudaBody:
    def __init__(self, cells, grad, qv, z, eps, speed, radius):
        nv, ne = len(qv), len(cells)
        vertices=cells.shape[1]
        if vertices not in (3,4) or z.shape!=(ne,vertices,10) or grad.shape!=(ne,vertices,3):
            raise ValueError("Incompatible element geometry or material state")
        self.module = cp.RawModule(code=device_source(eps, speed, radius, vertices),
                                   options=("--std=c++17", "--fmad=false"))
        self.elements, self.gather, self.stage, self.fields = (
            self.module.get_function(name) for name in ("elements", "gather", "stage", "fields"))
        self.ids, self.grad = cp.asarray(cells), cp.asarray(grad)
        # Stable sort keeps the CPU's original cell/corner accumulation order.
        corners = np.argsort(cells.ravel(), kind="stable").astype(np.int32)
        offsets = np.empty(nv+1, np.int32)
        offsets[0] = 0
        np.cumsum(np.bincount(cells.ravel(), minlength=nv), out=offsets[1:])
        self.offsets, self.corners = cp.asarray(offsets), cp.asarray(corners)
        self.y = cp.empty(qv.size+z.size, dtype=cp.float64)
        self.temp, self.rates = cp.empty_like(self.y), cp.empty_like(self.y)
        self.qsize = qv.size
        self.qv = self.y[:qv.size].reshape(qv.shape)
        self.z = self.y[qv.size:].reshape(z.shape)
        self.qv.set(qv)
        self.z.set(z)
        self.local = cp.empty((ne,48), dtype=cp.float64)
        self.energy, self.clearance, self.peaks, self.speeds = (
            cp.empty(ne, dtype=cp.float64) for _ in range(4))
        self.stress = cp.empty((ne,6), dtype=cp.float64)
        self.stretch = cp.empty((ne,3), dtype=cp.float64)
        self.bad = cp.zeros(1, dtype=cp.int32)
        self.ne, self.nv, self.size = map(np.int32,(ne,nv,self.y.size))

    @property
    def device_name(self):
        return cp.cuda.runtime.getDeviceProperties(cp.cuda.runtime.getDevice())["name"].decode()

    def rhs(self, y):
        self.elements(((int(self.ne)+63)//64,), (64,), (
            self.ids,self.grad,y,y[self.qsize:],self.rates[self.qsize:],self.local,
            self.energy,self.clearance,self.bad,self.ne))
        self.gather(((int(self.nv)+127)//128,), (128,), (
            y,self.rates,self.local,self.offsets,self.corners,self.bad,self.nv))

    def steps(self, dt, count):
        blocks = ((int(self.size)+255)//256,)
        for _ in range(count):
            for src,dest,alpha in ((self.y,self.temp,1.),(self.temp,self.temp,.25),
                                   (self.temp,self.y,2./3)):
                self.rhs(src)
                self.stage(blocks,(256,),(self.y,src,self.rates,dest,self.size,
                                          np.float64(alpha),np.float64(dt)))

    def diagnose(self):
        self.rhs(self.y)
        if self.bad.get()[0]:
            raise RuntimeError("Inadmissible CUDA element or nodal mass")
        return float(self.energy.mean()), float(self.clearance.min())

    def output_fields(self, rho):
        self.fields(((int(self.ne)+127)//128,), (128,), (
            self.ids,self.grad,self.qv,self.z,self.stress,self.stretch,self.peaks,
            self.speeds,self.bad,self.ne,np.float64(rho)))
        if self.bad.get()[0]:
            raise RuntimeError("Inadmissible CUDA stress or stretch")
        j = int(cp.argmax(cp.abs(self.peaks)))
        return (self.stress.get(),self.stretch.get(),float(self.speeds.max()),
                j,float(self.peaks[j]))
