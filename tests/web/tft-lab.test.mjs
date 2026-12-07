import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {fixture,reconstruct} from '../../web/tft/model.mjs';
test('default synthetic window agrees with published Python example to shown precision',()=>{const rows=reconstruct(12,4).slice(12,16);for(let i=0;i<4;i++){assert.ok(Math.abs(rows[i].linear-[50.8,54.6,58.4,62.2][i])<.0006);assert.ok(Math.abs(rows[i].pchip-[49.605,52.634,56.259,60.657][i])<.0006);}assert.equal(rows[1].band,'0 ≤ V < 1');assert.equal(rows[2].band,'V ≥ 1');});
test('all 325 valid windows preserve rows, conceal masked currents, and withhold unsupported points',()=>{let n=0;for(let s=0;s<25;s++)for(let l=1;l<=25-s;l++){const rows=reconstruct(s,l),changed=fixture();for(let i=s;i<s+l;i++)changed[i].current+=100000;const altered=reconstruct(s,l,changed);assert.equal(rows.length,25);assert.equal(rows.filter(r=>r.gap>0).length,l);for(const r of rows){assert.equal(r.linear,altered[r.index].linear);assert.equal(r.pchip,altered[r.index].pchip);if(r.status==='withheld')assert.deepEqual([r.available,r.linear,r.pchip],[null,null,null]);if(r.gap>0)assert.equal(r.available,null);if(r.status==='observed')assert.equal(r.reference,null);if(r.status==='reconstructed')assert.ok(Number.isFinite(r.pchip));}n++;}assert.equal(n,325);});
test('boundaries, invalid inputs and zero-voltage-band boundary',()=>{assert.equal(reconstruct(0,2)[0].reason,'edge');assert.equal(reconstruct(19,2)[19].reason,'unknown_voltage');assert.equal(reconstruct(18,2)[19].reason,'unknown_voltage');assert.equal(reconstruct(12,4)[20].reason,'unknown_voltage');for(const args of [[0,0],[-1,2],[24,2],[NaN,2],[1,1.5]])assert.throws(()=>reconstruct(...args),RangeError);});
test('standalone local-only lab has a homepage entry and explicit research boundary',()=>{const read=p=>readFileSync(new URL(p,import.meta.url),'utf8');const html=read('../../web/tft/index.html');assert.match(html,/connect-src 'none'/);assert.match(html,/합성 예제 전용/);assert.match(html,/id="rows"/);assert.match(read('../../web/index.html'),/href="\/tft\/index.html"/);assert.doesNotMatch(read('../../web/tft/lab.mjs'),/fetch\(|XMLHttpRequest|WebSocket|innerHTML/);});

test('home More screens menu opens the TFT lab in either language', async () => {
  const home = readFileSync(new URL('../../web/index.html', import.meta.url), 'utf8');
  const more = home.match(/<details class="cc-more">([\s\S]*?)<\/details>/)?.[1];
  assert.ok(more);
  const href = more.match(/href="([^"]+)"[^>]*>TFT 합성 곡선 연구실<\/a>/)?.[1];
  assert.equal(href, '/tft/index.html');
  const {navigationHref, navigationKey} = await import('../../web/site-shell.mjs');
  assert.equal(navigationKey(href), 'tft');
  for (const language of ['ko', 'en']) {
    assert.equal(navigationHref(href, language), href);
  }
});
