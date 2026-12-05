"""Check display component membership, sphere crossings and both zero palettes."""
import json
from pathlib import Path
import numpy as np
from export import atlas_records,hierarchy
from fragments import fragments,centers,sphere_records
from software_vulkan import context,program,target,draw
from test_shader import bind_packet,uniform

def main():
    tets=np.array([[0,1,2,3],[3,4,5,6],[7,8,9,10],[10,11,12,13],[13,14,15,16]])
    masses=np.arange(1,19,dtype=float)
    small,ids,group,count,w,free=fragments(tets,np.ones(len(tets),bool),masses,1)
    assert sorted(count)==[1,7] and free==1 and not small[7:17].any()
    q=np.arange(18*4).reshape(18,4)
    assert np.allclose(centers(q,ids,group,w)[count==7][0],np.average(q[:7],axis=0,weights=masses[:7]))
    g=dict(R=2.,a=.09,h=.18/np.pi);q=np.array([[3.,0,0,g['h']]])
    parts=sphere_records(q,q+np.array([[.04,0,0,0]]),np.array([.125]),g,0.,1.,[[-6,0,0],[0,0,0]],atlas_records)
    pos,labels,attr,fields,charts=parts[0];assert len(parts)==len(pos)==1
    tree,order,roots=hierarchy(pos,charts)
    arrays=dict(position=pos,labels=labels,material=attr,fields=fields,tree=tree)
    renderer=context(True);here=Path(__file__).resolve().parent
    html=(here.parent/'portal_realtime_v3_3.html').read_text(encoding='utf8')
    source=html.split('<script id="atlasFragmentShader"',1)[1].split('>',1)[1].split('</script>',1)[0]
    main_shader="""uniform vec3 probe;void main(){rayPair=0;matCurve=false;float best=FAR;
    rmQuery(0,probe,vec3(1,0,0),0.,-1.,best);outColor=vec4(solidColor,solidNearest?best:-1.);}"""
    p=program(source[:source.rindex('void main(){')]+main_shader);target(1,1)
    bind_packet(p,arrays,roots,.5,0,1,g)
    for mode in (0,1,2):
        uniform(p,'uSolidColor',[mode],'i');uniform(p,'probe',[-4,0,0])
        color=draw(1,1)[0,0]
        assert abs(color[3]-.855)<2e-5 and np.allclose(color[:3],([0,0,.5] if mode else [1,.48,.12]),atol=1e-6),color
    for y,expected in [(.124,.98-np.sqrt(.125**2-.124**2)),(.126,-1)]:
        uniform(p,'probe',[-4,y,0]);assert abs(draw(1,1)[0,0,3]-expected)<2e-5
    print(renderer,'component, mass center, moving sphere silhouette, zero stress and strain passed')
if __name__=='__main__':main()
