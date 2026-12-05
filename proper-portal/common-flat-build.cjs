// Only metric documentation and the non-inertial shape constraint. Renderer
// scheduling, shader variants, caches and intersection kernels are untouched.
module.exports=function(h){
 const rep=(a,b)=>{if(!h.includes(a))throw Error('Common-flat build anchor: '+a.slice(0,100));h=h.replace(a,()=>b);};
 rep('    this.R=R;this.a=a;this.h=h;this.B=a;this.L=HALF*h;',
  '    if(root.ProperPortal?.movingMouths(mouths)&&a>0&&h>0)h=2*a/Math.PI;\n    this.R=R;this.a=a;this.h=h;this.B=a;this.L=HALF*h;');
 rep('function makeGeometry(p){','function makeGeometry(p){\n  ProperPortal.normalizeShape(p,mouthConfigs);');
 // Live edits reuse the geometry object. setup() normalizes its h while
 // params still owns the GPU uniforms and scene export; commit both together.
 rep('const old=geometry.mouths,oldConfig=mouthConfigs,m=Number(id.slice(5)),g=PortalMotion.gamma(o.velocity);',
  'const old=geometry.mouths,oldConfig=mouthConfigs,oldShape={h:geometry.h,L:geometry.L},m=Number(id.slice(5)),g=PortalMotion.gamma(o.velocity);');
 rep('rebuildObjects();mouthConfigs=JSON.parse(JSON.stringify(next));}',
  'rebuildObjects();mouthConfigs=JSON.parse(JSON.stringify(next));params.h=geometry.h;if(oldShape.h!==geometry.h&&camera.state.chart>0&&camera.state.chart<=3)camera.state.q[camera.state.chart===3?0:2]*=geometry.h/oldShape.h;syncParameters();}');
 rep('catch(e){geometry.mouths=old;mouthConfigs=oldConfig;throw e;}',
  'catch(e){geometry.mouths=old;mouthConfigs=oldConfig;geometry.h=oldShape.h;geometry.L=oldShape.L;params.h=oldShape.h;syncParameters();throw e;}');
 rep('function syncParameters(){','function syncParameters(){\n  const locked=ProperPortal.movingMouths(geometry.mouths);for(const id of [\'ph\',\'rh\']){$(id).disabled=locked;$(id).title=locked?\'非惯性门固定 h=2a/π；调整 a 可改变厚度\':\'惯性门可自由调整 h\';}');
 rep('function elasticCheckScene(scene,c,meta=elasticState.dataset?.meta){elasticValidateScene(scene,meta||{c});}',
  'function elasticCheckScene(scene,c,meta=elasticState.dataset?.meta){if(ProperPortal.movingMouths(scene.mouths)&&scene.params?.a>0&&Math.abs(scene.params.h-2*scene.params.a/Math.PI)>1e-10*scene.params.a)throw Error(\'该离线弹性体数据按旧度规和旧比例计算，不能用于当前新度规。请使用更新前的 HTML 查看，或按新度规重新计算。\');elasticValidateScene(scene,meta||{c});}');
 rep('g = −L² dτ² + |dy + (ω×y)dτ|² + dw²\nL = 1 + a·y\na = (1−f)a_A + f a_B，ω = (1−f)ω_A + f ω_B',
  'g = −N² dτ² + γᵢⱼ(dqⁱ+βⁱdτ)(dqʲ+βʲdτ)\nN = 1 + α·ρ，β♭ = (ω×ρ)·ζ\nα = (1−f)α*_A + f α*_B，ω = (1−f)ω*_A + f ω*_B');
 rep('加速度与角速度先按门的拼接变换到共同标架。',
  '加速度与角速度先按门的拼接及正面展开变换到共同标架。正面取 ρ=(u,v,±s)、ζ=dρ；两端共同运动时完整时空曲率为零。门框采用与正面一阶连续的 ζ 延拓。');
 rep('动态场景允许 0&lt;h&lt;a 或 a=h=0，并验证门体分离。',
  '非惯性场景固定 h=2a/π，保留输入的 a；纯惯性场景允许自由调整 a、h。也支持 a=h=0，并验证门体分离。');
 rep('精确门沿按 a/h=2.5 的缩放截面求解；','精确门沿按 a/h=π/2 的新度规缩放截面求解；');
 rep('静止等匀速翻转门扫过、另一端静止时，固定外部初值的极限是反射。',
  '匀速翻转门扫过静止物体时，新度规可使轨迹渐近滞留于零转速截面；这类临界初值需使用有限厚度，零厚度求解器明确报告不能作瞬时散射。');
 return h;
};
