from pathlib import Path
import sys,subprocess as sp,json,hashlib
w=Path(__file__).resolve().parent
root=w.parents[1]
app=root/'portal_realtime_v3_3.html'
live=app.read_text('utf-8')
shots=[('rim-split','scene','render',576,'45-02-34'),('blue-end','master','master',814,'45-43-54')]
def render(shot,legacy=False):
    name,h,c,k,tc=shot
    folder=w.parent/('chapter-six-'+name)
    d=w/(('old-' if legacy else 'new-')+name)
    d.mkdir(exist_ok=True)
    old=(folder/(h+'.html')).read_text('utf8')
    ctrl=(folder/(c+'.cjs')).read_text('utf8')
    running=old[old.rindex('(()=>{window.beginCompound='):old.rindex('syncParameters();syncCameraUI();initialize();')]
    base=live if not legacy else old[:old.rindex('(()=>{window.beginCompound=')]+old[old.rindex('syncParameters();syncCameraUI();initialize();'):]
    marker=('' if legacy else 'if(!pocketMode)')+'syncParameters();syncCameraUI();initialize();'
    assert base.count(marker)==1
    running=running.replace("film.toDataURL('image/jpeg',.977)","film.toDataURL('image/png')").replace('return film.toDataURL','window.frameInfo={settings:{...settings},frame:k,render:getState().render,camera:getState().camera,width,height};return film.toDataURL')
    assert 'window.frameInfo=' in running
    doc=base.replace(marker,running+'\n'+marker)
    (d/(h+'.html')).write_text(doc,'utf8')
    ctrl=ctrl.replace("mode==='probe'?'.png':'.jpg'","'.png'").replace("ws.close();","fs.writeFileSync(path.join(out,'info.json'),JSON.stringify(await ev('window.frameInfo'),null,2));ws.close();")
    (d/'proof.cjs').write_text(ctrl,'utf8')
    sp.run(['node','proof.cjs','proof','--frames='+str(k)],cwd=d,timeout=100,check=True)
    info=json.loads((d/'proof/info.json').read_text('utf8'))
    print(tc,'archive' if legacy else 'current',info['width'],info['height'],info['render'].get('renderer'),{s:x for s,x in info['settings'].items() if s.startswith('shift') or s in ['fov','exposure','lightSpeed','colorShift','doppler','step','clockShift','budget']},flush=True)
if __name__=='__main__':
    for shot in shots:
        if 'both' in sys.argv or shot[0] in sys.argv:render(shot,'legacy' in sys.argv)
