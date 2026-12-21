"""CPU-only, local small-file tests. Run python -B -m unittest portal_nr.test_sequential_io."""
import errno
import gc
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

import numpy as np

if __package__:
    from . import sequential_io as seq
else:
    import sequential_io as seq


class Publication(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parent)
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / '测试.npz'
        self.part = self.path.with_name(self.path.name + '.part')

    def assert_clean(self):
        self.assertFalse(self.path.exists())
        self.assertFalse(self.part.exists())

    def test_one_pass(self):
        a = np.arange(30, dtype='>i4').reshape(5, 6)
        b = a[::-2, 1::2]
        expected = b'headerABCDEF' + a.tobytes() + b.tobytes()

        def produce():
            self.assertFalse(self.path.exists())
            self.assertTrue(self.part.is_file())
            yield b'header'
            yield b''
            block = bytearray(b'ABC')
            yield memoryview(block)
            block.clear()
            block.extend(b'DEF')
            yield memoryview(block)
            yield memoryview(a)
            yield memoryview(b)
            self.assertFalse(self.path.exists())

        with patch.object(os, 'fsync', wraps=os.fsync) as sync:
            self.assertEqual(seq.publish(self.path, len(expected), produce()), len(expected))
            sync.assert_called_once()
        self.assertEqual(self.path.read_bytes(), expected)
        self.assertFalse(self.part.exists())

    def test_empty_and_invalid(self):
        with self.assertRaises(ValueError):
            seq.publish(self.path.name, 0, [])
        for size, chunks in ((-1, []), (2**63, []), (1, []), (1, [b'aa'])):
            with self.assertRaises(ValueError):
                seq.publish(self.path, size, chunks)
            self.assert_clean()
        self.assertEqual(seq.publish(self.path, 0, [b'']), 0)
        self.assertEqual(self.path.read_bytes(), b'')

    def test_exclusive_names(self):
        for old in (self.path, self.part):
            old.write_bytes(b'existing')
            with self.assertRaises(FileExistsError):
                seq.publish(self.path, 2, [b'ab'])
            self.assertEqual(old.read_bytes(), b'existing')
            old.unlink()
            self.assert_clean()

        def raced():
            yield b'ab'
            self.path.write_bytes(b'other writer')

        with self.assertRaises(FileExistsError):
            seq.publish(self.path, 2, raced())
        self.assertEqual(self.path.read_bytes(), b'other writer')
        self.assertFalse(self.part.exists())

    def test_failure_cleanup(self):
        def interrupted():
            yield b'ab'
            raise KeyboardInterrupt

        with self.assertRaises(KeyboardInterrupt):
            seq.publish(self.path, 2, interrupted())
        self.assert_clean()
        for module, function in ((seq, '_reserve'), (seq, '_write_all'), (os, 'fsync')):
            with patch.object(module, function, side_effect=OSError(errno.ENOSPC, 'full')):
                with self.assertRaises(OSError) as caught:
                    seq.publish(self.path, 2, [b'ab'])
                self.assertEqual(caught.exception.errno, errno.ENOSPC)
                self.assert_clean()

    def test_coalescing_and_short_writes(self):
        calls = []

        class Writer:
            def write(self, data):
                calls.append((len(data), data.obj))
                return len(data)

        big = bytes(33)
        with patch.object(seq, '_BLOCK', 16):
            sink = seq._Sink(Writer(), 69)
            for _ in range(35):
                sink.write(b'x')
            sink.write(memoryview(big))
            sink.write(b'y')
            sink.flush()
        self.assertEqual([n for n, _ in calls], [16, 16, 3, 33, 1])
        self.assertIs(calls[3][1], big)

        got = bytearray()

        class Short:
            def write(self, data):
                got.extend(data[:3])
                return min(len(data), 3)

        seq._write_all(Short(), memoryview(b'0123456789'))
        self.assertEqual(got, b'0123456789')
        with patch.object(Short, 'write', return_value=0), self.assertRaises(OSError):
            seq._write_all(Short(), memoryview(b'x'))

    def test_streaming_zip64(self):
        a = np.arange(4096, dtype='f8').reshape(64, 64)
        state = dict(metric=a, transposed=a.T, strided=a[::2, ::-3],
                     empty=a[:0], scalar=np.int64(7),
                     __portal_checkpoint__=np.frombuffer(b'{"step":7}', np.uint8))
        bound = 128 * 1024
        # Exercise the 64-bit directory and offset records without a multi-GB file.
        with patch.object(zipfile, 'ZIP64_LIMIT', 1024), patch.object(seq, '_BLOCK', 1024):
            with patch.object(os, 'fsync', wraps=os.fsync) as sync:
                size = seq.publish_checkpoint(self.path, bound, state)
                sync.assert_called_once()
        self.assertLess(size, bound)
        self.assertEqual(self.path.stat().st_size, size)
        self.assertFalse(self.part.exists())
        with zipfile.ZipFile(self.path) as z:
            self.assertIsNone(z.testzip())
            for item in z.infolist():
                self.assertTrue(item.flag_bits & 8)  # sequential data descriptor
                self.assertEqual(item.compress_type, zipfile.ZIP_STORED)
        with np.load(self.path, allow_pickle=False) as saved:
            self.assertEqual(set(saved.files), set(state))
            for key, value in state.items():
                np.testing.assert_array_equal(saved[key], value)
        with self.assertRaises(FileExistsError):
            seq.publish_checkpoint(self.path, bound, state)

    def test_checkpoint_rejected(self):
        with self.assertRaises(ValueError):
            seq.publish_checkpoint(self.path, 1000, dict(bad=np.array([object()])))
        self.assert_clean()
        state = dict(a=np.arange(1024), __portal_checkpoint__=np.uint8(1))
        with patch.object(sys, 'unraisablehook') as unraisable:
            for bound in (1, 300, 8600):
                with self.assertRaises(ValueError):
                    seq.publish_checkpoint(self.path, bound, state)
                self.assert_clean()
            gc.collect()
            unraisable.assert_not_called()

    @unittest.skipUnless(os.name == 'nt', 'Win32 allocation checks')
    def test_win32_allocation(self):
        import ctypes as ct
        from ctypes import wintypes as wt
        import msvcrt
        get_info = ct.WinDLL('kernel32', use_last_error=True).GetFileInformationByHandleEx
        get_info.argtypes = wt.HANDLE, ct.c_int, wt.LPVOID, wt.DWORD
        get_info.restype = wt.BOOL
        with self.part.open('xb', buffering=0) as raw:
            size = 1024 * 1024 + 10
            if not seq._reserve(raw.fileno(), size):
                self.skipTest('directory does not support reservation')
            # FILE_STANDARD_INFO starts with AllocationSize and EndOfFile.
            info = (ct.c_longlong * 3)()
            handle = msvcrt.get_osfhandle(raw.fileno())
            if not get_info(handle, 1, ct.byref(info), ct.sizeof(info)):
                raise ct.WinError(ct.get_last_error())
            self.assertGreaterEqual(info[0], size)
            self.assertEqual(info[1], 0)

    @unittest.skipUnless(os.name == 'nt', 'Win32 allocation checks')
    def test_win32_unsupported_and_full(self):
        with patch.object(seq, '_set_info', return_value=0):
            for code in (1, 5, 50, 1314):
                with patch.object(seq.ct, 'get_last_error', return_value=code):
                    self.assertEqual(seq.publish(self.path, 1, [b'X']), 1)
                    self.assertEqual(self.path.read_bytes(), b'X')
                    self.path.unlink()
            with patch.object(seq.ct, 'get_last_error', return_value=112):
                with self.assertRaises(OSError) as caught:
                    seq.publish(self.path, 1, [b'X'])
                self.assertEqual(caught.exception.winerror, 112)
                self.assert_clean()


if __name__ == '__main__':
    unittest.main()
