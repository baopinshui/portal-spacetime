from read_caps import *
T=4233600000
for i,p in enumerate(d_full.paragraphs):
 t=p.text
 l=t[:min(24,len(t))]
 cursor=next((k for k in range(len(caps)) if ''.join(caps[k:k+3]).startswith(l)),None)
 t0=int(a[cursor][0])/T/60 if cursor is not None else None
 print(i,str(round(t0,1) if t0 is not None else '-'),t[:95], ' … ',t[-55:] if len(t)>100 else '')
