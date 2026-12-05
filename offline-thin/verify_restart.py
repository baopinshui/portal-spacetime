"""Repeat the end of a short material run from its in-transit checkpoint."""
import contextlib
import io
import shutil
import tempfile
from pathlib import Path
import h5py
import numpy as np
from run import run


def replay():
    with tempfile.TemporaryDirectory() as temp,contextlib.redirect_stdout(io.StringIO()):
        src=Path(temp)/"direct"
        copied=Path(temp)/"resumed"
        run("rel",src,2,2,1,.2,start_time=-2.)
        copied.mkdir()
        partial=copied/"simulation.partial.h5"
        shutil.copy2(src/"simulation.h5",partial)
        with h5py.File(partial,"r+") as h:
            h.attrs["last_checkpoint"]=120
            assert h["checkpoints/120"].attrs["restart_json"]
            h["q_v"][121:]=np.nan
            h["checkpoints/132"][:]=np.nan
        run("rel",copied,2,2,1,.2,start_time=-2.)
        with h5py.File(src/"simulation.h5") as a,h5py.File(copied/"simulation.h5") as b:
            for field in ["q_v","stress_m2_s2","principal_stretches","canonical_energy_specific","checkpoints/132"]:
                assert np.array_equal(a[field][:],b[field][:]),field
            assert a.attrs["summary_json"]==b.attrs["summary_json"]
    return "In-transit replay reproduced all saved fields exactly."


if __name__=="__main__":print(replay())
