import test from 'node:test';
import assert from 'node:assert/strict';
import {totals} from '../../web/lam9600/model.mjs';

test('both hit counts must be attainable by sampling k distinct items',()=>{
 // Independent oracle enumerates every subset with the requested size.
 for(let n=0;n<=8;n++){
  for(let positive=0;positive<=n;positive++){
   const feasible=Array.from({length:n+1},()=>new Set());
   for(let mask=0;mask<2**n;mask++){
    let k=0,hits=0;
    for(let i=0;i<n;i++)if(mask & (1<<i)){k++;if(i<positive)hits++;}
    feasible[k].add(hits);
   }
   for(let k=0;k<=n;k++){
    for(let baseline=0;baseline<=k;baseline++){
     for(let candidate=0;candidate<=k;candidate++){
      const row={n,positive,k,baseline,candidate};
      if(feasible[k].has(baseline)&&feasible[k].has(candidate)){
       assert.equal(totals([row]).delta,candidate-baseline);
      }else{
       assert.throws(()=>totals([row]),RangeError,JSON.stringify(row));
      }
     }
    }
   }
  }
 }
});
test('missing aggregate rows and unsafe integer totals fail consistently',()=>{
 const r={n:8,positive:7,k:7,baseline:6,candidate:7};
 for(const rows of [new Array(1),[null],[{...r,n:2**53}],[{...r,n:Number.MAX_SAFE_INTEGER},r]]){
  assert.throws(()=>totals(rows),RangeError);
 }
 assert.equal(totals([r]).delta,1);
});
