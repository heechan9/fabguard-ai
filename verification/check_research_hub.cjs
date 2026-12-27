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

async function checkLotTrace(page) {
 const trace = page.locator('#lot-trace');
 const toggle = trace.locator('summary');
 const step = trace.locator('#lot-step');
 const note = trace.locator('#lot-note');
 const scenario = trace.getByLabel('재검사 기록 예시');
 const next = trace.getByRole('button');
 const focused = locator => locator.evaluate(el => el === document.activeElement);
 const reviewOutput = page.locator('#review-results');
 const snapshot = await reviewOutput.innerText();
 const summary = await page.locator('#review-summary').innerText();
 const practice = await page.locator('#status').innerText();

 await page.locator('#review-truth').focus();
 await page.keyboard.press('Tab');
 assert.ok(await focused(toggle));
 await page.keyboard.press('Enter');
 assert.match(await trace.innerText(), /DEMO-01 · 시료 S-01/);
 assert.match(await trace.innerText(), /M-01 · 막 두께 108 µm/);

 for (const missing of [false, true]) {
  assert.equal(await step.innerText(), '1. 점검 추천');
  assert.match(await note.innerText(), /105 µm.*최종 판정은 미확정/);
  assert.ok(await scenario.isHidden());
  await page.keyboard.press('Tab');
  assert.ok(await focused(next));
  await page.keyboard.press('Enter');
  assert.equal(await step.innerText(), '2. 검사 담당자 재검사');
  assert.ok(await focused(step));
  await page.keyboard.press('Tab');
  assert.ok(await focused(scenario));
  assert.equal(await scenario.inputValue(), 'complete');
  if (missing) await page.keyboard.press('ArrowDown');
  assert.match(await note.innerText(), missing ? /R-01에 막 두께 값이 없습니다/ : /R-01에 107 µm/);
  assert.match(await note.innerText(), /최종 판정은 미확정/);
  await page.keyboard.press('Tab');
  assert.ok(await focused(next));
  await page.keyboard.press('Enter');
  assert.equal(await step.innerText(), '3. 품질 엔지니어 판정 기록');
  assert.ok(await focused(step));
  assert.ok(await scenario.isHidden());
  assert.match(await note.innerText(), missing ? /R-01.*S-01의 판정을 보류.*재측정을 요청/ : /M-01과 R-01.*107 µm.*S-01.*기준 이탈/);
  if (missing) assert.doesNotMatch(await note.innerText(), /107 µm|기준 이탈/);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  await page.keyboard.press('Tab');
  assert.equal(await next.innerText(), '처음부터 보기');
  assert.ok(await focused(next));
  await page.keyboard.press('Enter');
  assert.ok(await focused(step));
 }
 await toggle.press('Enter');
 assert.ok(await step.isHidden());
 assert.equal(await reviewOutput.innerText(), snapshot);
 assert.equal(await page.locator('#review-summary').innerText(), summary);
 assert.equal(await page.locator('#status').innerText(), practice);
}

async function checkReview(page) {
 const previous = await page.locator('#status').innerText();
 const review = page.locator('#review');
 const summary = review.getByRole('status');
 assert.equal(await summary.getAttribute('aria-live'), 'polite');
 assert.equal(await summary.getAttribute('aria-atomic'), 'true');
 await page.locator('a[href="#review"]').click();
 assert.equal(new URL(page.url()).hash, '#review');
 await page.reload(); // Reopen the same public deep link as a fresh entry.
 const show = review.getByRole('button', {name:'예시 보기'});
 await show.waitFor();
 assert.equal(await review.locator('#review-title').innerText(), '8개 중 2개만 다시 본다면?');
 assert.deepEqual(await review.locator('#review-samples li').allTextContents(), ['01','02','03','04','05','06','07','08']);
 assert.ok(await review.locator('#review-example').isHidden());
 assert.equal(await summary.innerText(), '');
 const heading = review.locator('#review-title');
 const details = review.getByText('자세히 보기', {exact:true});
 const focused = control => control.evaluate(el => el === document.activeElement && el.matches(':focus-visible'));
 await page.keyboard.press('Tab');
 assert.ok(await focused(show));
 await page.keyboard.press('Enter');
 assert.ok(await focused(heading));
 assert.ok(await show.isHidden());
 assert.ok(await page.locator('#lot-trace summary').isHidden());
 assert.ok(await review.locator('#review-budget').isHidden());
 assert.equal(await heading.innerText(), '같은 2개를 다시 봐도');
 assert.equal(await review.locator('#review-denominator').innerText(), '전체 오답 3개 중 각 재검토 목록에 포함된 수');
 assert.deepEqual(await review.locator('#review-counts dd').allInnerTexts(), ['1개','2개']);
 await page.keyboard.press('Tab');
 assert.ok(await focused(details));
 await page.keyboard.press('Enter');
 assert.ok(await focused(details));
 const budget = review.locator('#review-budget');
 const truth = review.locator('#review-truth');
 const queues = () => review.getByText(/^검토 순서/).allInnerTexts();
 const checkCounts = async (k, counts) => {
  const methods = ['① 종합 점수 차이', '② 일대일 최소 점수 차이', '③ 정상 예측 검토 유지 + ②'];
  assert.equal(await heading.innerText(), '같은 ' + k + '개를 다시 봐도');
  assert.deepEqual(await review.locator('#review-counts dd').allInnerTexts(), counts.slice(0,2).map(n => n + '개'));
  const breakdown = methods.map((method, i) => method + ' ' + counts[i] + '개').join(', ');
  assert.equal(await summary.innerText(),
   '합성 시료 8개 중 ' + k + '개 재검토. 전체 오답 3개 중 재검토 목록에 포함된 오답은 ' + breakdown + '입니다.');
  assert.deepEqual(await review.locator('article p').filter({hasText:'재검토 목록에 포함된 오답'}).allInnerTexts(),
   counts.map(n => '재검토 목록에 포함된 오답 ' + n + '개 / 전체 오답 3개'));
  assert.equal(await page.locator('#status').innerText(), previous);
 };
 assert.equal(await review.locator('article').count(), 3);
 await checkCounts(2, [1,2,2]);
 const initialQueues = await queues();
 assert.deepEqual(initialQueues, ['검토 순서 01 → 02','검토 순서 03 → 04','검토 순서 01 → 03']);
 await page.keyboard.press('Tab');
 assert.ok(await focused(budget));
 await page.keyboard.press('ArrowDown');
 assert.ok(await focused(budget));
 assert.equal(await budget.inputValue(), '3');
 await checkCounts(3, [2,3,3]);
 assert.equal(await review.locator('.picked').count(), 9);
 await page.keyboard.press('ArrowUp');
 assert.equal(await budget.inputValue(), '2');
 await checkCounts(2, [1,2,2]);
 await page.keyboard.press('Tab');
 assert.ok(await focused(truth));
 await page.keyboard.press('ArrowDown');
 assert.ok(await focused(truth));
 assert.equal(await truth.inputValue(), 'second');
 await checkCounts(2, [2,0,1]);
 assert.deepEqual(await queues(), initialQueues);
 assert.deepEqual(await review.locator('.picked').evaluateAll(nodes => nodes.map(n => n.firstChild.data)),
  ['01','02','03','04','01','03']);
 await review.getByText('시료별 점수와 선택 규칙 보기', {exact:true}).click();
 assert.equal(await review.locator('tbody tr').count(), 8);
 assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
 await review.getByText('시료별 점수와 선택 규칙 보기', {exact:true}).click();
 await budget.selectOption('2');
 await details.press('Enter');
 assert.ok(await focused(details));
 assert.ok(await truth.isHidden());
 assert.deepEqual(await review.locator('#review-counts dd').allInnerTexts(), ['2개','0개']);
 await details.press('Enter');
 assert.equal(await truth.inputValue(), 'second');
 await truth.selectOption('first');
 await checkLotTrace(page);
 assert.equal(await page.locator('#status').innerText(), previous);
}

async function checkFeedback(page) {
 const panel = page.locator('#feedback');
 const failedIds = new Set(['A2', 'A3', 'B1', 'B2', 'C3']);
 assert.doesNotMatch(await panel.locator('details').textContent(), /[ABC][123]/);
 await page.locator('a[href="#feedback"]').click();
 assert.equal(new URL(page.url()).hash, '#feedback');
 await page.reload();
 await panel.locator('#feedback-body').waitFor();
 const delay = panel.locator('#feedback-delay');
 const mode = panel.locator('#feedback-mode');
 await page.keyboard.press('Tab');
 assert.ok(await delay.evaluate(el => el === document.activeElement && el.matches(':focus-visible')));
 await delay.press('Tab');
 assert.ok(await mode.evaluate(el => el === document.activeElement));
 for (const [days, n, expected] of [
  ['2', 36, [['A2 A3',2], ['A1 A2',1], ['A1 A3',1]]],
  ['7', 24, [['B1 B3',1], ['B1 B2',2], ['B2 B3',1]]],
  ['14',12, [['C2 C1',0], ['C1 C2',0], ['C3 C1',1]]],
 ]) {
  await delay.selectOption(days);
  for (const [i, name] of ['signal','zero','weight'].entries()) {
   await mode.selectOption(name);
   const [ids, hits] = expected[i];
   assert.equal(await panel.locator('#feedback-known').innerText(), '과거 36개 중 결과를 받은 시료 '+n+'개');
   assert.equal(await panel.locator('#feedback-result').innerText(), '불합격 5개 중 '+hits+'개 포착');
   const picks = await panel.locator('#feedback-picks strong').allInnerTexts();
   assert.equal(picks.map(s=>s.split(' ')[0]).join(' '), ids);
   const chosen = ids.split(' ');
   assert.deepEqual(await panel.locator('#feedback-picks li span').allInnerTexts(),
     chosen.map(id => failedIds.has(id) ? '검사 불합격' : '검사 합격'));
   const gained = chosen.filter(id => failedIds.has(id) && !['A2','A3'].includes(id));
   const lost = ['A2','A3'].filter(id => !chosen.includes(id));
   const comparison = '기준(A2, A3)과 비교해 새로 찾은 불합격 ' +
     (gained.join(', ') || '없음') + ' · 놓친 불합격 ' + (lost.join(', ') || '없음');
   assert.equal(await panel.locator('#feedback-change').innerText(), comparison);
   assert.ok((await panel.locator('#feedback-announce').textContent()).endsWith(comparison));
   assert.equal(await panel.locator('#feedback-groups li.chosen').count(), 1);
   assert.ok((await panel.locator('#feedback-announce').textContent()).includes(ids.replace(' ', ', ')));
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));
  }
 }
 await panel.locator('summary').press('Enter');
 assert.equal(await panel.locator('details[open]').count(), 1);
 await panel.locator('summary').press('Enter');
 await mode.selectOption('signal');
 await delay.selectOption('2');
}

async function checkExampleReplay(page) {
 await checkFeedback(page);
 const button = page.locator('#run');
 const status = page.locator('#status');
 const live = '[aria-live], [role="status"]';
 assert.equal(await page.locator(live).count(), 3);
 assert.equal(await page.locator('#feedback').locator(live).count(), 1);
 assert.equal(await page.locator('#feedback-announce').getAttribute('aria-live'), 'polite');
 assert.equal(await page.locator('#examples').locator(live).count(), 1);
 assert.equal(await page.locator('#review').locator(live).count(), 1);
 await checkReview(page);
 for (const [lang, reason] of [['en','probe contact unconfirmed'], ['ko','탐침 접촉 미확인']]) {
  await page.locator('#example-language').selectOption(lang);
  for (const mode of ['reference','gap','gap','reference']) {
   await page.locator('#example').selectOption(mode);
   await page.locator('#example').focus();
   await page.keyboard.press('Tab');
   assert.ok(await button.evaluate(el => el === document.activeElement && el.matches(':focus-visible')));
   await page.keyboard.press('Enter');
   await page.locator('#outputs article').last().waitFor();
   assert.equal(await page.locator('#outputs article').count(), 5);
   assert.ok(await button.evaluate(el => el === document.activeElement));
   const summary = await status.innerText();
   assert.ok(summary.includes(mode === 'gap' ? '4 / 5' : '5 / 5'));
   assert.equal(summary.includes(reason), mode === 'gap');
   assert.equal(await page.locator('#examples').getAttribute('lang'), lang);
   if (lang === 'en') assert.doesNotMatch(await page.locator('#outputs').innerText(), /[가-힣]/);
   assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  }
 }
}

async function checkGuide(page) {
 const start = page.locator('#guide-start');
 const heading = page.locator('#guide-heading');
 const status = page.locator('#examples').getByRole('status');
 const next = page.locator('#guide-next');
 const previous = page.locator('#guide-prev');
 const language = page.locator('#example-language');
 const focused = locator => locator.evaluate(el => el === document.activeElement);
 await page.locator('#example').selectOption('gap');
 for (const lang of ['en', 'ko']) {
  const en = lang === 'en';
  await language.selectOption(lang);
  await page.locator('#run').focus();
  await page.keyboard.press('Tab');
  assert.ok(await focused(start));
  await page.keyboard.press('Enter');
  assert.ok(await focused(heading));
  assert.ok(await previous.isDisabled());
  await status.filter({hasText:'5 / 5'}).waitFor();
  assert.match(await page.locator('#guide-note').innerText(), en ? /denominator/ : /분모/);
  await page.keyboard.press('Tab');
  assert.ok(await focused(next));
  await page.keyboard.press('Enter');
  await status.filter({hasText:en ? 'probe contact unconfirmed' : '탐침 접촉 미확인'}).waitFor();
  const gap = await status.innerText();
  assert.match(gap, /4 \/ 5/);
  await language.selectOption(en ? 'ko' : 'en');
  await status.filter({hasText:en ? '탐침 접촉 미확인' : 'probe contact unconfirmed'}).waitFor();
  assert.match(await heading.innerText(), /^2 \/ 3/);
  await language.selectOption(lang);
  await status.filter({hasText:gap}).waitFor();
  await previous.press('Enter');
  await status.filter({hasText:'5 / 5'}).waitFor();
  await next.press('Enter');
  await status.filter({hasText:gap}).waitFor();
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1));
  await next.press('Enter');
  assert.match(await heading.innerText(), /^3 \/ 3/);
  assert.match(await page.locator('#guide-note').innerText(), en ? /reviewer/ : /담당자/);
  assert.match(await status.innerText(), en ? /not been evaluated/ : /평가하지 않았/);
  assert.equal(await next.innerText(), en ? 'Restart' : '다시 시작');
  await next.press('Enter');
  await status.filter({hasText:'5 / 5'}).waitFor();
  await page.locator('#guide-exit').press('Enter');
  assert.ok(await focused(start));
  assert.ok(await heading.isHidden());
  assert.equal(await page.locator('#example').inputValue(), 'gap');
  await page.locator('#run').press('Enter');
  await status.filter({hasText:gap}).waitFor();
  assert.equal(await page.locator('#outputs article').count(), 5);
  assert.equal(await status.count(), 1);
  assert.match(await page.locator('#review-summary').innerText(), /전체 오답 3개 중 재검토 목록에 포함된 오답은 ① 종합 점수 차이 1개, ② 일대일 최소 점수 차이 2개, ③ 정상 예측 검토 유지 \+ ② 2개/);
 }
 await page.locator('#example').selectOption('reference');
}

async function guideFaultChecks(browser) {
 const page = await browser.newPage();
 let release;
 const gate = new Promise(resolve => { release = resolve; });

 try {
  await page.route('**/probe/model.mjs', async route => {
   await gate;
   await route.fulfill({status:404,body:'Synthetic missing module'});
  });
  await page.goto(new URL('/research-hub/index.html#examples',base).href);
  const requested = page.waitForRequest(req => req.url().endsWith('/probe/model.mjs'));
  await page.locator('#guide-start').click();
  await requested;
  await page.locator('#guide-next').click();
  await page.locator('#example-language').selectOption('en');
  assert.match(await page.locator('#examples').getByRole('status').innerText(), /Running/);
  await page.locator('#guide-exit').click();
  const response = page.waitForResponse(res => res.url().endsWith('/probe/model.mjs'));
  release();
  await response;
  // Wait for the previously started module promises to settle in the browser.
  await page.evaluate(async () => {
   await import('/probe/model.mjs').catch(() => {});
   await new Promise(resolve => setTimeout(resolve, 0));
  });
  assert.equal(await page.locator('#examples').getByRole('status').innerText(), 'Not run');
  assert.equal(await page.locator('#outputs article').count(), 0);
  await page.locator('#guide-start').click();
  await page.locator('#examples').getByRole('status').filter({hasText:'Module result unavailable'}).waitFor();
  assert.equal(await page.locator('#guide-note').innerText(), '');
  assert.doesNotMatch(await page.locator('#examples').getByRole('status').innerText(), /5 \/ 5|4 \/ 5/);
 } finally { release(); await page.close(); }
}

async function checkLabControls(page,route){
 const read=id=>page.locator('#'+id).innerText();
 const select=async v=>page.locator('#scenario').selectOption(v);
 const equal=async (id,value)=>assert.equal((await read(id)).trim(),String(value),route+' '+id);
 if(route==='nand'){
  const label='중복 / Ambiguous';
  for(const mode of ['nominal','narrow','missing','duplicate','invalid','nominal']){
   await select(mode);
   const expected=[['0','120','116'],['500','112','110'],['1000','104','104'],['1500','96','98'],['2000','88','92']];
   if(mode==='narrow')expected[2][1]='60';
   if(mode==='duplicate')expected[1]=['500',label,label];
   if(mode==='missing'||mode==='invalid')expected[2]=['1000','—','—'];
   const complete=mode==='nominal'||mode==='narrow';
   await equal('coverage',complete?'5 / 5':'4 / 5');
   await equal('min',complete?(mode==='narrow'?'60':'88'):'—');
   await equal('ratio',complete?(mode==='narrow'?'33.333':'22.727'):'—');
   await equal('x',complete?'32':'—');await equal('y',complete?'24':'—');
   assert.match(await read('status'),complete?/계산 완료/:/보류/);
   if(!complete)await equal('status','요약 보류 / Withheld — '+(mode==='missing'?'깊이 누락':'잘못된 값 또는 중복'));
   const rows=await page.locator('#rows tr').evaluateAll(trs=>trs.map(tr=>Array.from(tr.cells,td=>td.innerText.trim())));
   assert.deepEqual(rows,expected,'nand '+mode+' table');
   const texts=await page.locator('#profile text').allTextContents();
   const labels=['X axis','Y axis',...expected.flatMap(([depth,x,y])=>[depth+' nm',x,y])];
   assert.deepEqual(texts.map(value=>value.trim()),labels,'nand '+mode+' profile labels');
   if(mode==='duplicate'){
    const pair=await page.locator('#profile text[y="120"]').allTextContents();
    assert.deepEqual(pair.map(value=>value.trim()),[label,label],'nand duplicate profile row');
   }
   const bars=await page.locator('#profile rect').evaluateAll(rects=>rects.map(rect=>['x','y','width'].map(key=>rect.getAttribute(key))));
   const plannedBars=[];
   for(const [i,[,x,y]] of expected.entries()){
    if(x===label||x==='—')continue;
    const top=String(40+i*50);
    plannedBars.push(['100',top,x],['250',top,y]);
   }
   assert.deepEqual(bars,plannedBars,'nand '+mode+' profile bars');
  }
  return 6;
 }
 if(route==='probe'){
  const valid=new Set(['valid','mixed_units','reverse_valid']);
  const modes=['valid','mixed_units','unknown_unit','contact_unknown','compliance','duplicate','wrong_direction','foreign_device','late_record','missing_point','reverse_valid'];
  for(const mode of modes){
   await select(mode);await equal('planned',5);await equal('received',mode==='duplicate'?6:mode==='missing_point'?4:5);await equal('eligible',valid.has(mode)?5:4);await equal('withheld',valid.has(mode)?0:1);await equal('segments',valid.has(mode)?'4 / 4':'2 / 4');
   assert.equal(await page.locator('#rows tr').count(),5);
   assert.equal(await page.locator('#curve circle').count(),valid.has(mode)?5:4);
   assert.equal(await page.locator('#curve line').count(),valid.has(mode)?6:4);
   if(!valid.has(mode))assert.equal(await page.locator('#rows tr').nth(2).locator('td').nth(5).innerText(),'—');
   if(mode==='mixed_units'){assert.equal(await page.locator('#rows tr').nth(2).locator('td').nth(5).innerText(),'4');assert.equal(await page.locator('#rows tr').nth(2).locator('td').nth(4).innerText(),'1');}
  }
  await select('valid');await equal('eligible',5);assert.equal(await page.locator('#rows tr').first().locator('td').nth(5).innerText(),'0');return 12;
 }
 if(route==='lam9600'){
  for(const [mode,n,k,b,c,rows] of [['sensor',126,15,'9 / 20','8 / 20',3],['early',84,10,'4 / 11','6 / 11',2]]){
   await page.locator('#experiment').selectOption(mode);await equal('n',n);await equal('budget',k);await equal('baseline',b);await equal('candidate',c);assert.equal(await page.locator('#rows tr').count(),rows);
  }
  const baseHits=[1,1,2,2,2,3,3,3],candidateHits={gain:[1,2,3,3,3,3,3,3],loss:[0,0,0,0,0,1,2,3],tie:baseHits};
  for(const mode of ['gain','loss','tie']){
   await select(mode);await page.locator('#k').press('Home');
   for(let k=1;k<=8;k++){
    if(k>1)await page.locator('#k').press('ArrowRight');
    await equal('s-base',baseHits[k-1]+' / 3');await equal('s-candidate',candidateHits[mode][k-1]+' / 3');
    const groups=await Promise.all(['both','candidateOnly','baselineOnly','neither'].map(read));assert.ok(groups.every(x=>/^\d+$/.test(x)));assert.equal(groups.map(Number).reduce((a,b)=>a+b,0),3);
    assert.equal(await page.locator('#synthetic-rows tr').count(),8);
   }
  }
  await page.locator('#experiment').selectOption('sensor');await equal('baseline','9 / 20');return 27;
 }
 return 0;
}

(async()=>{const browser=await chromium.launch({headless:true,executablePath:process.env.FABGUARD_BROWSER_PATH});const report=[];try{for(const width of [1366,390,360]){const context=await browser.newContext({viewport:{width,height:900}});await context.route('**/*',r=>new URL(r.request().url()).origin===base.origin?r.continue():r.abort());const page=await context.newPage();const errors=[];page.on('pageerror',e=>errors.push(e.message));await page.goto(new URL('/#summary',base).href);await page.locator('.cc-more summary').click();await page.locator('.cc-more a[href="/research-hub/index.html"]').click();await page.waitForURL('**/research-hub/index.html');await checkExampleReplay(page);await checkGuide(page);await page.locator('#recorded article').first().waitFor();assert.equal(await page.locator('#recorded article').count(),2);assert.match(await page.locator('#recorded').innerText(),/126장/);assert.match(await page.locator('#recorded').innerText(),/84장/);assert.match(await page.locator('#recorded article').nth(1).innerText(),/평균 정밀도\(AP\) 0\.525 → 0\.398 하락/);await page.locator('#run').click();await page.locator('#outputs article').last().waitFor();assert.equal(await page.locator('#outputs [data-state="descriptive"]').count(),5);await page.locator('#example').selectOption('gap');assert.equal(await page.locator('#outputs article').count(),0);await page.locator('#run').click();await page.locator('#outputs [data-state="withheld"]').first().waitFor();assert.equal(await page.locator('#outputs [data-state="withheld"]').count(),4);assert.equal(await page.locator('#outputs [data-state="descriptive"]').count(),1);assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1));await page.screenshot({path:path.join(out,'hub-'+width+'.png'),fullPage:true});let directCases=0;for(const route of ['probe','tft','afm','nand','lam9600']){const href='/'+route+'/index.html';await page.locator('section article a[href="'+href+'"]').first().click();await page.waitForURL('**'+href);assert.ok((await page.locator('h1').innerText()).length>0);directCases+=await checkLabControls(page,route);assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),route+' horizontal overflow');await page.getByRole('link',{name:'통합 연구실로 돌아가기',exact:true}).click();await page.waitForURL('**/research-hub/index.html');await page.locator('#run').click();await page.locator('#outputs article').last().waitFor();}assert.deepEqual(errors,[]);report.push({width,links:5,reference:5,withheld:4,directCases,guideLanguages:2});await context.close();}await guideFaultChecks(browser);report.push({faults:await faultChecks(browser),guideFailureAndCancellation:true});}finally{await browser.close();fs.writeFileSync(path.join(out,'report.json'),JSON.stringify(report,null,2));}console.log(JSON.stringify(report));})().catch(e=>{console.error(e);process.exitCode=1;});