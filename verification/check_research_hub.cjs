const assert=require('node:assert/strict');const fs=require('node:fs');const path=require('node:path');const {chromium}=require('playwright');
const base=new URL(process.env.FABGUARD_BASE_URL||'http://127.0.0.1:8777'),out=process.env.FABGUARD_UI_OUTPUT;if(!out)throw Error('output required');fs.mkdirSync(out,{recursive:true});

// Independent fresh contexts prevent successful module imports from masking failures.
async function faultChecks(browser){
 const context=await browser.newContext({viewport:{width:390,height:900}});
 const page=await context.newPage();
 try{
  await context.route('**/*',r=>new URL(r.request().url()).origin===base.origin?r.continue():r.abort());
  await page.route('**/tft/model.mjs',r=>r.fulfill({status:404,contentType:'text/plain',body:'intentional missing module'}));
  await page.goto(new URL('/research-hub/index.html',base).href);
  await page.locator('#run').click();
  await page.locator('#outputs article').last().waitFor();
  assert.equal(await page.locator('#outputs [data-state="unavailable"]').count(),1);
  assert.match(await page.locator('#outputs [data-state="unavailable"]').innerText(),/TFT/);
  assert.equal(await page.locator('#outputs [data-state="descriptive"]').count(),4);
  assert.equal(await page.locator('#recorded article').count(),2);
 }finally{await context.close();}
 const delayed=await browser.newContext({viewport:{width:390,height:900}});
 const slow=await delayed.newPage();let release,seen;
 const gate=new Promise(r=>{release=r;});const requested=new Promise(r=>{seen=r;});
 try{
  await delayed.route('**/*',r=>new URL(r.request().url()).origin===base.origin?r.continue():r.abort());
  await slow.route('**/tft/model.mjs',async r=>{seen();await gate;await r.continue().catch(()=>{});});
  await slow.goto(new URL('/research-hub/index.html',base).href);
  await slow.locator('#run').click();
  let timer;try{await Promise.race([requested,new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('no module request')),4000);})]);}finally{clearTimeout(timer);}
  await slow.locator('#example').selectOption('gap');
  assert.equal(await slow.locator('#outputs article').count(),0);
  await slow.locator('#run').click();
  await slow.locator('#outputs [data-state="unavailable"]').waitFor({timeout:12000});
  assert.equal(await slow.locator('#outputs article').count(),5);
  assert.equal(await slow.locator('#outputs [data-state="withheld"]').count(),3);
  assert.equal(await slow.locator('#outputs [data-state="descriptive"]').count(),1);
  assert.match(await slow.locator('#outputs').innerText(),/4 \/ 5점/);
  assert.equal(await slow.locator('#outputs').getAttribute('aria-busy'),null);
  release();
  // Wait for the delayed module response; it must not overwrite the latest snapshot.
  await slow.waitForFunction(()=>performance.getEntriesByType('resource').some(e=>e.name.endsWith('/tft/model.mjs')),{},{timeout:10000});
  assert.equal(await slow.locator('#outputs [data-state="unavailable"]').count(),1);
  assert.equal(await slow.locator('#outputs [data-state="withheld"]').count(),3);
 }finally{release();await delayed.close();}
 // Release a successful import before its deadline after changing only the selection.
 const selection=await browser.newContext({viewport:{width:390,height:900}});
 const only=await selection.newPage();let openGate,requestedAgain;
 const selectionGate=new Promise(r=>{openGate=r;});
 const selectionRequest=new Promise(r=>{requestedAgain=r;});
 try{
  await selection.route('**/*',r=>new URL(r.request().url()).origin===base.origin?r.continue():r.abort());
  await only.route('**/tft/model.mjs',async r=>{requestedAgain();await selectionGate;await r.continue().catch(()=>{});});
  await only.goto(new URL('/research-hub/index.html',base).href);
  await only.locator('#run').click();
  let timer;try{await Promise.race([selectionRequest,new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('no selection-only module request')),3000);})]);}finally{clearTimeout(timer);}
  await only.locator('#example').selectOption('gap');
  assert.equal(await only.locator('#outputs article').count(),0);
  assert.equal(await only.locator('#outputs').getAttribute('aria-busy'),null);
  openGate();
  // Import must finish successfully before the original 5-second deadline.
  await only.waitForFunction(()=>performance.getEntriesByType('resource').some(e=>e.name.endsWith('/tft/model.mjs')),{},{timeout:3000});
  await only.evaluate(async()=>{const m=await import('/tft/model.mjs');if(typeof m.reconstruct!=='function')throw Error('missing TFT export');await new Promise(r=>setTimeout(r,0));});
  assert.equal(await only.locator('#outputs article').count(),0);
  assert.equal(await only.locator('#outputs').getAttribute('aria-busy'),null);
  assert.match(await only.locator('#status').innerText(),/조건 변경/);
 }finally{openGate();await selection.close();}
 return {missingModule:true,loadDeadline:true,staleResultRejected:true,selectionOnlyInvalidation:true};

}

(async()=>{const browser=await chromium.launch({headless:true,executablePath:process.env.FABGUARD_BROWSER_PATH});const report=[];try{for(const width of [1366,390,360]){const context=await browser.newContext({viewport:{width,height:900}});await context.route('**/*',r=>new URL(r.request().url()).origin===base.origin?r.continue():r.abort());const page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));await page.goto(new URL('/#summary',base).href);await page.locator('.cc-more summary').click();await page.locator('.cc-more a[href="/research-hub/index.html"]').click();await page.waitForURL('**/research-hub/index.html');await page.locator('#recorded article').first().waitFor();assert.equal(await page.locator('#recorded article').count(),2);assert.match(await page.locator('#recorded').innerText(),/126장/);assert.match(await page.locator('#recorded').innerText(),/84장/);await page.locator('#run').click();await page.locator('#outputs article').last().waitFor();assert.equal(await page.locator('#outputs [data-state="descriptive"]').count(),5);await page.locator('#example').selectOption('gap');assert.equal(await page.locator('#outputs article').count(),0);await page.locator('#run').click();await page.locator('#outputs [data-state="withheld"]').first().waitFor();assert.equal(await page.locator('#outputs [data-state="withheld"]').count(),4);assert.equal(await page.locator('#outputs [data-state="descriptive"]').count(),1);assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));await page.screenshot({path:path.join(out,'hub-'+width+'.png'),fullPage:true});for(const route of ['probe','tft','afm','nand','lam9600']){const href='/'+route+'/index.html';await page.locator('section article a[href="'+href+'"]').first().click();await page.waitForURL('**'+href);assert.ok((await page.locator('h1').innerText()).length>0);await page.goBack();await page.waitForURL('**/research-hub/index.html');}assert.deepEqual(errors,[]);report.push({width,links:5,reference:5,withheld:4});await context.close();}report.push({faults:await faultChecks(browser)});}finally{await browser.close();fs.writeFileSync(path.join(out,'report.json'),JSON.stringify(report,null,2));}console.log(JSON.stringify(report));})().catch(e=>{console.error(e);process.exitCode=1;});