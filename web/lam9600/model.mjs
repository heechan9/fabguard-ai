/* Frozen aggregate transcription from public draft #263; synthetic exercise is separate. */
const experiments={
  "sensor": {
    "label": "장비 센서 vs 장비 + OES",
    "baseline": "장비 센서",
    "candidate": "장비 + OES",
    "rows": [
      {
        "batch": "29",
        "n": 42,
        "positive": 8,
        "k": 5,
        "baseline": 4,
        "candidate": 4
      },
      {
        "batch": "31",
        "n": 43,
        "positive": 6,
        "k": 5,
        "baseline": 3,
        "candidate": 2
      },
      {
        "batch": "33",
        "n": 41,
        "positive": 6,
        "k": 5,
        "baseline": 2,
        "candidate": 2
      }
    ]
  },
  "early": {
    "label": "전체 기록 vs 초기 20회 관측",
    "baseline": "전체 기록",
    "candidate": "초기 20회",
    "rows": [
      {
        "batch": "31",
        "n": 41,
        "positive": 5,
        "k": 5,
        "baseline": 2,
        "candidate": 3,
        "baselineAP": 0.546,
        "candidateAP": 0.739
      },
      {
        "batch": "33",
        "n": 43,
        "positive": 6,
        "k": 5,
        "baseline": 2,
        "candidate": 3,
        "baselineAP": 0.525,
        "candidateAP": 0.398
      }
    ]
  }
};
function totals(rows){
 const out={n:0,positive:0,k:0,baseline:0,candidate:0};
 for(const r of rows){
  if(!Object.keys(out).every(k=>Number.isSafeInteger(r?.[k])&&r[k]>=0)||r.positive>r.n||r.k>r.n)throw new RangeError('inconsistent aggregate');
  // Selecting more items than the negative population forces some hits.
  const minimum=Math.max(0,r.k-(r.n-r.positive));
  const maximum=Math.min(r.k,r.positive);
  if([r.baseline,r.candidate].some(h=>h<minimum||h>maximum))throw new RangeError('inconsistent aggregate');
  for(const k of Object.keys(out)){
   out[k]+=r[k];
   if(!Number.isSafeInteger(out[k]))throw new RangeError('unsafe aggregate sum');
  }
 }
 return {...out,delta:out.candidate-out.baseline,baselineMissed:out.positive-out.baseline,candidateMissed:out.positive-out.candidate};
}

function fixture(mode){
 const ids=['A','B','C','D','E','F','G','H'];
 const labels=[true,false,true,false,false,true,false,false];
 const b=[8,7,6,5,4,3,2,1];
 const c={gain:[8,3,7,2,1,6,5,4],loss:[2,8,3,7,6,1,5,4],tie:[8,7,6,5,4,3,2,1]}[mode];
 if(!Array.isArray(c))throw new RangeError('unknown fixture');
 return ids.map((id,i)=>({id,positive:labels[i],baseline:b[i],candidate:c[i]}));
}

function compare(rows,k){
 if(!Array.isArray(rows)||rows.length!==8||!Number.isInteger(k)||k<1||k>8||!Array.from({length:8},(_,i)=>Object.hasOwn(rows,i)).every(Boolean)||new Set(rows.map(r=>r?.id)).size!==8||rows.some(r=>typeof r?.id!=='string'||typeof r.positive!=='boolean'||!Number.isFinite(r.baseline)||!Number.isFinite(r.candidate)))throw new RangeError('invalid synthetic comparison');
 const order=key=>[...rows].sort((a,b)=>b[key]-a[key]||(a.id<b.id?-1:a.id>b.id?1:0)).slice(0,k);
 const baseline=order('baseline'),candidate=order('candidate'),b=new Set(baseline.map(r=>r.id)),c=new Set(candidate.map(r=>r.id));
 const groups={both:0,candidateOnly:0,baselineOnly:0,neither:0};
 for(const r of rows.filter(r=>r.positive)){const x=b.has(r.id),y=c.has(r.id);groups[x&&y?'both':y?'candidateOnly':x?'baselineOnly':'neither']++;}
 return {k,positive:rows.filter(r=>r.positive).length,baseline:baseline.map(r=>r.id),candidate:candidate.map(r=>r.id),baselineHits:groups.both+groups.baselineOnly,candidateHits:groups.both+groups.candidateOnly,groups};
}
export {experiments,totals,fixture,compare};
