"""Single-pass publication of immutable archive files in a trusted directory.

An exclusive sibling .part owns the reservation until publication. Only file
data is fsynced. Atomic visibility does not guarantee durability of the new
directory entry after a power failure. A killed process may leave a .part,
which callers must investigate before reusing that name.
"""
from contextlib import contextmanager
import errno
import io
import operator
import os
from pathlib import Path


_BLOCK = 8 * 1024 ** 2


if os.name == 'nt':
    import ctypes as ct
    from ctypes import wintypes as wt
    import msvcrt

    # FILE_ALLOCATION_INFO contains just one signed LARGE_INTEGER.
    # https://learn.microsoft.com/windows/win32/api/winbase/ns-winbase-file_allocation_info
    _set_info = ct.WinDLL('kernel32', use_last_error=True).SetFileInformationByHandle
    _set_info.argtypes = (wt.HANDLE, ct.c_int, wt.LPVOID, wt.DWORD)
    _set_info.restype = wt.BOOL


def _reserve(fd, size):
    """Reserve storage if supported. Preserve disk-full, quota and I/O errors.

    FileAllocationInfo allocates space without setting valid data length or
    requiring volume-management privileges. An unsupported or forbidden
    reservation leaves an ordinary sequential writer. No zero-fill pass.
    """
    if not size:
        return False
    if os.name == 'nt':
        n = ct.c_longlong(size)
        if _set_info(msvcrt.get_osfhandle(fd), 5, ct.byref(n), ct.sizeof(n)):
            return True
        code = ct.get_last_error()
        # INVALID_FUNCTION, ACCESS_DENIED, NOT_SUPPORTED, INVALID_PARAMETER,
        # CALL_NOT_IMPLEMENTED, PRIVILEGE_NOT_HELD.
        if code not in (1, 5, 50, 87, 120, 1314):
            raise ct.WinError(code)
    elif hasattr(os, 'posix_fallocate'):
        try:
            os.posix_fallocate(fd, 0, size)
            return True
        except OSError as exc:
            if exc.errno not in (errno.ENOSYS, errno.EOPNOTSUPP, errno.EINVAL,
                                 errno.EPERM, errno.EACCES):
                raise
    return False


def _write_all(raw, data):
    """data is a one-dimensional byte view. FileIO can return a short write."""
    while data:
        n = raw.write(data)
        if not n:
            raise OSError(errno.EIO, 'no progress writing archive')
        data = data[n:]


class _Sink:
    """Coalesce small chunks and pass large contiguous views straight through."""
    def __init__(self, raw, limit):
        self.raw = raw
        self.limit = limit
        self.count = 0
        self.buf = None
        self.used = 0

    def flush(self):
        if self.used:
            _write_all(self.raw, self.buf[:self.used])
            self.used = 0

    def _append(self, data):
        if len(data) >= _BLOCK:
            self.flush()
            _write_all(self.raw, data)
            return
        if self.buf is None:
            self.buf = memoryview(bytearray(min(self.limit, _BLOCK)))
        pos = 0
        while pos < len(data):
            n = min(len(data) - pos, len(self.buf) - self.used)
            self.buf[self.used:self.used+n] = data[pos:pos+n]
            pos += n
            self.used += n
            if self.used == len(self.buf):
                self.flush()

    def write(self, data):
        with memoryview(data) as view:
            n = view.nbytes
            if self.count + n > self.limit:
                raise ValueError('archive exceeds declared size')
            if n and view.c_contiguous:
                self._append(view.cast('B'))
            elif n:
                # Preserve bytes(view) order, including a reversed or strided
                # memoryview, without materializing the whole input.
                import numpy as np
                with np.nditer(np.asarray(view), flags=['external_loop', 'buffered'],
                               order='C', buffersize=max(1, _BLOCK // view.itemsize)) as it:
                    for span in it:
                        self._append(memoryview(span.tobytes()))
            self.count += n
            return n


class _ZipStream:
    """No seek. ZIP64 puts data descriptors after the entries."""
    def __init__(self, out):
        self.out = out

    def read(self, *args):
        # Older NumPy detects file-like objects via hasattr(..., 'read').
        raise io.UnsupportedOperation('write only')

    def flush(self):
        pass  # The outer transaction drains the buffer and syncs once.

    def write(self, data):
        # On a failed member, ZipFile may still write a descriptor from
        # __exit__ or an index from __del__. Preserve the original exception.
        if self.out is None:
            return len(data)
        try:
            return self.out.write(data)
        except BaseException:
            self.out = None
            raise


def _install(part, path):
    if os.name == 'nt':
        # Windows rename fails if path appeared after the initial check.
        os.rename(part, path)
    else:
        # Atomic create-if-absent. Fail closed on filesystems without links.
        os.link(part, path)
        os.unlink(part)


@contextmanager
def _staged(path, limit, exact):
    path = Path(path)
    if not path.is_absolute():
        raise ValueError('absolute archive path required')
    limit = operator.index(limit)
    if not 0 <= limit < 2 ** 63:
        raise ValueError('invalid archive size')
    if os.path.lexists(path):
        raise FileExistsError(errno.EEXIST, 'archive already exists', str(path))
    part = path.with_name(path.name + '.part')
    raw = part.open('xb', buffering=0)
    try:
        with raw:
            fd = raw.fileno()
            _reserve(fd, limit)
            out = _Sink(raw, limit)
            yield out
            if exact and out.count != limit:
                raise ValueError('archive shorter than declared size')
            out.flush()
            # posix_fallocate extends EOF. Never include the unused portion
            # of a checkpoint reservation in the published ZIP.
            if out.count < limit and os.fstat(fd).st_size > out.count:
                raw.truncate(out.count)
            raw.flush()
            os.fsync(fd)
        _install(part, path)
    except BaseException:
        part.unlink(missing_ok=True)
        raise


def publish(path, size, chunks):
    """Write exactly size bytes in one pass. A chunk may be reused after yield."""
    with _staged(path, size, exact=True) as out:
        for chunk in chunks:
            out.write(chunk)
            del chunk  # Release the caller's view before requesting another.
    return out.count


def publish_checkpoint(path, bound, state):
    """Publish an uncompressed NPZ, including the caller's checkpoint metadata.

    bound includes ZIP64 headers, the 24-byte descriptor per array and index.
    NumPy writes array contents in bounded batches even for strided arrays.
    """
    import numpy as np
    if 'allow_pickle' in state or 'file' in state:
        raise ValueError('reserved np.savez keyword in checkpoint')
    if any(np.asanyarray(a).dtype.hasobject for a in state.values()):
        raise ValueError('object arrays not permitted in checkpoint')
    with _staged(path, bound, exact=False) as out:
        stream = _ZipStream(out)
        try:
            np.savez(stream, **state)
        finally:
            stream.out = None
    return out.count
