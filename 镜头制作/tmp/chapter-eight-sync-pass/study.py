from camera import *
def schedule(name,data,w=544):
    assert not (p/'job.json').exists()
    (p/'take.json').write_text(json.dumps(data),'utf8')
    (p/'pending.json').write_text(json.dumps(dict(id=name,frames=list(range(len(data))),w=w,ss=1)),'utf8')
    (p/'pending.json').rename(p/'job.json')
    for cnt in range(650):
        if (p/'frames'/name/('%04d.png'%(len(data)-1))).exists():break
        if name+' error' in (p/'render.log').read_text():raise RuntimeError(name)
        time.sleep(.1)
    sheet(name,list(range(len(data))),4,320)
def sweep(k):
    return [view(k,bpos(k)+np.array([x,.67,z]),bpos(k)+np.array([-.68,.16,0]),97) for z in [1.6,2.55,3.72] for x in [2.95,1.55,.4,-.92,-2.25,-3.65,-5.23,-6.67]]
if __name__=='__main__':
    schedule('pos',sweep(372)+sweep(735)[8:16])
