"""Compile the shared finite-c constitutive law with two sharp exterior charts."""
from pathlib import Path
import os
import subprocess
import tempfile
import sys

HERE = Path(__file__).resolve().parent


def material_source(*, consistent_cut_trace=False):
    source = (HERE.parent / "rebuild-11/soft/solver.cpp").read_text(encoding="utf8")
    types = source[:source.index("Metric metric(")]
    law = source[source.index("struct Material {"):source.index("struct Solid {")]
    # The derivatives of p must use the actual shared relaxation/heat rates
    # at a cut quadrature point. Pure elements use the unmodified local law.
    start = "Material par,bool flat,double speed=.4,double radius=3,double spin=.2)"
    assert law.count(start) == 1
    law = law.replace(start, "Material par,bool flat,double speed=.4,double radius=3,double spin=.2,const M* actualZ=nullptr,double actualHeat=0)")
    # The diameter solver also differentiates sqrt(det Z) with the shared
    # cut rate. Keep the archived 3-D formulation reproducible on restart.
    anchor = " V zd=" if consistent_cut_trace else " M Gd="
    assert law.count(anchor) == 1
    law = law.replace(anchor, " if(actualZ){o.Zdot=*actualZ;o.heatdot=actualHeat;}" + chr(10) + anchor)
    return types + (HERE/"charts.hpp").read_text(encoding="utf8") + law


def build(output):
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    vc = Path("C:/Program Files/Microsoft Visual Studio/2022/Community/VC/Auxiliary/Build/vcvars64.bat")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        (tmp/"material.hpp").write_text(material_source(),encoding="utf8")
        (tmp/"element.hpp").write_bytes((HERE/"element.hpp").read_bytes())
        (tmp/"solver.cpp").write_bytes((HERE/"solver.cpp").read_bytes())
        command = f'call "{vc}" >nul && cl /nologo /O2 /fp:precise /EHsc /std:c++17 /openmp /LD solver.cpp /Fe:thin.dll'
        subprocess.run(command, shell=True, cwd=tmp, check=True)
        (output.with_suffix(".new")).write_bytes((tmp/"thin.dll").read_bytes())
        os.replace(output.with_suffix(".new"),output)


if __name__=="__main__":
    build(sys.argv[1] if len(sys.argv)>1 else HERE/"thin.dll")
