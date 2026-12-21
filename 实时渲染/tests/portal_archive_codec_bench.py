"""Portable block codecs and CPU-only tests for dynamic metric archives.

No files are written. Raw zstd calls accept byte strings. pack and unpack
store their own method/shape metadata and check CRCs. No external dictionary.
"""
import argparse
import ctypes as ct
import ctypes.util
import math
import struct
import time
import zlib

import numpy as np


def _load_zstd():
    size, ptr = ct.c_size_t, ct.c_void_p
    signatures = {
        'compressBound': (size, size),
        'compress': (size, ptr, size, ptr, size, ct.c_int),
        'decompress': (size, ptr, size, ptr, size),
        'isError': (ct.c_uint, size),
        'getErrorName': (ct.c_char_p, size),
        'versionString': (ct.c_char_p,)
    }
    for name in ('zstd', 'libzstd'):
        path = ctypes.util.find_library(name)
        if not path:
            continue
        try:
            lib = ct.CDLL(path)
            for key, sig in signatures.items():
                fn = getattr(lib, 'ZSTD_' + key)
                fn.restype, fn.argtypes = sig[0], list(sig[1:])
            return lib
        except (OSError, AttributeError):
            continue
    return None


_Z = _load_zstd()
HAVE_ZSTD = _Z is not None
ZSTD_VERSION = _Z.ZSTD_versionString().decode('ascii') if HAVE_ZSTD else None


def _checked(n):
    if _Z.ZSTD_isError(n):
        raise ValueError(_Z.ZSTD_getErrorName(n).decode())
    return n


def zstd_compress(data, level=1):
    """Return one standard Zstd frame. No headers added."""
    if not HAVE_ZSTD:
        raise RuntimeError('libzstd not found')
    if not isinstance(data, bytes):
        data = bytes(data)
    n = _Z.ZSTD_compressBound(len(data))
    dst = ct.create_string_buffer(n)
    used = _checked(_Z.ZSTD_compress(dst, n, data, len(data), level))
    return dst[:used]


def zstd_decompress(data, length):
    """Decode one standard Zstd frame, validating the decoded byte count."""
    if not HAVE_ZSTD:
        raise RuntimeError('libzstd not found')
    if not isinstance(data, bytes):
        data = bytes(data)
    dst = ct.create_string_buffer(length)
    used = _checked(_Z.ZSTD_decompress(dst, length, data, len(data)))
    if used != length:
        raise ValueError('Decoded byte count mismatch')
    return dst.raw


# Codec header: magic, number of axes, predictor, compressor, word bytes,
# quantization exponent, CRC32(header except crc + shape + payload).
_HEADER = struct.Struct('<4sBBBBhI')
_NO_QUANT = 32000
_NAMES = ('raw', 'shuffle', 'xor', 't2', 't4', 't6', 'zero')
_BACKENDS = ('raw', 'zlib', 'zstd')


def _axis(a):
    # Shape [...,t,x,y,z]; use first dimension for simpler series.
    return max(a.ndim-4, 0)


def _shuffle(words):
    return words.reshape(-1).view(np.uint8).reshape(-1, words.itemsize).T.tobytes()


def _quantized(a, tol):
    """Exact powers of two prevent time-dependent floating predictor drift."""
    if tol is not None:
        if not math.isfinite(tol) or tol <= 0:
            raise ValueError('tol must be finite and positive')
        exponent = math.frexp(tol)[1]
        # Detect all-quiet blocks before doing any differencing.
        if np.isfinite(a).all():
            peak = max(-float(a.min()), float(a.max()))
            if peak <= tol:
                return None, exponent
            bits = math.frexp(peak)[1] - exponent
            if bits <= 52:
                q = np.rint(np.ldexp(a, -exponent))
                signed = '<i2' if bits <= 14 else '<i4' if bits <= 30 else '<i8'
                return q.astype(signed).view(signed.replace('i', 'u')), exponent
    # Includes signed zero, NaN payloads and infinities when quantization
    # cannot be used. No conversion through arithmetic in bit-exact mode.
    if not np.any(a.view('<u8')):
        return None, _NO_QUANT
    return a.view('<u8'), _NO_QUANT


def _prediction(words, predictor):
    if predictor == 'raw':
        return words.tobytes()
    if predictor == 'shuffle':
        return _shuffle(words)
    u = words.copy()
    x = np.moveaxis(u, _axis(u), 0)
    if predictor == 'xor':
        x[1:] ^= x[:-1]
    else:
        # Modular arithmetic is deliberate. Each pass keeps the first sample
        # and predicts from the preceding frame only inside this record.
        for _ in range(int(predictor[1:])):
            x[1:] -= x[:-1]
        sign = u >> (u.itemsize*8 - 1)
        u <<= 1
        u ^= -sign
    return _shuffle(u)


def _compress(data, backend):
    if backend == 'zstd':
        return zstd_compress(data)
    if backend == 'zlib':
        return zlib.compress(data, 1)
    return data


def pack(block, tol=None, predictor='auto', backend='auto'):
    """Encode a finite-size FP64 array, axes [...,t,x,y,z].

    tol=None is bitwise lossless. A positive tol bounds absolute error of
    finite input samples only, with fallback to bit-exact encoding for
    non-finite values or extreme dynamic range. Use independent records
    to give metric components and derivatives different error budgets.
    """
    if predictor != 'auto' and predictor not in _NAMES[:-1]:
        raise ValueError('invalid predictor')
    if backend == 'auto':
        backend = 'zstd' if HAVE_ZSTD else 'zlib'
    if backend not in _BACKENDS:
        raise ValueError('invalid compressor')
    a = np.ascontiguousarray(block, dtype='<f8')
    if a.ndim > 8 or a.size < 1 or a.nbytes > (1 << 30):
        raise ValueError('expected a nonempty block <= 1 GiB with at most 8 axes')
    u, exponent = _quantized(a, tol)
    size = 8 if u is None else u.itemsize
    if u is None:
        predictor, backend, payload = 'zero', 'raw', b''
    else:
        if predictor == 'auto':
            predictor = 'xor' if exponent == _NO_QUANT else 't4'
        raw = _prediction(u, predictor)
        payload = _compress(raw, backend)
        if len(payload) >= len(raw):
            backend, payload = 'raw', raw
    sizes = struct.pack('<' + 'I'*a.ndim, *a.shape)
    args = (b'PAR1', a.ndim, _NAMES.index(predictor), _BACKENDS.index(backend), size, exponent)
    crc = zlib.crc32(payload, zlib.crc32(sizes, zlib.crc32(_HEADER.pack(*args, 0))))
    return _HEADER.pack(*args, crc) + sizes + payload


def unpack(payload):
    """Read one self-contained record. Returns an FP64 array."""
    magic, ndim, method, algo, size, exp, crc = _HEADER.unpack_from(payload)
    if (magic != b'PAR1' or not 1 <= ndim <= 8 or method >= len(_NAMES) or
            algo >= len(_BACKENDS) or size not in (2,4,8) or
            (exp == _NO_QUANT and size != 8) or
            (exp != _NO_QUANT and not -1073 <= exp <= 1024)):
        raise ValueError('invalid header')
    hdr = _HEADER.pack(magic, ndim, method, algo, size, exp, 0)
    if crc != zlib.crc32(memoryview(payload)[_HEADER.size:], zlib.crc32(hdr)):
        raise ValueError('corrupted record')
    shape = struct.unpack_from('<' + 'I'*ndim, payload, _HEADER.size)
    count = math.prod(shape)
    if count < 1 or count > (1 << 27):
        raise ValueError('invalid shape')
    src = payload[_HEADER.size+4*ndim:]
    pred, backend = _NAMES[method], _BACKENDS[algo]
    if pred == 'zero':
        if src:
            raise ValueError('unexpected data')
        return np.zeros(shape, dtype='<f8')
    n = count*size
    if backend == 'zstd':
        src = zstd_decompress(src, n)
    elif backend == 'zlib':
        d = zlib.decompressobj()
        src = d.decompress(src, n+1)
        if not d.eof or d.unused_data:
            raise ValueError('unexpected zlib frame length')
    if len(src) != n:
        raise ValueError('unexpected data length')
    dtype = np.dtype('<u%d' % size)
    if pred == 'raw':
        u = np.frombuffer(src, dtype=dtype).reshape(shape).copy()
    else:
        u = np.frombuffer(src, dtype=np.uint8).reshape(size,-1).T.copy().view(dtype).reshape(shape)
    if pred == 'xor':
        np.bitwise_xor.accumulate(u, axis=_axis(u), out=u)
    elif pred.startswith('t'):
        sign = u & 1
        u >>= 1
        u ^= -sign
        for _ in range(int(pred[1:])):
            np.add.accumulate(u, axis=_axis(u), dtype=dtype, out=u)
    if exp == _NO_QUANT:
        return u.view('<f8')
    return np.ldexp(u.view('<i%d' % size).astype('<f8'), exp)


def check():
    rng = np.random.default_rng(20261218)
    cases = (rng.uniform(-1,1,size=(2,16,8,8,8)), rng.standard_normal((17,)),
             rng.integers(0,2**64,(3,5,2,4),dtype=np.uint64).view(np.float64),
             np.array([0., -0., np.inf, np.nan]), np.zeros((4,8,4,8)))
    for b in ('raw','zlib') + (('zstd',) if HAVE_ZSTD else ()):
        for p in _NAMES[:-1]:
            for a in cases:
                for tol in (None,1e-3,1e-8,1e-12,1e-20):
                    rec = pack(a, tol, p, b)
                    result = unpack(rec)
                    if tol is None or not np.isfinite(a).all():
                        assert a.tobytes()==result.tobytes()
                    else:
                        assert abs(a-result).max() <= tol
    for j in (0, 10, 15, -1):
        rec = bytearray(pack(cases[0]))
        rec[j] ^= 1
        try:
            unpack(rec)
        except ValueError:
            continue
        raise AssertionError('corruption undetected')
    print('Codec round trips, zero blocks, overflow fallback and CRC passed.')


def smooth_packet():
    # Dimensionless perturbation components with distinct angular phases.
    # A localized ripple has 5 frames per cycle and 1% of the main amplitude.
    i,t,x,y,z=np.ogrid[:10,:16,:8,:8,:8]
    for seed in range(10):
        p=seed*.7+i*.31
        a=1.e-4*(.55+.45*np.cos(p)**2)
        u=(2*np.pi/100)*t+x*.08-y*.05+z*.15+p
        v=(2*np.pi/5)*t-x*1.2+y*.67+z*.5+p
        w=np.exp(-((x-4)**2+(y-3)**2+(z-4)**2)/5.)
        yield a*(np.sin(u)+.01*w*np.cos(v)),1
        yield a*(.628*np.cos(u)-.126*w*np.sin(v)),100


def real_blocks(path, full, core=False):
    # Full mode includes every node and all 33 layers. Default uses one
    # complete 8-wide azimuthal stripe from the same source file.
    a = np.load(path, mmap_mode='r')
    if a.ndim!=5 or a.shape[1]!=20 or a.dtype!=np.float64:
        raise ValueError('expected [t,20,x,y,z] FP64')
    if core:
        a=a[:,:,24:40,16:32,:]
    if not full:
        a=a[...,24:32]
    nt,_,nx,ny,nz=a.shape
    for t in range(0,nt,16):
        for x in range(0,nx,8):
            for y in range(0,ny,8):
                for z in range(0,nz,8):
                    for i,factor in ((0,1),(10,100)):
                        tile=a[t:t+16,i:i+10,x:x+8,y:y+8,z:z+8]
                        yield np.ascontiguousarray(tile.swapaxes(0,1)),factor


def bench(factory, p, eps, backend):
    # Time encode/decode including transforms and CRC, excluding file IO,
    # tile assembly, validation, interpolation and device transfers.
    raw=used=quiet=n=0
    enc=dec=0.
    err=[0.,0.]
    for a,factor in factory():
        tol=eps*factor if eps else None
        t0=time.perf_counter()
        rec=pack(a,tol,p,backend)
        t1=time.perf_counter()
        v=unpack(rec)
        t2=time.perf_counter()
        enc+=t1-t0
        dec+=t2-t1
        raw+=a.nbytes
        used+=len(rec)
        n+=1
        if _NAMES[rec[5]]=='zero':
            quiet+=a.nbytes
        if not eps:
            assert a.tobytes()==v.tobytes()
        else:
            j=int(factor!=1)
            err[j]=max(err[j],float(np.abs(a-v).max()))
            assert err[j]<=tol
    print('%-5s %-7s %9s %6d %6d %10d %5.1f%% %7.2fx %7.2f %7.1f %7.1f %.4g %.4g' %
          (backend,p,eps or 'bitwise',n,raw/1e6,used,100*quiet/raw,raw/used,
           160*used/raw,raw/enc/1e6,raw/dec/1e6,*err),flush=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',help='Optional real source.npy from short-run local benchmark')
    parser.add_argument('--full',action='store_true',help='Use every azimuthal stripe')
    parser.add_argument('--core',action='store_true',help='Extract active central 16x16 spatial section')
    parser.add_argument('--quick',action='store_true')
    args=parser.parse_args()
    check()
    print('NumPy',np.__version__,'zlib',zlib.ZLIB_RUNTIME_VERSION,'Zstd',ZSTD_VERSION)
    factory=(lambda:real_blocks(args.source,args.full,args.core)) if args.source else smooth_packet
    print('Input:',args.source or 'synthetic','core',args.core,'all stripes',args.full)
    print('g_tau tolerance = 100 * g tolerance. Throughput = original MB/s')
    print('lib   pred        g_tol  tiles raw_MB     stored_B quiet    ratio B/point/s enc     dec    max_g   max_g_tau')
    backend='zstd' if HAVE_ZSTD else 'zlib'
    tests=[('raw',None),('xor',None),('t4',None),('t4',1.e-10)]
    if not args.quick:
        tests.extend([('shuffle',None),('t2',1.e-10),('t6',1.e-10),('t4',1.e-8),('t4',1.e-12)])
    for p,tol in tests:
        bench(factory,p,tol,backend)
    if HAVE_ZSTD and not args.quick:
        bench(factory,'t4',1.e-10,'zlib')


if __name__=='__main__':
    main()
