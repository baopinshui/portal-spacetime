from pathlib import Path
import sys,inspect

w=Path(__file__).resolve().parent
previous=w.parent/'chapter-seven-thin-pair'
sys.path.insert(0,str(previous))
import scene

def extract(case):
    code=(previous/'extract.py').read_text('utf8').replace('(t>=-1.6)&(t<=6.25)','(t>=6.05)&(t<=7.4)')
    ns={'__file__':str(w/'tail.py'),'__name__':'tail_extract'}
    exec(compile(code,'extract.py','exec'),ns)
    ns['extract_'+case]()

def prepare(case):
    scene.w=w
    src=inspect.getsource(scene.make)
    src=src.replace('range(slide if case==\'soft\' else 0,total)','range(total,total+66)')
    src=src.replace("(w/'material.glsl')","(previous/'material.glsl')")
    scope={**scene.__dict__,'previous':previous}
    exec(src,scope)
    scope['make'](case)

if __name__=='__main__':
    for case in ('soft','hard'):
        extract(case)
        prepare(case)
