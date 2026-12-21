import contextlib
import json
import msvcrt
import os
from pathlib import Path


@contextlib.contextmanager
def exclusive_output(folder):
    folder=Path(folder)
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/"writer.lock").open("a+b") as lock:
        if lock.tell()==0:
            lock.write(b"0")
            lock.flush()
        lock.seek(0)
        msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        yield


def save_json(path,obj):
    temp=path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj,indent=2,allow_nan=False),encoding="utf8")
    os.replace(temp,path)
