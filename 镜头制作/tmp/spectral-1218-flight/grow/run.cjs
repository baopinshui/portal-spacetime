// Reuse the flight render host, original camera pose before continuation
const fs=require('fs'),path=require('path');
let src=fs.readFileSync(path.resolve(__dirname,'../src/render.cjs'),'utf8')
.replace("'build.py','gpu'","'build_growth.py'")
.replace("[-10,-7,-5,-2,-.3,0,.3,2,5,8,10, -8.5]","[-10,-7,-2,.5,5.5,8,10,12,14.5,17,19.5,24]")
.replace("const output='../'+(c===299792458?'真实':'低')+'光速_'+c+'米每秒.mp4';","const output='../自穿后放大_'+(c===299792458?'真实':'低')+'光速_'+c+'米每秒.mp4';")
.replace('for(let j=0;j<=1200;j++){','for(let j=0;j<2040;j++){')
.replace('d.setCamera(cameraAt(t,c));','d.setSettings({fov:lens(t)});d.setCamera(cameraAt(t,c));')
.replace('j%60===0','j%30===0')
.replace('if(errors.length)console.log','if(errors.some((n,i)=>i>0&&n>0))console.log');
eval(src);
