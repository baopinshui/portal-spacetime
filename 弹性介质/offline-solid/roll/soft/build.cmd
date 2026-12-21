@echo off
call "C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat" >nul
cl /nologo /std:c++17 /O2 /fp:precise /openmp:llvm /EHsc /LD solver.cpp /Fe:solid_si2.dll
