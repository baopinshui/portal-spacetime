from pathlib import Path
import json
import numpy as np
from numba import set_num_threads
from solve import OUT,dust_model
from dust_density import impact_tables,relative_density

if __name__=='__main__':
 set_num_threads(3)
 model=dust_model()
 time=np.load(OUT/'碰撞历程.npz')['time_s']
 bounds=np.concatenate([np.concatenate(model.contours(t,151)) for t in time])
 dx=model.L/50
 low=np.floor(bounds.min(axis=0)/dx).astype(int)-2
 high=np.ceil(bounds.max(axis=0)/dx).astype(int)+2
 xs=(np.arange(low[0],high[0])+.5)*dx
 ys=(np.arange(low[1],high[1])+.5)*dx
 snapshots=np.empty((len(time),len(ys),len(xs)),np.float32)
 n=4
 subx=(np.arange(low[0]*n,high[0]*n)+.5)*(dx/n)
 suby=(np.arange(low[1]*n,high[1]*n)+.5)*(dx/n)
 for k,t in enumerate(time):
  sub=relative_density(subx,suby,model.x,model.center_y(t),model.R,model.L,*impact_tables(model,t))
  snapshots[k]=sub.reshape(len(ys),n,len(xs),n).mean(axis=(1,3))
 assert np.all(np.isfinite(snapshots)) and snapshots.min()==0. and snapshots.max()<1+1/model.e+.0001
 # Integrate on a finer grid, independent of the projected pixel coordinates.
 for k in [0,86,183,310,435,490]:
  fine=dx/12
  xx=(np.arange(low[0]*12,high[0]*12)+.5)*fine
  yy=(np.arange(low[1]*12,high[1]*12)+.5)*fine
  field=relative_density(xx,yy,model.x,model.center_y(time[k]),model.R,model.L,*impact_tables(model,time[k]))
  integral=field.sum(dtype=np.float64)*fine*fine
  print(k,'mass / M0',integral/model.L**2,'max rho/rho0',field.max(),flush=True)
  assert abs(integral/model.L**2-1)<.002
 file=OUT/'尘埃相对面密度.npz'
 np.savez_compressed(file,time_s=time,x_m=xs,y_m=ys,rho_over_rho0=snapshots)
 config=OUT/'参数.json';meta=json.loads(config.read_text('utf8'))
 meta['dust_density_field']={'quantity':'ρ/ρ₀','method':'按碰撞出射映射的面积雅可比计算；与静止粒子同位置时叠加两股密度。','image_range':[0,1+1/model.e],'reference_density_kg_m2':model.rho,'sample_spacing_m':dx}
 config.write_text(json.dumps(meta,ensure_ascii=False,indent=2),'utf8')
 print(file,file.stat().st_size,flush=True)
