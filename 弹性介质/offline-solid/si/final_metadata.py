"""Clarify wall-time accounting and verify archived solver provenance."""
import pathlib,json,hashlib,shutil
HERE=pathlib.Path(__file__).resolve().parent
p=HERE/'results_summary.json';d=json.loads(p.read_text());report=(HERE/'SI-report.txt').read_text(encoding='utf8')
for r in d['cases']:
 if r['material']=='hard' and 'modal_and_forcing_wall_seconds' not in r:
  before=r['wall_seconds'];r['modal_and_forcing_wall_seconds']=before;r['wall_seconds']+=r['feedback_wall_seconds']
  lines=report.splitlines()
  for i,line in enumerate(lines):
   if line.startswith('hard\t'+f"{r['offset_m']:+d}"+'\t'):
    columns=line.split('\t');columns[-1]=f"{r['wall_seconds']:.2f}";lines[i]='\t'.join(columns)
  report='\n'.join(lines)
p.write_text(json.dumps(d,indent=2))
extra='\n\n补充说明：\n表中 hard 主计算用时包含本组外力生成、最终阶数的模态推进以及最终采样的一阶整体反馈；加密对照另计。\n普通刚度使用主导小形变/快慢尺度展开；部分旋转坐标系小系数及变形对弹性模态外力的修正未全部回代，忽略项的加速度残差已记录。详情见 SI-model.txt。\n软材料能量误差用 max(|E_initial|,M_ref V²) 归一化；E 是共同门时平移对应的守恒量。\npackage_timing.json 的墙钟时间包含等待生产计算完成，不能作为纯打包计算耗时。\n'
if '补充说明：' not in report:report+=extra
(HERE/'SI-report.txt').write_text(report,encoding='utf8')
p=HERE/'package_timing.json';t=json.loads(p.read_text());t['includes_wait_for_production']=True;p.write_text(json.dumps(t,indent=2))
files=[p for base in [HERE/'source',HERE/'source-finite-c'] for p in base.iterdir() if p.is_file()]
hashes={hashlib.sha256(p.read_bytes()).hexdigest():str(p) for p in files};audit={}
for label in ['near','center','far']:
 cfg=json.loads((HERE/'results'/f'soft_{label}_n48_fine_dt'/'config.json').read_text());row={}
 for key in ['driver_sha256','gpu_sha256','solver_sha256']:
  assert cfg[key] in hashes,(label,key,cfg[key]);row[key]=hashes[cfg[key]]
 audit[label]=row
(HERE/'source_provenance.json').write_text(json.dumps(audit,indent=2))
shutil.copy2(__file__,HERE/'source'/pathlib.Path(__file__).name)
p=HERE/'source'/'SHA256.json';manifest=json.loads(p.read_text());manifest[pathlib.Path(__file__).name]=hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest();p.write_text(json.dumps(manifest,indent=2))
print('All production driver/kernel/source hashes found in archived sources.')
