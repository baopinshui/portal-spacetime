"""Immediate local postprocessing dependency of the currently running solves."""
import pathlib,time,subprocess,sys
HERE=pathlib.Path(__file__).resolve().parent
while not (HERE/'soft/results/production_n48/summary.json').exists():
    for kind in ['rel','soft']:
        p=HERE/kind/'production_n48.log'
        if p.exists() and 'Traceback (most recent call last)' in p.read_text(errors='replace'):
            raise RuntimeError(f'{kind} production failed; inspect its log.')
    time.sleep(5)
time.sleep(2)
for script in ['package.py','write_report.py']:
    subprocess.run([sys.executable,'-u',script],cwd=HERE,check=True)
print('ALL RESULTS PACKAGED',flush=True)
