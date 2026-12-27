import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fixture,analyze} from '../../web/nand/model.mjs';
test('synthetic NAND fixed observed-depth geometry and no extrapolation',()=>{const r=analyze(fixture());assert.equal(r.status,'descriptive_only');assert.equal(r.matched,5);assert.equal(r.summary.minObservedAxis,88);assert.equal(r.summary.sampledRatio,2000/88);assert.equal(r.summary.topBottomX,32);assert.equal(analyze(fixture('narrow')).summary.minObservedAxis,60);});
test('missing duplicate and invalid observations withhold summaries but retain planned depths',()=>{for(const mode of ['missing','duplicate','invalid']){const r=analyze(fixture(mode));assert.equal(r.status,'withheld');assert.equal(r.summary,null);assert.equal(r.rows.length,5);}});
test('identity not arrival order and invalid declared plan',()=>{const f=fixture();f.records.reverse();assert.deepEqual(analyze(f),analyze(fixture()));f.depths.pop();assert.equal(analyze(f).summary,null);assert.throws(()=>fixture('real'),RangeError);});
test('page is local synthetic only and no operational claim',()=>{const html=readFileSync(new URL('../../web/nand/index.html',import.meta.url),'utf8');assert.match(html,/connect-src 'none'/);assert.match(html,/합성 예제 전용/);assert.match(html,/추정하지 않습니다/);assert.doesNotMatch(readFileSync(new URL('../../web/nand/lab.mjs',import.meta.url),'utf8'),/fetch\(|XMLHttpRequest|WebSocket|innerHTML/);});

test('sparse planned depth and conflicting duplicates fail closed',()=>{for(let i=0;i<5;i++){const f=fixture();delete f.depths[i];assert.equal(analyze(f).reason,'plan_invalid');for(const badX of [false,true]){const d=fixture();d.records.push({...d.records[i],x:badX?0:d.records[i].x+9});const a=analyze(d);assert.equal(a.status,'withheld');assert.equal(a.matched,4);assert.deepEqual(a.rows[i],{depth:d.depths[i],x:null,y:null,ambiguous:true});assert.deepEqual(analyze({...d,records:[...d.records].reverse()}),a);}}});
