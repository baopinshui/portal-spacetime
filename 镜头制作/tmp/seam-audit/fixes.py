from pathlib import Path
d=Path('tmp/seam-audit')
def fixh(h):
 return h.replace('uv.x>max(.0038,build.z) || uv.y>build.y','(build.z<1. && uv.x>max(.0038,build.z)) || (build.y<1. && uv.y>build.y)').replace('uv.x>band || uv.y>build.y','(band<1. && uv.x>band) || (build.y<1. && uv.y>build.y)')
def fixs(s):
 return s.replace('out.getContext("2d",{alpha:false})','out.getContext("2d",{alpha:false,willReadFrequently:true})').replace('linked.getContext("2d")','linked.getContext("2d",{willReadFrequently:true})')
for tag in ['paper','grid']:
 q=d/tag;(q/'fix.html').write_text(fixh((q/'base.html').read_text(encoding='utf8')),encoding='utf8');(q/'fix.js').write_text(fixs((q/'base.js').read_text(encoding='utf-8-sig')),encoding='utf8')
