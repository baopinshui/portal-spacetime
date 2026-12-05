from encode import *
from qualify import inspect
failed=set()
expected=set(range(1,30))-{7,8,9}
while expected-failed:
 for i in list(expected-failed):
  if (w/f'grading-{i}.json').exists():expected.remove(i);continue
  if (w/f'encoded-{i}.ok').exists():
   try:inspect(i);expected.remove(i)
   except Exception:traceback.print_exc();failed.add(i)
 time.sleep(4)
