from qc import *
from assemble import read_frame
def rgb(j,k,original=False):
 _,a,b,o,f,*_=rows[j]
 t=j not in clips or original
 p=Path(f) if t else output(j)
 return cv2.resize(read_frame(p,k+(o if t else 0)),(480,270),interpolation=cv2.INTER_AREA)
def change(i):
 def diff(old):
    return round(cv2.absdiff(rgb(i,size(i)-1,old),rgb(i+1,0,old)).mean(),3)
 return i,i+1,diff(True),diff(False)
if __name__=='__main__':
 stats=[change(i) for i in [*range(322,329),*range(331,364),*range(421,427)]]
 print('Seams',len(stats),'max',max(stats,key=lambda r:r[3]),flush=True)
 print('unusual increase',[r for r in stats if r[3]>r[2]*1.25+1],flush=True)
 print('holds',[r for r in stats if r[0]in (323,324,336,340,345,346,347,349,356,358,359,360,361,362,363,421)],flush=True)
 (stage/'seams.json').write_text(json.dumps(stats))
