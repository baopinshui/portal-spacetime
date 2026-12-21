"""Lossless two-checkpoint capsule for the old fixed-step CUDA rim sample.

Use offline-rim/.venv/Scripts/python.exe. Run --pack once from the raw source,
then invoke without flags in a fresh process for verification without source.npy.
Use --materialize to restore a missing source.npy after all 33 hashes match.
"""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import tempfile

import numpy as np

TESTS=Path(__file__).resolve().parent
FOLDER=TESTS/'archive_trial'
CHECKPOINTS=(0,16)


def digest(path):
    h=sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda:stream.read(1<<20),b''):
            h.update(chunk)
    return h.hexdigest()


def environment():
    from portal_nr_3d import cp
    dev=cp.cuda.runtime.getDeviceProperties(0)
    try:
        driver=subprocess.check_output(
            ['nvidia-smi','--query-gpu=driver_version','--format=csv,noheader'],
            text=True,timeout=10).strip()
    except (OSError,subprocess.SubprocessError):
        driver=None
    return dict(platform=platform.platform(),python=platform.python_version(),
                numpy=np.__version__,cupy=cp.__version__,gpu=dev['name'].decode(),
                compute_capability=cp.cuda.Device(0).compute_capability,
                nvidia_driver=driver,cuda_driver_api=cp.cuda.runtime.driverGetVersion(),
                cuda_runtime=cp.cuda.runtime.runtimeGetVersion())


def pack(root):
    out=root/'replay.npz'
    index=root/'replay.json'
    if out.exists() or index.exists():
        raise FileExistsError('Separate replay capsule already present')
    meta=json.loads((root/'source.json').read_text(encoding='utf-8'))
    src=root/'source.npy'
    A=np.load(src,mmap_mode='r',allow_pickle=False)
    if A.shape!=(33,20,65,49,64) or A.dtype.str!='<f8' or not A.flags.c_contiguous:
        raise ValueError('Expected the legacy 32-step FP64 rim sample')
    if A.shape!=tuple(meta['shape']) or meta['spacing'][0]!=.15/32:
        raise ValueError('Metadata mismatch')
    run=environment()
    hashes=[sha256(a).hexdigest() for a in A]
    # A transposed byte view groups equal exponent bytes without any rounding.
    states={f'step{i}':A[i].view('u1').reshape(-1,8).T.copy() for i in CHECKPOINTS}
    with out.open('xb') as f:
        np.savez_compressed(f,**states)
    files=['tests/portal_archive_source.py','tests/portal_nr_3d.py',
           'tests/portal_nr_local.py','offline-rim/backend.py']
    manifest=dict(format='legacy-cuda-rim-replay-v1',source=meta,
        source_origin='tests/portal_archive_source.py, offline-rim/.venv/Scripts/python.exe',
        environment_at_pack=run,
        environment_note='Same machine and Python environment as generation; versions queried at packing.',
        implementation_sha256_at_pack={name:digest(TESTS.parent/name) for name in files},
        step_layout='All 20 FP64 fields after a completed RK step, or the initial state at step 0.',
        codec='np.savez_compressed, uint8[8,n] byte planes, C order',
        checkpoints=CHECKPOINTS,checkpoint_file=out.name,checkpoint_bytes=out.stat().st_size,
        checkpoint_sha256=digest(out),raw_bytes=src.stat().st_size,raw_npy_sha256=digest(src),
        hash_layout='SHA256 over C-order little-endian float64 bytes of each complete frame, excluding NPY header',
        frames=[dict(step=i,tau=i*meta['spacing'][0],sha256=h) for i,h in enumerate(hashes)])
    with index.open('x',encoding='utf-8') as f:
        json.dump(manifest,f,indent=2)
    print('Packed',out.stat().st_size,'bytes +',index.stat().st_size,'manifest bytes')
    print('Recorded',len(hashes),'frame hashes and source.npy SHA256',manifest['raw_npy_sha256'])


def check(frame,i,manifest):
    entry=manifest['frames'][i]
    if entry['step']!=i or sha256(frame).hexdigest()!=entry['sha256']:
        raise ValueError(f'FP64 mismatch at step {i}. Inspect environment_at_pack in replay.json')


def verify(root,output=None):
    from portal_archive_source import advance
    manifest=json.loads((root/'replay.json').read_text(encoding='utf-8'))
    meta=manifest['source']
    shape=tuple(meta['shape'])
    checkpoint=root/'replay.npz'
    if (shape!=(33,20,65,49,64) or tuple(manifest['checkpoints'])!=CHECKPOINTS or
            digest(checkpoint)!=manifest['checkpoint_sha256']):
        raise ValueError('Invalid legacy sample or checkpoint checksum')
    if output is not None:
        output.mkdir(parents=True,exist_ok=True)
        dest=output/'source.npy'
        info=output/'source.json'
        if dest.exists():
            raise FileExistsError(f'Will not replace {dest}. Omit --materialize to verify only.')
        if info.exists() and json.loads(info.read_text(encoding='utf-8'))!=meta:
            raise ValueError('Existing source.json differs from replay metadata')
    with np.load(checkpoint,allow_pickle=False) as blobs:
        def load(i):
            frame=blobs[f'step{i}'].T.copy().view('<f8').reshape(shape[1:])
            check(frame,i,manifest)
            return frame
        def run(start,stream=None):
            first=load(start)
            def emit(i,a):
                check(a,i,manifest)
                if stream is not None:
                    stream.write(memoryview(a).cast('B'))
            emit(start,first)
            for i,a in enumerate(advance(first,meta['spacing'][0],shape[0]-start-1),start+1):
                emit(i,a)
            print(f'From step {start}: matched {shape[0]-start}/{shape[0]-start} checkpoint and frame hashes')
        run(16)
        if output is None:
            run(0)
        else:
            # Publish only a verified file. The temporary directory only holds the new copy.
            with tempfile.TemporaryDirectory(dir=output,prefix='replay-test-') as td:
                temp=Path(td)/'source.npy'
                with temp.open('xb') as f:
                    np.lib.format.write_array_header_1_0(f,dict(descr='<f8',fortran_order=False,shape=shape))
                    run(0,f)
                if digest(temp)!=manifest['raw_npy_sha256']:
                    raise ValueError('Reconstructed NPY file hash mismatch')
                if not info.exists():
                    with info.open('x',encoding='utf-8') as f:
                        json.dump(meta,f,indent=2)
                temp.rename(dest)
                print(dest,'file SHA256 matched',manifest['raw_npy_sha256'])


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group()
    mode.add_argument('--pack',action='store_true',help='build from source.npy and source.json')
    mode.add_argument('--materialize',action='store_true',help='write verified raw frames and metadata if absent')
    parser.add_argument('--folder',type=Path,default=FOLDER,help='capsule directory')
    parser.add_argument('--out-folder',type=Path,help='optional output directory for --materialize')
    args=parser.parse_args()
    if args.out_folder and not args.materialize:
        parser.error('--out-folder requires --materialize')
    if args.pack:
        pack(args.folder)
    else:
        verify(args.folder,(args.out_folder or args.folder) if args.materialize else None)
