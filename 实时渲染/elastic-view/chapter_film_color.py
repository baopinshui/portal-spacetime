"""Apply the film display transform when replaying chapter-seven physics captures."""
from pathlib import Path
import re


CAPTURE_GROUPS = {
    'center-pull', 'center-split', 'corner', 'dust-overview', 'exit-five',
    'flip-limit', 'rigid-desk', 'roll-limit', 'roll-three', 'si-quad',
    'thin-pair', 'tidal-paper', 'voxel-exit',
}


def film_shader(source, capture):
    folder = capture.resolve()
    if not any(p.name.startswith('chapter-seven-') and p.name.removeprefix('chapter-seven-') in CAPTURE_GROUPS for p in folder.parents):
        return source
    if 'displayCurve(displayRGB)' in source:
        return source
    canonical = (Path(__file__).resolve().parents[1] / 'portal_realtime_v3_3.html').read_text('utf8')
    function = re.search(r'vec3 displayCurve\(vec3 x\)\s*\{[^}]+\}', canonical)[0]
    start = source.rindex('void main(')
    source = source[:start] + function + '\n' + source[start:]
    ordinary = 'outColor=vec4(pow(clamp(col,0.,1.),vec3(1./2.2)),1.);'
    volume = 'vec3 display=pow(clamp(col,0.,1.),vec3(1./2.2));outColor=vec4(fieldLight+fieldTrans*display,1.);'
    color = 'vec3 displayRGB=pow(clamp(col,0.,1.),vec3(1./2.2));\n'
    color += '  vec3 graded=uDebug==0&&done&&!singular&&!unresolvedMouth&&!failed?displayCurve(displayRGB):displayRGB;\n'
    if 'uniform float uPrintWeight;' in source:
        # The preceding paper image is already in display space.
        color += '  if(solidNearest&&printedTop)graded=mix(graded,displayRGB,uPrintWeight);\n'
    if volume in source:
        return source.replace(volume, color + '  outColor=vec4(fieldLight+fieldTrans*graded,1.);')
    if ordinary not in source:
        raise ValueError(f'Unknown chapter capture color output: {capture}')
    return source.replace(ordinary, color + '  outColor=vec4(graded,1.);')
