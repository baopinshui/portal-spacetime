"""Re-run the saved edge rays in the untransformed, unshifted shader."""
import pathlib
HERE=pathlib.Path(__file__).resolve().parent
source=(HERE/'test_orbit_hit.py').read_text(encoding='utf8')
source=source.replace('X,K=cases();',"edge=np.load(HERE.parent/'视频输出/双门同框/边界诊断/edge-reference.npz');X=edge['X'].astype('f4');K=edge['K'].astype('f4');")
source=source.replace("name='orbit-hit-test-angle' if '--angle' in sys.argv else 'orbit-hit-test'","name='boundary-original-test'")
exec(compile(source,str(HERE/'test_orbit_hit.py'),'exec'),globals())
