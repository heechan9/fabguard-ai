import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,existsSync} from 'node:fs';
import {entries,runExamples,recordedEtch} from '../../web/research-hub/model.mjs';
import {navigationKey} from '../../web/site-shell.mjs';
test('hub calls all five existing modules and preserves independent scope',async()=>{const a=await runExamples('reference');assert.equal(a.length,5);assert.ok(a.every(r=>r.state==='descriptive'));assert.match(a[0].detail,/5 \/ 5/);assert.match(a[1].detail,/3.250 nA, PCHIP 1.539 nA/);assert.match(a[2].detail,/1.500 nm; ROI 차이 RMS 3.000 nm/);assert.match(a[3].detail,/88.000 nm/);assert.match(a[4].detail,/2 \/ 3 → 3 \/ 3/);});
test('withholding and deterioration are separate and no global decision is returned',async()=>{const a=await runExamples('gap');assert.deepEqual(a.map(r=>r.state),['withheld','withheld','withheld','withheld','descriptive']);assert.match(a[0].detail,/4 \/ 5/);assert.match(a[1].detail,/0 \/ 2/);assert.match(a[2].detail,/ROI 보류/);assert.match(a[3].detail,/4 \/ 5/);assert.match(a[4].detail,/2 \/ 3 → 0 \/ 3/);assert.ok(a.every(r=>Object.keys(r).sort().join(',')==='detail,id,state'));await assert.rejects(runExamples('other'),RangeError);});
test('module failure remains isolated and recorded failure never fabricates counts',async()=>{const loads={probe:()=>import('../../web/probe/model.mjs'),tft:()=>{throw Error('404')},afm:()=>import('../../web/afm/model.mjs'),nand:()=>import('../../web/nand/model.mjs'),lam:()=>import('../../web/lam9600/model.mjs')};const a=await runExamples('reference',loads);assert.deepEqual(a.map(r=>r.state),['descriptive','unavailable','descriptive','descriptive','descriptive']);assert.equal(await recordedEtch(()=>{throw Error('404')}),null);});
test('recorded aggregates preserve separate cohorts and budgets',async()=>{const r=await recordedEtch();assert.equal(r.sensor.n,126);assert.equal(r.sensor.k,15);assert.equal(r.sensor.baseline,9);assert.equal(r.sensor.candidate,8);assert.equal(r.early.n,84);assert.equal(r.early.k,10);assert.equal(r.early.baseline,4);assert.equal(r.early.candidate,6);assert.deepEqual(r.earlyBatch33AP,{baseline:0.525,candidate:0.398});const mod=await import('../../web/lam9600/model.mjs');const rows=mod.experiments.early.rows.map(row=>row.batch==='33'?{...row,candidateAP:0.410}:row);assert.equal(await recordedEtch(async()=>({...mod,experiments:{...mod.experiments,early:{...mod.experiments.early,rows}}})),null);});
test('static hub navigation and source files exist without scripts',()=>{const html=readFileSync(new URL('../../web/research-hub/index.html',import.meta.url),'utf8');const home=readFileSync(new URL('../../web/index.html',import.meta.url),'utf8');for(const e of entries){assert.ok(html.includes('href="'+e.path+'"'));const lab=new URL('../../web'+e.path,import.meta.url);assert.ok(existsSync(lab));assert.match(readFileSync(lab,'utf8'),/<a href="\/research-hub\/index\.html">통합 연구실로 돌아가기<\/a>/);}assert.match(home,/href="\/research-hub\/index.html"/);assert.equal(navigationKey('/research-hub/index.html'),'researchHub');assert.match(html,/connect-src 'none'/);assert.match(html,/동일 소자·웨이퍼·LOT가 아닙니다/);});

test('unsettled or late module cannot indefinitely block independent results',async()=>{
 const loads={probe:()=>import('../../web/probe/model.mjs'),tft:()=>new Promise(()=>{}),afm:()=>import('../../web/afm/model.mjs'),nand:()=>import('../../web/nand/model.mjs'),lam:()=>import('../../web/lam9600/model.mjs')};
 // Warm the working modules; the short test deadline exercises only the injected hang.
 await Promise.all(Object.entries(loads).filter(([k])=>k!=='tft').map(([,load])=>load()));
 const a=await runExamples('reference',loads,200);
 assert.deepEqual(a.map(r=>r.state),['descriptive','unavailable','descriptive','descriptive','descriptive']);
 assert.equal(await recordedEtch(()=>new Promise(()=>{}),20),null);
 let finish;const late=new Promise(resolve=>{finish=resolve;});
 const b=await runExamples('reference',{...loads,tft:()=>late},200);
 assert.equal(b[1].state,'unavailable');finish(await import('../../web/tft/model.mjs'));
 await Promise.resolve();assert.equal(b[1].state,'unavailable');
});
test('changed historical aggregate counts are not silently displayed as pinned evidence',async()=>{
 const m=await import('../../web/lam9600/model.mjs');
 assert.equal(await recordedEtch(async()=>({...m,totals:rows=>({...m.totals(rows),baseline:0})})),null);
});
