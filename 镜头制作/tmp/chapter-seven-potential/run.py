from pathlib import Path
import json
import shutil

w=Path(__file__).resolve().parent
fall=w.parent/'chapter-seven-gravity-fall'
start,local,branches,negative,unique,replay,clear,end=124933,125058,125375,125705,125839,126143,126777,127281
origin,release,dt=124472,191,.48/60


def prepare():
    shutil.copyfile(fall/'rest.scene.json',w/'rest.scene.json')
    shot=json.loads((fall/'states.json').read_text('utf8'))['R'][-1]
    frames=[]
    for frame in range(replay,end):
        k=frame-origin
        frames.append(dict(time=(k+1)*dt,fallTime=(k-release)*dt,sharp=frame>=clear-7))
    (w/'states.json').write_text(json.dumps({'R':frames}),'utf8')
    s=(fall/'render.cjs').read_text('utf8').replace('const end=JSON.parse',"""fs.writeFileSync(path.join(dir,'travel.json'),JSON.stringify(await ev('window.travelProof')));
    const end=JSON.parse""").replace('[0,65,125,191,260,319,360,399,429,459]','[0,125,633,730,1100]')
    (w/'render.cjs').write_text(s,'utf8')
    js=(fall/'scene.js').read_text('utf8')
    a=js.index('  window.travelProof');b=js.index('    if(!window.travelProof.frequency)',a)
    js=js[:a]+(w/'travel.js').read_text('utf8').replace('RELEASE_POSE',json.dumps([shot['eye'],shot['forward']]))+js[b:]
    js=js.replace("    ctx.drawImage(canvas,0,0);\n    return film.", "    return film.")
    (w/'scene.js').write_text(js,'utf8')


if __name__=='__main__':prepare()
