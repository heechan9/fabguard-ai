import test from 'node:test';
import assert from 'node:assert/strict';
import {fixture,audit} from '../../web/probe/model.mjs';

test('only literal unit strings can establish a probe reading',()=>{
 for(const mode of ['valid','reverse_valid']){
  for(const [key,unit] of [['currentUnit','nA'],['voltageUnit','V']]){
   for(const bad of [[unit],[[unit]],{toString:null},null,{},1,true]){
    const x=fixture(mode);
    x.records[2][key]=bad;
    const y=audit(JSON.parse(JSON.stringify(x)));
    assert.equal(y.state,'withheld');
    assert.equal(y.eligible,4);
    assert.equal(y.rows[2].reason,'unit_unverified');
    assert.equal(y.rows[2].currentNA,null);
    assert.equal(y.rows[2].voltageV,null);
    assert.equal(y.segments.filter(s=>s.state==='eligible').length,2);
   }
  }
 }
});
test('overflow at the planned voltage is a value error, and voltage mismatch stays distinct',()=>{
 for(const mode of ['valid','reverse_valid']){
  for(const currentUnit of ['A','mA','uA']){
   for(const current of [Number.MAX_VALUE,-Number.MAX_VALUE]){
    const x=fixture(mode);
    Object.assign(x.records[2],{current,currentUnit});
    const y=audit(x);
    assert.equal(y.state,'withheld');
    assert.equal(y.rows[2].reason,'invalid_value');
    assert.equal(y.rows[2].currentNA,null);
   }
  }
  const x=fixture(mode);
  Object.assign(x.records[2],{current:1e300,currentUnit:'A'});
  assert.equal(audit(x).rows[2].reason,'invalid_value');
  Object.assign(x.records[2],{current:1e-9,voltage:1.1});
  assert.equal(audit(x).rows[2].reason,'voltage_mismatch');
  x.records[2].voltage=1;
  assert.equal(audit(x).rows[2].currentNA,1);
 }
});
