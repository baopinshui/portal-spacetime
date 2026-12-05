"""Generate isolated roll solvers from the existing, validated constitutive FEM.

Only the stationary metric and the stress-free initial embedding differ.
Negative radius is an internal dispatch tag, never a physical negative length.
"""
from pathlib import Path
HERE=Path(__file__).resolve().parent
for label,src,dll,eps in [('rel',HERE.parent,'solid.dll','1'),('soft',HERE.parent/'si','solid_si2.dll','par.eps')]:
    dst=HERE/label;dst.mkdir(parents=True,exist_ok=True)
    for file in ['solid.py','gpu.py','run.py','solver.cpp']:
        s=(src/file).read_text(encoding='utf-8')
        if file=='solver.cpp':
            marker=' double ac=radius>0?'
            pos=s.index(marker)
            s=s[:pos]+''' // Axial roll. N=1 identically, with a spatially varying angular shift.
 if(radius<0){double y=q[1];g.beta={{spin*f*y,-spin*f*x,0}};
  g.db(0,1)=spin*f;g.db(1,0)=-spin*f;g.db(0,2)=spin*df*y;g.db(1,2)=-spin*df*x;return g;}
'''+s[pos:]
            pos=s.index('   if(mode==2)')
            s=s[:pos]+f'''   if(!flat&&radius<0){{double ang=spin*t,cc=cos(ang),ss=sin(ang);
    q={{{{-cc*A[0]-ss*A[1],-ss*A[0]+cc*A[1],L-.3+A[2]*sqrt(1-{eps}*bodySpeed*bodySpeed)-bodySpeed*t}}}};
    v={{{{-spin*q[1],spin*q[0],-bodySpeed}}}};}}
'''+s[pos:]
        if file=='run.py':
            s=s.replace('dest=HERE/\'results\'/args.name;', "\n    if args.name=='production_n48':args.end=max(args.end,60.);args.settle=2e-6\n    dest=HERE/'results'/args.name;")
            begin=s.index("    config['geometry']['phase_convention']")
            end=s.index('    factory=Solid',begin)
            c='args.light_speed' if label=='soft' else '1.'
            s=s[:begin]+f'''    assert args.radius<0, 'This driver is specifically for axial roll.'
    config['geometry'].update(motion='axial_roll',axis_distance=0.,center_speed=0.,center_gamma=1.,lab_omega=args.spin,edge_speed=2*args.spin,body_speed=args.body_speed,phase_convention='undisturbed incoming center extrapolates to the entry central plane at t=0; mouth roll phase zero there')
    if {c} and max(abs(args.body_speed),abs(args.spin)*2.3)>={c}:raise ValueError('Timelike admission failed')
'''+s[end:]
        (dst/file).write_text(s,encoding='utf-8')
    (dst/'build.cmd').write_text('@echo off\ncall "C:\\Program Files\\Microsoft Visual Studio\\2022\\Community\\VC\\Auxiliary\\Build\\vcvars64.bat" >nul\ncl /nologo /std:c++17 /O2 /fp:precise /openmp:llvm /EHsc /LD solver.cpp /Fe:'+dll+'\n')
