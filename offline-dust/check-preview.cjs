const path=require('path'),assert=require('assert'),{pathToFileURL}=require('url');
const {chromium}=require(path.join(path.dirname(process.execPath),'../node_modules/playwright'));
(async()=>{let browser=await chromium.launch({channel:'msedge',headless:true});
try{let page=await browser.newPage({viewport:{width:1440,height:1020}}),errors=[];page.on('pageerror',e=>errors.push(e.message));
await page.goto(pathToFileURL(path.join(__dirname,'preview.html')).href);await page.waitForFunction(()=>document.querySelector('canvas').width>0);
for(let t of [-6,0,1.42,12,48]){await page.locator('#time').fill(String(t));await page.locator('#time').dispatchEvent('input');assert.equal(await page.locator('#clock').textContent(),t.toFixed(2));}
await page.locator('#reset').click();await page.locator('#play').click();await page.waitForTimeout(250);await page.locator('#play').click();assert((await page.locator('#time').inputValue())>-6);
await page.locator('#time').fill('0');await page.locator('#time').dispatchEvent('input');await page.screenshot({path:path.join(__dirname,'preview-check.png'),fullPage:true});
assert.deepEqual(errors,[]);console.log('PASS: offline file load, both canvases, five times, playback and reset; no page errors.');
}finally{await browser.close();}})().catch(e=>{console.error(e);process.exit(1)});
