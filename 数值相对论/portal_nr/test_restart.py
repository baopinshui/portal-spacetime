"""End-to-end synchronization including a short last window and raw continuation."""
import numpy as np
from run import Solver,Config,run,restart
from io_nr import ArchiveReader,load_checkpoint


def test_restart(tmp_path):
    c=Config(sx=12,sy=12,nz=12,pad=.8)
    one=Solver(c)
    a=run(one,tmp_path/'a',27,wall_seconds=.000001,window=4)
    assert a['last']==4
    two=restart(tmp_path/'a')
    b=run(two,tmp_path/'b',7,raw=True)
    assert b['last']==11
    for i in range(7):
        one.evolve()
    assert np.array_equal(one.M.get().view('u8'),two.M.get().view('u8'))
    with ArchiveReader(tmp_path/'b') as reader:
        assert (reader.first,reader.last)==(4,11)
        assert np.array_equal(reader.frame(11).view('u8'),one.U.get().view('u8'))
    assert load_checkpoint(tmp_path/'b')[0]==11


def test_balanced(tmp_path):
    c=Config(sx=14,sy=12,nz=12,pad=.7,amp=0)
    s=Solver(c)
    run(s,tmp_path/'s',15,window=8,stride=1)
    assert np.max(abs(s.U.get()))<5e-13
    assert np.max(abs(s.M.get()))<5e-13
    assert s.diagnostics()['constraint_max']<1.e-11
    with ArchiveReader(tmp_path/'s') as reader:
        assert (reader.first,reader.last)==(0,15)
        assert np.all(reader.frame(15)==0)
