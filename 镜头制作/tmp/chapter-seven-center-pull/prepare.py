from copy import deepcopy
from pathlib import Path
import json
import os
import sys
import numpy as np

here = Path(__file__).resolve().parent
root = here.parents[1]
native = root/'elastic-view'
original = native/'newmetric-00_rel_center_overview'
cap = here/'capture'
cap.mkdir(exist_ok=True)
sys.path.insert(0,str(here.parent/'chapter-seven-stress-words'))
import render as last

def read(p):
    return json.loads(p.read_text('utf8'))

def write(p,data):
    p.write_text(json.dumps(data,ensure_ascii=False,separators=(',',':')),'utf8')

def ease(x):
    t = np.clip(x,0,1)
    return t**3*(10+t*(-15+6*t))

def relative_camera(f):
    # Fixed horizontal lens. Lift vertically at first, then back away and look
    # towards the midpoint of the two mouths as their signs enter the frame.
    tan = np.tan(np.deg2rad(93)/2)
    d = .3464/tan
    top = np.array([-4.,.44,0.])
    start = top + [0,d,0]
    end = np.array([-7.,4.,6.5])
    u = ease(f/104)
    lift = ease(f/76)
    q = start + (end-start)*[u,lift,u]
    # Keep the top face in sight during the lift, then hold the two-mouth view.
    target_y = .44 + u*(4.-6.5*np.tan(np.deg2rad(27.8))-.44)
    pitch = np.arctan2(q[1]-target_y,q[2])
    right = np.array([1.,0.,0.])
    up = np.array([0,np.cos(pitch),-np.sin(pitch)])
    fw = np.array([0,-np.sin(pitch),-np.cos(pitch)])
    # Retarded emission time advances even while the observer pulls away.
    # At the settled view the emitting body has not yet been cut.
    emission = np.interp(f,[0,100,299],[-3.8,-2.65,4.9])
    if f > 299:
        emission += (f-299)*(4.9+2.65)/(299-100)
    epoch = emission + np.linalg.norm(q-top)
    return q,right,up,fw,tan,epoch

def make_capture(first_frame=0, frame_count=300, cap=cap):
    cap.mkdir(parents=True,exist_ok=True)
    config = read(original/'render.json')
    frames = read(original/'frames.json')
    initial,final = frames[0],frames[-1]
    assert config['asset']=='rel_center.psolid.gz'
    def obj_file(frame):
        return next(t for t in frame['textures'] if t['unit']==0)['file']
    def object_table(f):
        return np.fromfile(original/obj_file(f),np.float32).astype(float)
    obj0,obj1 = object_table(initial),object_table(final)
    # The marker table is affine in the camera epoch in these fixed scene
    # coordinates. Moving tetrads are evaluated analytically by the shader.
    assert np.max(abs((obj0+(obj1-obj0)*(270/599))-object_table(frames[270])))<2e-5
    for t in config['textures']+config['cutTextures']:
        if not (cap/t['file']).exists():
            os.link(original/t['file'],cap/t['file'])
    # Native texture uploader expects RGBA float32; store the preceding surface
    # image at native resolution so the first frame recovers the original print.
    saved_print = here/'capture/print.bin'
    if first_frame > 0 and saved_print.is_file():
        if not (cap/'print.bin').exists():
            os.link(saved_print,cap/'print.bin')
    else:
        rgb = last.frame(489)[:,:,::-1]
        palette = np.ones((1080,1920,4),np.float32)
        palette[:,:,:3] = rgb/255
        palette.tofile(cap/'print.bin')
    config['textures'].append(dict(unit=15,width=1920,height=1080,components=4,integer=False,file='print.bin'))
    shader = (original/'solid.frag').read_text('utf8')
    shader = shader.replace('out vec4 outColor;', '''out vec4 outColor;
uniform highp sampler2D uFacePrint;
uniform float uPrintWeight;
vec2 printUV;
bool printedTop=false;''',1)
    anchor = 'if(solidLOD>=0&&(uSolidColor==1||uSolidColor==2))'
    assert shader.count(anchor)==1
    shader = shader.replace(anchor, '''printedTop = min(esMaterial(ids.x).y,min(esMaterial(ids.y).y,esMaterial(ids.z).y))>.43999;
 printUV = vec2(.5)-material.xz/vec2(.6928,.3897);
 '''+anchor)
    anchor = 'color=solidColor*light;sourceEnergy='
    assert shader.count(anchor)==1
    shader = shader.replace(anchor,'''color=solidColor*light;
 if(printedTop&&uPrintWeight>0.) {
   vec3 srgb=texture(uFacePrint,printUV).rgb;
   vec3 radiance=-log(max(vec3(.00001),1.-pow(srgb,vec3(2.2))))/uExposure;
   color=mix(color,radiance,uPrintWeight);
 }
 sourceEnergy=''')
    (cap/'solid.frag').write_text(shader,'utf8')
    rows=[]
    for f in range(first_frame,first_frame+frame_count):
        q,right,up,fw,tan,epoch = relative_camera(f)
        k = (epoch-3)/(599/60)
        row = deepcopy(initial)
        uniforms = row['uniforms']
        for key in ('uCenters[0]','uClocks[0]','uProperRanges[0]'):
            a = np.array(uniforms[key]['args'],float)
            b = np.array(final['uniforms'][key]['args'],float)
            uniforms[key]['args'] = (a+k*(b-a)).tolist()
        def put(key,args):
            uniforms[key]['args']=args
        put('uEpochSeconds',[epoch])
        step = (epoch+6)*30
        put('uSolidFrame',[int(np.floor(step))])
        put('uSolidTime',[[-6,1/30,(step%1)/30,uniforms['uSolidTime']['args'][0][3]]])
        put('uCamQ',[q.tolist()])
        for key,value in zip(('uCamRight','uCamUp','uCamForward'),(right,up,fw)):
            put(key,[[0,*value]])
        put('uCamRest',[False,[*right,*up,*fw]])
        put('uTanHalfFov',[tan])
        put('uFogDistance',[0])
        put('uSolidCut',[[0,0,1-.8*ease((f-55)/43),1]])
        uniforms['uFacePrint']={'kind':'uniform1i','args':[15]}
        uniforms['uPrintWeight']={'kind':'uniform1f','args':[1-ease((f-6)/49)]}
        row['camera']=dict(state=dict(chart=0,q=q.tolist()),U=[1,0,0,0],
                           E=[[0,*right],[0,*up],[0,*fw]],coordinateTime=epoch,properTime=epoch,mode='static')
        obj = next(t for t in row['textures'] if t['unit']==0)
        obj['file']=f'obj-{f:03}.bin'
        (obj0+k*(obj1-obj0)).astype('float32').tofile(cap/obj['file'])
        if f != first_frame: row['textures']=[obj]
        rows.append(row)
    config['uniforms']=rows[0]['uniforms']
    write(cap/'frames.json',rows)
    write(cap/'render.json',config)

if __name__=='__main__':
    make_capture()
