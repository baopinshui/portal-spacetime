"""Lossless completed-step checkpoint for the two-mouth laboratory patch.

t is the actual lab ct offset from first contact, in metres. It may be
negative. Never reconstruct it from step or a nominal step size. Each NPZ
owns its UTF-8 manifest and face predictor. Thermal histories include
both first-layer streams and the dissipation rate. Never infer heat
from a cold history. The on-disk format and the arrays determine
compatibility, independently of the source tree.
"""
import json
import math
import os
from pathlib import Path
import tempfile
from zipfile import BadZipFile

import numpy as np

if __package__:
    from .impact_mesh import Mesh,Pair
else:
    from impact_mesh import Mesh,Pair


_FORMAT='portal-impact-v1'
_NAMES=('u','ut','displacement','momentum')


def _names(config):
    if not isinstance(config,dict) or any(not isinstance(config.get(k,False),bool)
                                           for k in ('conservative','compatible','commuting','bonds','mixed','analytic','thermal')):
        raise ValueError('expected boolean impact flags')
    fields=_NAMES
    if config.get('conservative'):
        fields+=('density',)
    if config.get('compatible'):
        if not config.get('conservative'):
            raise ValueError('compatible flux requires conservative momentum')
        fields+=('integrated_stress',)
    if config.get('mixed'):fields+=('slip','relative_momentum')
    if config.get('thermal'):
        if not all(config.get(k) for k in ('compatible','commuting','bonds','mixed')):
            raise ValueError('thermal history requires the full dynamical surface state')
        rate=config.get('heat_rate')
        if (type(rate) not in (int,float) or rate<0. or not math.isfinite(rate)):
            raise ValueError('invalid or missing heat_rate')
        length=config.get('heat_length')
        if length is not None and (type(length) not in (int,float) or length<=0. or not math.isfinite(length)):
            raise ValueError('invalid heat length')
        if length is not None and config.get('heat_stencil')!='partial_edge':
            raise ValueError('unknown fixed-length quadrature for saved material')
        fields+=('heat','face_heat')
    return fields+('face',)


def _plain(x):
    if isinstance(x,np.generic):
        return x.item()
    if isinstance(x,np.ndarray):
        return x.tolist()
    raise TypeError(f'configuration is not JSON serializable: {type(x).__name__}')


def pair_from(config):
    if config.get('chart')=='throat':
        if __package__:from .impact_throat import Throat
        else:from impact_throat import Throat
        if not config['mesh'].get('tangent'):raise ValueError('throat mesh is missing tangent')
        return Throat(**config['pair'])
    if 'chart' in config or config['mesh'].get('tangent'):
        raise ValueError('inconsistent chart and mesh')
    return Pair(**config['pair'])


def _layout(config):
    try:
        pair_from(config)
        mesh=Mesh(**config['mesh'])
        shape=tuple(config['shape'])
        origin=np.asarray(config['origin'])
    except (TypeError,KeyError) as exc:
        raise ValueError('invalid impact configuration') from exc
    if (len(shape)!=3 or any(type(n) is not int or n<3 for n in shape)
            or origin.shape!=(3,) or origin.dtype.kind not in 'fiu'
            or not np.isfinite(origin).all()
            or any(type(n) is not int for n in mesh.shape)):
        raise ValueError('invalid impact grid')
    fields=(shape+(4,4),)*2+(mesh.shape+(3,),)*2
    if config.get('conservative'):
        fields+=(shape+(4,),)
    if config.get('compatible'):
        fields+=(shape+(3,),)
    if mesh.normal_inertia and not config.get('mixed'):
        raise ValueError('missing canonical face coordinates')
    if config.get('mixed'):fields+=(mesh.surface+((3 if mesh.normal_inertia else 2),),)*2
    if config.get('thermal'):
        if not mesh.normal_inertia:raise ValueError('thermal history requires normal inertia')
        fields+=(mesh.shape,mesh.surface)
    return fields+(mesh.surface+(3,),)


def _validate(config,t,step,state,face):
    if (isinstance(step,(bool,np.bool_)) or not isinstance(step,(int,np.integer))
            or step<0):
        raise ValueError('invalid completed step number')
    if (isinstance(t,(bool,np.bool_)) or not isinstance(t,(float,int,np.floating,np.integer))
            or not math.isfinite(t)):
        raise ValueError('invalid lab time')
    names=_names(config)
    if not isinstance(state,tuple) or len(state)!=len(names)-1:
        raise ValueError(f'expected state fields {names[:-1]}')
    arrays=dict(zip(names,(*state,face)))
    fields={}
    for (name,a),shape in zip(arrays.items(),_layout(config)):
        if not isinstance(a,np.ndarray) or a.shape!=shape or a.dtype!=np.float64:
            raise ValueError(f'{name} requires float64 shape {shape}')
        if not np.isfinite(a).all():
            raise ValueError(f'{name} contains nonfinite values')
        if name in ('heat','face_heat') and np.any(a<0.):
            raise ValueError(f'{name} contains negative internal energy')
        fields[name]={'shape':list(a.shape),'dtype':a.dtype.str}
    return arrays,fields


def _json(obj):
    return json.dumps(obj,ensure_ascii=False,allow_nan=False,separators=(',',':'),default=_plain)


def save(path,config,t,step,state,face):
    """Publish one NPZ by replacing the destination after a successful fsync."""
    config=json.loads(_json(config))
    arrays,fields=_validate(config,t,step,state,face)
    meta=dict(format=_FORMAT,config=config,t=float(t),step=int(step),arrays=fields)
    manifest=np.frombuffer(_json(meta).encode('utf8'),dtype=np.uint8)
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    stream=tempfile.NamedTemporaryFile(mode='wb',dir=path.parent,prefix='.'+path.name+'.',
                                       suffix='.part',delete=False)
    staged=Path(stream.name)
    try:
        with stream:
            writer=np.savez_compressed if config['mesh'].get('normal_inertia') else np.savez
            writer(stream,manifest=manifest,**arrays)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(staged,path)
    finally:
        staged.unlink(missing_ok=True)


def load(path):
    """Restore config, physical clock, completed step, state tuple and face."""
    try:
        with np.load(path,allow_pickle=False) as data:
            block=data['manifest']
            if block.ndim!=1 or block.dtype!=np.uint8:
                raise ValueError('invalid checkpoint manifest')
            m=json.loads(block.tobytes().decode('utf8'))
            if not isinstance(m,dict) or m.get('format')!=_FORMAT:
                raise ValueError('unknown impact checkpoint format')
            names=_names(m['config'])
            if sorted(data.files)!=sorted(['manifest',*names]):
                raise ValueError('checkpoint members differ from manifest')
            _json(m['config'])  # reject nonfinite JSON even in extra parameters
            state=tuple(data[name] for name in names[:-1])
            face=data['face']
            restored=(m['config'],m['t'],m['step'],state,face)
            _,fields=_validate(*restored)
            if fields!=m['arrays']:
                raise ValueError('checkpoint shapes or dtypes differ from manifest')
            return restored
    except (BadZipFile,EOFError,KeyError,TypeError) as exc:
        raise ValueError('invalid or incomplete impact checkpoint') from exc
