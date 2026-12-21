from assemble import *
import qc
def present(n,k,s='take'):return shot(n,k,s).is_file()
def proof():
 for j in [*qc.clips,*qc.ids]:
    if j==333 and not (stage/'orbit/candidate.mp4').exists():continue
    if qc.pair(j)[1].exists() and not (stage/f'proof{j}.json').exists():
        # Ignore partial demo outputs until signed off by their rendering script.
        if j<20:
            if time.time()-qc.item(j).stat().st_mtime<15:continue
            try:qc.check(j)
            except Exception:continue
        qc.test(j)
if __name__=='__main__':
 t0=time.time()
 while time.time()-t0<7200:
    if present('future',1408) or present('zero-pair',64):holds()
    if present('wave-follow',-518,'master'):waves()
    if done(356) and present('zero-pair',502) and present('ray-chain',607,'final'):chain()
    if present('weyl-recall',255,'background') and not done(360):recall()
    if done(360) and present('shrinking-gate',230,'clear') and not done(362):shrink()
    if done(362) and not done(363):desk()
    proof()
    if all((stage/f'proof{j}.json').exists() for j in [*qc.clips,*qc.ids]):break
    time.sleep(18)
 print("end",time.ctime())
