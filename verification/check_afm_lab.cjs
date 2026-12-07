// AFM standalone synthetic browser checks. No real data, external network or production writes.
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const {chromium}=require('playwright');
const base=new URL(process.env.FABGUARD_BASE_URL||'http://127.0.0.1:8776');
const output=process.env.FABGUARD_UI_OUTPUT;
if(!output)throw Error('FABGUARD_UI_OUTPUT is required');
fs.mkdirSync(output,{recursive:true});
const pagePath='/afm/index.html';
const scenarios=['agree','localized','offset','missing','mismatch'];
const roiModes=['declared','missing','outside'];
const expected={agree:['0','0','0','0','12','12'],localized:['0.750','3','1.500','3.000','12','10.500'],offset:['2','2','2','2','12','12']};
const resultIds=['overall','region','overall-rms','region-rms','trace-step','retrace-step'];
(async()=>{
  const browser=await chromium.launch({headless:true,executablePath:process.env.FABGUARD_BROWSER_PATH});
  const report={scope:'synthetic local AFM browser interaction only',viewports:[],failures:[]};
  try{
    for(const width of [1366,390,360]){
      const context=await browser.newContext({viewport:{width,height:900}});
      const page=await context.newPage();page.setDefaultTimeout(15000);
      const errors=[],network=[];
      page.on('pageerror',e=>errors.push(e.message));
      await context.route('**/*',route=>new URL(route.request().url()).origin===base.origin?route.continue():route.abort());
      page.on('request',r=>{if(new URL(page.url()).pathname===pagePath&&['fetch','xhr','websocket','eventsource'].includes(r.resourceType()))network.push(r.url());});
      try{
        await page.goto(new URL('/#summary',base).href,{waitUntil:'domcontentloaded'});
        await page.locator('.cc-more summary').click();
        await page.locator('.cc-more a[href="/afm/index.html"]').click();
        await page.waitForURL('**/afm/index.html');
        await page.locator('#rows tr').first().waitFor();
        assert.equal(await page.locator('#rows tr').count(),48);
        assert.match(await page.locator('main').innerText(),/합성 예제 전용/);
        assert.match(await page.locator('main').innerText(),/면적 RMS 높이\(Sq\)/);
        const read=async id=>(await page.locator('#'+id).innerText()).trim();
        let combinations=0;
        for(const scenario of scenarios)for(const roi of roiModes){
          await page.locator('#scenario').selectOption(scenario);
          await page.locator('#roi-mode').selectOption(roi);
          const scanOk=Object.hasOwn(expected,scenario),roiOk=roi==='declared';
          const values=await Promise.all(resultIds.map(read));
          const wanted=scanOk?expected[scenario].map((v,i)=>roiOk||i===0||i===2?v:'—'):resultIds.map(()=> '—');
          for(let i=0;i<values.length;i++){
            if(wanted[i]==='—')assert.equal(values[i],'—',scenario+'/'+roi+'/'+resultIds[i]);
            else assert.ok(values[i]!==''&&Number.isFinite(Number(values[i]))&&Math.abs(Number(values[i])-Number(wanted[i]))<1e-9,scenario+'/'+roi+'/'+resultIds[i]);
          }
          assert.equal(await read('coverage'),scanOk?'48 / 48':'47 / 48');
          assert.equal(await read('roi-coverage'),roiOk?(scanOk?'12 / 12':'11 / 12'):'—');
          assert.equal(await page.locator('#trace-map .region-border').count(),roiOk?12:0);
          assert.equal(await page.locator('#rows tr').count(),48);
          if(!roiOk||!scanOk)assert.match(await read('roi-status'),/보류/);
          if(!scanOk)assert.match(await read('status'),/전체 비교 보류/);
          combinations++;
        }
        await page.locator('#scenario').selectOption('localized');
        await page.locator('#roi-mode').selectOption('declared');
        assert.equal(await read('region'),'3');
        assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),true,'document horizontal overflow');
        await page.screenshot({path:path.join(output,'afm-'+width+'.png'),fullPage:true});
        await page.locator('main a[href="/tft/index.html"]').click();
        await page.waitForURL('**/tft/index.html');
        await page.locator('main a[href="/afm/index.html"]').click();
        await page.waitForURL('**/afm/index.html');
        await page.locator('#rows tr').first().waitFor();
        assert.equal(await page.locator('#rows tr').count(),48);
        assert.deepEqual(errors,[],'browser page errors');
        assert.deepEqual(network,[],'AFM fetch/XHR requests');
        report.viewports.push({width,combinations,homeLink:true,tftRoundTrip:true,rows:48});
      }catch(error){
        report.failures.push({width,message:String(error),errors,network});
        await page.screenshot({path:path.join(output,'afm-failure-'+width+'.png'),fullPage:true}).catch(()=>{});
      }finally{await context.close();}
    }
  }finally{await browser.close();fs.writeFileSync(path.join(output,'report.json'),JSON.stringify(report,null,2));}
  console.log(JSON.stringify(report,null,2));assert.equal(report.failures.length,0);
})().catch(error=>{console.error(error);process.exitCode=1;});
