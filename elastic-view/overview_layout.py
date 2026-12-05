"""Rigidly reposition the circular mouth and its incoming material world tube.

The intrinsic elastic solution and throat metric are unchanged.  External
chart 1 is conjugated by x_new = diag(-1,1,-1) x_old + (-1,0,0).
Queries are transformed back before using the original material BVH.
"""
import re


def wrap(source, name, wrapper):
    match = re.search(r'\b(?:PM|vec4|bool) ' + name + r'\(', source)
    assert match, name
    start = source.index('{', match.start())
    depth = 1
    end = start + 1
    while depth:
        depth += (source[end] == '{') - (source[end] == '}')
        end += 1
    old = source[match.start():end].replace(name + '(', 'overviewOriginal_' + name + '(', 1)
    return source[:match.start()] + old + '\n' + wrapper + '\n' + source[end:]


def reposition_shader(source):
    helper = '''
vec3 ovVector(vec3 x){return x*vec3(-1.,1.,-1.);}
vec3 ovPoint(vec3 x){return ovVector(x)+vec3(-1.,0.,0.);}
vec3 ovInverse(vec3 x){return ovVector(x-vec3(-1.,0.,0.));}
PM ovFrame(PM P){
 P.z.yzw=ovPoint(P.z.yzw);
 // Rotate the complete tetrad by one matrix operation. A loop of partial
 // writes into a matrix inside a returned struct is miscompiled by the local
 // OpenGL driver: F[0] changes but a spatial column can remain unrotated.
 // Keeping the Lorentz-frame transform explicit also makes its invariant
 // (R*F)^T eta (R*F) = eta directly testable on the GPU.
 P.F=mat4(1.,0.,0.,0., 0.,-1.,0.,0., 0.,0.,1.,0., 0.,0.,0.,-1.)*P.F;
 return P;
}
'''
    at = source.index('PM pmAt(')
    source = source[:at] + helper + source[at:]
    source = wrap(source, 'pmAt', 'PM pmAt(int m,float t){PM P=overviewOriginal_pmAt(m,t);return m==1?ovFrame(P):P;}')
    source = wrap(source, 'pmLocate', 'vec4 pmLocate(int m,vec4 X,out PM P){if(m==1)X.yzw=ovInverse(X.yzw);vec4 q=overviewOriginal_pmLocate(m,X,P);if(m==1)P=ovFrame(P);return q;}')
    source = wrap(source, 'pmMarkerTube', 'bool pmMarkerTube(int row,int m,vec4 X,vec4 K,float cutoff,out float lo,out float hi){if(m==1){X.yzw=ovInverse(X.yzw);K.yzw=ovVector(K.yzw);}return overviewOriginal_pmMarkerTube(row,m,X,K,cutoff,lo,hi);}')
    for name in ('pmTube', 'pmMouthTube'):
        # New result-specialized shaders remove the unused generic tube.
        if not re.search(r'\bbool '+name+r'\(',source):
            assert name=='pmTube'
            continue
        source = wrap(source, name, f'bool {name}(int m,vec4 X,vec4 K,float cutoff,out float lo,out float hi){{if(m==1){{X.yzw=ovInverse(X.yzw);K.yzw=ovVector(K.yzw);}}return overviewOriginal_{name}(m,X,K,cutoff,lo,hi);}}')
    old = 'ivec3 cached;int cache=esCachePick(X,K,best,cached);if(cache==1)return;'
    assert source.count(old) == 1
    source = source.replace(old, 'vec4 ovX=X,ovK=K;ivec3 cached=ivec3(0);int cache=0;')
    old = 'while(cache==2||chart<=last){'
    assert source.count(old) == 1
    source = source.replace(old, old + 'X=ovX;K=ovK;if(chart==1){X.xyz=ovInverse(X.xyz);K.xyz=ovVector(K.xyz);}')
    old = 'if(solidNearest)esFinish(vec4(ro,(uSolidTime.z+rayTime*uInvC)/uSolidTime.y),vec4(rd,rayDT*uInvC/uSolidTime.y),best);'
    assert source.count(old) == 1
    source = source.replace(old, '''if(solidNearest){
      if(solidChart==1){ro=ovInverse(ro);rd=ovVector(rd);}
      esFinish(vec4(ro,(uSolidTime.z+rayTime*uInvC)/uSolidTime.y),vec4(rd,rayDT*uInvC/uSolidTime.y),best);
      if(solidChart==1){solidNormal=ovVector(solidNormal);solidU.yzw=ovVector(solidU.yzw);}
    }''')
    return source


if __name__ == '__main__':
    import pathlib, numpy as np
    root = pathlib.Path(__file__).resolve().parent
    source = reposition_shader((root/'shaders/solid.frag').read_text(encoding='utf8'))
    (root/'shaders/overview.frag').write_text(source, encoding='utf8')
    r = np.diag([-1., 1., -1.]); t = np.array([-1.,0.,0.])
    rng = np.random.default_rng(4712)
    x = rng.normal(size=(10000,3)); k = rng.normal(size=(10000,3))
    assert np.max(np.abs(((x@r+t)-t)@r-x)) < 1e-14
    assert np.max(np.abs(np.sum(k*k,axis=1)-np.sum((k@r)**2,axis=1))) < 1e-14
    assert np.linalg.det(r) == 1
    print('Rigid layout: round trip, handedness and Minkowski norms preserved.')
