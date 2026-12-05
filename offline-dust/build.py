"""Snapshot the existing, cancellation-free finite-c portal metric and build."""
import pathlib, subprocess, hashlib, json
HERE=pathlib.Path(__file__).resolve().parent
source=(HERE.parent/'offline-solid/si/solver.cpp').read_text()
metric=source[source.index('constexpr double PI='):source.index('struct Material ')]
body=(HERE/'integrator.cpp').read_text()
(HERE/'generated.cpp').write_text('#include <cmath>\n#include <cstring>\n#include <omp.h>\n'+metric+'\n'+body)
(HERE/'build.cmd').write_text('@echo off\ncall "C:\\Program Files\\Microsoft Visual Studio\\2022\\Community\\VC\\Auxiliary\\Build\\vcvars64.bat" >nul\ncl /nologo /std:c++17 /O2 /fp:precise /openmp:llvm /EHsc /LD generated.cpp /Fe:dust.dll\n')
subprocess.run(['cmd','/c',str(HERE/'build.cmd')],cwd=HERE,check=True)
(HERE/'source-hashes.json').write_text(json.dumps({str(p.name):hashlib.sha256(p.read_bytes()).hexdigest() for p in [HERE/'generated.cpp',HERE/'integrator.cpp',HERE.parent/'offline-solid/si/solver.cpp']},indent=2))
