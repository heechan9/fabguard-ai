import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {makePair,analyze} from '../../web/afm/model.mjs';
test('AFM synthetic cases separate whole-scan and prespecified step-region difference',()=>{for(const [scenario,expected] of Object.entries({agree:[0,0,12,12],localized:[.75,3,12,10.5],offset:[2,2,12,12]})){const r=analyze(makePair(scenario)),s=r.summary;assert.equal(r.status,'descriptive_only');assert.equal(r.matched,48);assert.equal(s.regionN,12);assert.deepEqual([s.overallMAE,s.regionMAE,s.traceStep,s.retraceStep],expected);}});
test('AFM incomplete and mismatched grid withhold metrics and preserve planned coordinates',()=>{for(const scenario of ['missing','mismatch']){const r=analyze(makePair(scenario));assert.equal(r.status,'withheld');assert.equal(r.summary,null);assert.equal(r.points.length,48);assert.equal(r.matched,47);assert.ok(r.points.every(p=>p.difference===null));}});
test('AFM pairing is by coordinates, not arrival order; invalid values and duplicates withhold',()=>{const pair=makePair('localized');pair.retrace.reverse();assert.equal(analyze(pair).summary.regionMAE,3);pair.retrace.push({...pair.retrace[0]});assert.equal(analyze(pair).status,'withheld');const invalid=makePair('agree');invalid.trace[0].z=NaN;assert.equal(analyze(invalid).status,'withheld');assert.throws(()=>makePair('real'),RangeError);});
test('AFM public page stays fictional, local-only and linked from home and TFT',()=>{const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');assert.match(read('../../web/afm/index.html'),/connect-src 'none'/);assert.match(read('../../web/afm/index.html'),/합성 예제 전용/);assert.match(read('../../web/index.html'),/href="\/afm\/index.html"/);assert.match(read('../../web/tft/index.html'),/href="\/afm\/index.html"/);assert.doesNotMatch(read('../../web/afm/lab.mjs'),/fetch\(|XMLHttpRequest|WebSocket|innerHTML/);});

const near=(a,b)=>assert.ok(Math.abs(a-b)<1e-12,`${a} != ${b}`);
test('paired difference RMS is distinct from MAE and mean-centered surface roughness',()=>{
  for(const [scenario,expected] of Object.entries({agree:[0,0],localized:[1.5,3],offset:[2,2]})){
    const r=analyze(makePair(scenario));
    near(r.summary.overallRMS,expected[0]);near(r.summary.regionRMS,expected[1]);
    assert.equal(r.roi.planned,12);assert.equal(r.roi.matched,12);
  }
  const pair=makePair('offset'),centered=scan=>{
    const mean=scan.reduce((s,p)=>s+p.z,0)/scan.length;
    return Math.sqrt(scan.reduce((s,p)=>s+(p.z-mean)**2,0)/scan.length);
  };
  near(centered(pair.trace),centered(pair.retrace));
  near(analyze(pair).summary.overallRMS,2);
  const local=analyze(makePair('localized'));
  assert.equal(local.summary.overallMAE,.75);near(local.summary.overallRMS,1.5);
});
test('absent, malformed and out-of-grid ROI withhold local metrics and do not infer coordinates',()=>{
  for(const mode of ['missing','outside']){
    const r=analyze(makePair('localized',mode));
    assert.equal(r.status,'descriptive_only');assert.equal(r.roi.status,'withheld');
    assert.equal(r.roi.planned,null);assert.equal(r.roi.matched,null);
    near(r.summary.overallRMS,1.5);
    for(const k of ['regionMAE','regionRMS','regionN','traceStep','retraceStep'])assert.equal(r.summary[k],null);
    assert.ok(r.points.every(p=>p.stepRegion===null));
  }
  for(const roi of [undefined,{}, {xMin:4,xMax:3,yMin:0,yMax:5},{xMin:3.5,xMax:4,yMin:0,yMax:5},{xMin:3,xMax:4,yMin:-1,yMax:5},{xMin:3,xMax:4,yMin:0,yMax:6}]){
    const pair=makePair('agree');pair.roi=roi;const r=analyze(pair);
    assert.equal(r.roi.status,'withheld');assert.equal(r.summary.regionRMS,null);
  }
  const pair=makePair('localized');pair.roi={xMin:0,xMax:0,yMin:0,yMax:0};
  const one=analyze(pair);assert.equal(one.roi.planned,1);assert.equal(one.summary.regionRMS,0);
});
test('scan failures block both overall and ROI metrics regardless of ROI declaration',()=>{
  for(const scenario of ['missing','mismatch'])for(const roi of ['declared','missing','outside']){
    const r=analyze(makePair(scenario,roi));
    assert.equal(r.summary,null);assert.equal(r.roi.status,'withheld');assert.ok(r.points.every(p=>p.difference===null));
  }
  const extreme=makePair('agree');extreme.trace[0].z=-Number.MAX_VALUE;extreme.retrace[0].z=Number.MAX_VALUE;
  assert.equal(analyze(extreme).summary,null);
});
test('ROI and paired RMS controls have explicit markup and no automatic classification',()=>{
  const html=readFileSync(new URL('../../web/afm/index.html',import.meta.url),'utf8');
  const ui=readFileSync(new URL('../../web/afm/lab.mjs',import.meta.url),'utf8');
  for(const id of ['roi-mode','roi-status','roi-coverage','overall-rms','region-rms'])assert.ok(html.includes('id="'+id+'"'));
  assert.match(html,/차이 RMS는 각 표면/);assert.match(html,/자동 추정하거나 합격·불합격을 판정하지 않습니다/);
  assert.match(ui,/p.stepRegion===null\?'ROI 미정'/);
});

test('AFM reader wording distinguishes paired difference RMS, areal Sq and profile Rq',()=>{
  const html=readFileSync(new URL('../../web/afm/index.html',import.meta.url),'utf8');
  assert.match(html,/차이 RMS는 각 표면에서 평균 높이를 뺀 2차원 면적 RMS 높이\(Sq\)가 아닙니다/);
  assert.match(html,/Rq는 1차원 프로파일의 RMS 거칠기 기호/);
  assert.match(html,/이 화면은 Sq나 Rq 자체를 계산하지 않습니다/);
});
