const fs=require('fs'),path=require('path');
const file=path.join(__dirname,'..','portal_realtime_v3_3.html');let html=fs.readFileSync(file,'utf8');
const host=fs.readFileSync(path.join(__dirname,'host.js'),'utf8');
html=html.replace(/\/\* STUDIO_HOST_START \*\/[\s\S]*?\/\* STUDIO_HOST_END \*\//,'/* STUDIO_HOST_START */\n'+host+'\n/* STUDIO_HOST_END */');
const modules=['gluing','core','input','diagram','webm'].map(name=>'<script id="studio-'+name+'">\n'+fs.readFileSync(path.join(__dirname,name+'.js'),'utf8')+'\n</script>').join('\n');
if(html.includes('<!-- STUDIO_MODULES_START -->'))html=html.replace(/<!-- STUDIO_MODULES_START -->[\s\S]*?<!-- STUDIO_MODULES_END -->/,'<!-- STUDIO_MODULES_START -->\n'+modules+'\n<!-- STUDIO_MODULES_END -->');
else html=html.replace('<script>/* UI and WebGL2 host.','<!-- STUDIO_MODULES_START -->\n'+modules+'\n<!-- STUDIO_MODULES_END -->\n<script>/* UI and WebGL2 host.');
fs.writeFileSync(file,html);console.log('Embedded studio modules in',file);
