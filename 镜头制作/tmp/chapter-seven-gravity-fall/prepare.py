import json
from pathlib import Path
import numpy as np

w=Path(__file__).resolve().parent
prev=w.parent/'chapter-seven-gravity-orbit'
base=json.loads((prev/'rest.scene.json').read_text('utf8'))
start=124472
playhead=124932
count=playhead-start+1
release=191
paper_start=124871-start
seconds_per_frame=.48/60


def ease(x,a,b):
    t=np.clip((x-a)/(b-a),0,1)
    return float(t**3*(10+t*(-15+6*t)))


def approach(k):
    u=ease(k,8,release)
    origin=np.array(base['camera']['state']['q'])
    gate=np.array(base['mouths'][0]['center'])
    end=gate+np.array([.16,5.49,.30])
    eye=(1-u)*origin+u*end
    eye[1]+=.68*np.sin(np.pi*u)
    # Look toward the lower gate during the approach, then carry that orientation through it.
    aim0=np.array(base['camera']['forward'])
    d=gate-eye
    desired=d/np.linalg.norm(d)
    t=ease(k,10,162)
    look=(1-t)*aim0+t*desired
    return eye,look/np.linalg.norm(look)


def build():
    eye0,forward=approach(release)
    data=[]
    for k in range(count):
        eye,d=approach(k)
        vel=(approach(k+.05)[0]-approach(k-.05)[0])/(.1*seconds_per_frame)
        t=max(0,k-release)*seconds_per_frame
        data.append(dict(eye=eye.tolist(),forward=d.tolist(),velocity=vel.tolist(),
                         time=(k+1)*seconds_per_frame,fallTime=t,dist=.5*9.8*t*t))
    (w/'states.json').write_text(json.dumps({'R':data}),'utf8')
    (w/'rest.scene.json').write_text(json.dumps(base,ensure_ascii=False),'utf8')
    launcher=(prev/'render.cjs').read_text('utf8')
    launcher=launcher.replace("path.join(dir,'../chapter-seven-gravity-compare/scene.js')","path.join(dir,'scene.js')")
    launcher=launcher.replace("await ev('makeComparisonFrames('+width+')')","await ev('makeComparisonFrames('+width+','+fs.readFileSync(path.join(dir,'rest.scene.json'),'utf8')+')')")
    launcher=launcher.replace('[0,80,180,290,400,450,520,1055]','[0,65,125,191,260,319,360,399,429,459]')
    launcher=launcher.replace("console.log('Resting scene native reload OK with both frequency controls on');",
          "console.log('Native travel',await ev('window.travelProof'));")
    (w/'render.cjs').write_text(launcher,'utf8')

    paper=(w.parent/'chapter-seven-tidal-paper/render.cjs').read_text('utf8')
    left=paper.index('const previous=');right=paper.index('ws.close()',left)
    paper=paper[:left]+"""await ev(fs.readFileSync(path.join(dir,'paper.js'),'utf8'));
const image=await ev('renderPaper()');
fs.writeFileSync(path.join(dir,'paper.png'),Buffer.from(image,'base64'));
"""+paper[right:]
    (w/'paper.cjs').write_text(paper,'utf8')


if __name__=='__main__':
    build()
