from encode import *
import subprocess
specs={2:['ground-clock-paths--'],3:['path-comparison-portrait--'],4:['path-comparison-portrait--'],10:['question-clock-return--147-623','question-clock-rewind--624-1058'],11:['momentum-comoving-continuous--'],12:['gate-a-orbit-shift--','holonomy-paper-move--0-120'],13:['gate-a-orbit-shift--'],14:['gate-a-orbit-shift--'],15:['gate-a-orbit-shift--'],16:['time-machine-reset--'],17:['time-machine-pass--0-1829','time-machine-screen-stability--','time-machine-steady-window--2090-2139','time-machine-original-framing--2001-2089,2259-2644','time-machine-overhead-timing--'],18:['time-machine-screen-stability--','time-machine-original-framing--2001-2089,2259-2644'],19:['spacelike-side-095-native-','spacelike-side-095-_-'],20:['chirality-static-move-native-'],21:['chirality-continuous-motion-native-'],22:['chirality-continuous-motion-native-'],23:['ground-restore-roll-native_preserve-'],24:['ground-restore-roll-native_preserve-'],25:['classic-sweep-pillar-native-'],26:['classic-sweep-pillar-native-'],28:['chapter-five-orbit--350-421','chapter-five-switch--0-134','chapter-five-markers--135-227,272-366','chapter-five-orbit-whip-228-271'],29:['chapter-five-boost--']}
failed=set()
while True:
 pending=False
 for i,deps in specs.items():
  if (w/f'encoded-{i}.ok').exists() or i in failed:continue
  pending=True
  if all((w/(name+'.done')).exists() for name in deps):
   try:generate(i)
   except Exception:traceback.print_exc();failed.add(i)
 if not pending:break
 time.sleep(3)
print('failed',failed,flush=True)
