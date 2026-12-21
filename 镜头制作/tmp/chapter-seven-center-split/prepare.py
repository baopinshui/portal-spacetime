from pathlib import Path
import json, os, sys
import numpy as np

work=Path(__file__).resolve().parent
engine=work.parents[1]/'elastic-view'
layout=json.loads((engine/'newmetric-00_rel_center_overview/render.json').read_text())['incomingIsometry']
rot=np.array(layout['rotation'])
offset=np.array(layout['translation'])

def unit(x):return x/np.linalg.norm(x)

def capture(side):
    incoming=side=='entry'
    src=engine/('newmetric-rel_'+side)
    dest=work/('view_'+side)
    dest.mkdir(exist_ok=True)
    config=json.loads((src/'render.json').read_text())
    frames=json.loads((src/'frames.json').read_text())
    # Both paths begin with the unswept cube. Account for the light travel
    # from the event to the two observers as in the original paired shot.
    diagnostics=work.parents[1]/'rebuild-11/highres/production/rel_center/diagnostics.json'
    free_flight=min(json.loads(diagnostics.read_text()),key=lambda d:abs(d['t']-5.0))
    # In the A exterior the solver's longitudinal coordinate points opposite
    # world Z. The transverse shift of the actual outgoing centre is included.
    centre=np.array(free_flight['center'])*[1,1,-1]+[config['geometry']['exitX'],0,0]
    flight=unit(np.array(free_flight['center_velocity'])*[1,1,-1])
    left_eye=centre+flight*((5.85-centre[2])/flight[2])
    delay=(np.linalg.norm(left_eye-[-10,0,0])-np.linalg.norm(np.array([-10,1.10,6])-[-10,0,0]))
    begin=150 if incoming else 150+round(60*delay)
    rows=frames[begin:begin+360]
    first_throat=next((i for i,r in enumerate(rows) if r['camera']['state']['chart']!=0),None)
    config['incomingIsometry']=layout
    assets={v['file'] for v in config['textures']+config['cutTextures']}
    for i,r in enumerate(rows):
        u=r['uniforms'];cam=r['camera']
        q=np.array(cam['state']['q']);U=np.array(cam['U'],dtype=float);E=np.array(cam['E'],dtype=float)
        rest=np.array(u['uCamRest']['args'][1]).reshape(3,3)
        if incoming:
            # Conjugate the B exterior only. The throat retains the solver's
            # material coordinates and the A exterior its original tetrad.
            if i<first_throat:
                q=rot*q+offset;U[1:]*=rot;E[:,1:]*=rot;rest*=rot
            pitch=np.deg2rad(11.)
            basis=np.array([[1,0,0],[0,np.cos(pitch),np.sin(pitch)],[0,-np.sin(pitch),np.cos(pitch)]])
            E=basis@E;rest=basis@rest
        else:
            q=left_eye
            forward=-flight
            right=unit(np.cross(forward,[0,1,0]))
            rest=np.stack([right,np.cross(right,forward),forward])
            E=np.column_stack([np.zeros(3),rest])
            cam['mode']='static'
        cam['state']['q']=q.tolist();cam['U']=U.tolist();cam['E']=E.tolist()
        for key,x in zip(('uCamQ','uCamU','uCamRight','uCamUp','uCamForward'),(q,U,*E)):u[key]['args']=[x.tolist()]
        u['uCamRest']['args']=[False,rest.flatten().tolist()]
        u['uTanHalfFov']['args']=[np.tan(np.deg2rad(111 if incoming else 101)/2)]
        u['uFogDistance']['args']=[0]
        assets.update(t['file'] for t in r['textures'])
    rows[0]['textures']=[x for x in config['textures'] if x['unit']!=0]+rows[0]['textures']
    config['uniforms']=rows[0]['uniforms']
    for name in assets|{'solid.frag'}:
        if not (dest/name).exists():os.link(src/name,dest/name)
    for name,v in [('frames.json',rows),('render.json',config)]:
        (dest/name).write_text(json.dumps(v,separators=(',',':')),'utf8')
    print(side,begin,rows[0]['camera'], 'first throat',first_throat)

if __name__=='__main__':
    for side in sys.argv[1:] or ['entry','exit']:
        capture(side)
