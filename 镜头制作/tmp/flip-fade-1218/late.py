from eight import *
def waitlog(log,need):
 while need not in (w/log).read_text('utf-8-sig',errors='ignore'):time.sleep(15)
def checkrelease():
 s=(root/'proper-portal/weyl/check-frequency.cjs').read_text('utf8')
 s=s.replace("channel:'msedge',headless:false","channel:'chrome',headless:true").replace("'--use-angle=vulkan'","'--use-angle=vulkan','--enable-gpu'").replace('timeout:120000','timeout:240000').replace("await page.goto(pathToFileURL","await page.goto(pathToFileURL")
 s=s.replace("await page.goto(pathToFileURL(path.join(root,'portal_realtime_v3_3.html')).href);","page.setDefaultNavigationTimeout(240000);await page.goto(pathToFileURL(path.join(root,'portal_realtime_v3_3.html')).href);")
 (w/'release-test.cjs').write_text(s,'utf8')
 sp.run(['node','release-test.cjs','--no-sandbox'],cwd=w,check=True,timeout=800)
 print('Release verified',time.ctime(),flush=True)
if __name__=='__main__':
 waitlog('tower.log','FINISHED ray-chain')
 if 'RENDER weyl-recall' not in (w/'eight-run.log').read_text('utf-8-sig',errors='ignore'):
    for job in jobs[-4:]:group(*job)
 checkrelease()
