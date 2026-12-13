// Composition of independent existing research modules. No shared specimen or operational decision.
export const entries=Object.freeze([
 Object.freeze({id:'probe',name:'프로브스테이션',path:'/probe/index.html',kind:'synthetic',unit:'계획 측정점'}),
 Object.freeze({id:'tft',name:'TFT 곡선 복원',path:'/tft/index.html',kind:'synthetic',unit:'가린 측정점'}),
 Object.freeze({id:'afm',name:'AFM 표면 비교',path:'/afm/index.html',kind:'synthetic',unit:'계획 격자점'}),
 Object.freeze({id:'nand',name:'3D NAND 채널홀',path:'/nand/index.html',kind:'synthetic',unit:'계획 깊이'}),
 Object.freeze({id:'lam',name:'LAM 9600 식각',path:'/lam9600/index.html',kind:'synthetic',unit:'가상 이상 건'})
]);
const loaders={probe:()=>import('../probe/model.mjs'),tft:()=>import('../tft/model.mjs'),afm:()=>import('../afm/model.mjs'),nand:()=>import('../nand/model.mjs'),lam:()=>import('../lam9600/model.mjs')};
function result(id,state,detail){if(!['descriptive','withheld','unavailable'].includes(state))throw Error('invalid state');return {id,state,detail};}
const fmt=x=>{if(!Number.isFinite(x))throw Error('missing metric');return x.toFixed(3);};
// Bound asynchronous module loading; cannot preempt synchronous computation.
const DEFAULT_LOAD_MS=5000;
function boundedLoad(load,ms){
 if(typeof load!=='function'||!Number.isInteger(ms)||ms<1||ms>30000)throw RangeError('invalid module loader or deadline');
 let timer;
 return Promise.race([
  Promise.resolve().then(load),
  new Promise((_,reject)=>{timer=setTimeout(()=>reject(Error('module load deadline')),ms);})
 ]).finally(()=>clearTimeout(timer));
}
export async function runExamples(mode,load=loaders,loadMs=DEFAULT_LOAD_MS,language='ko'){
 const en=language==='en';
 if(!['reference','gap'].includes(mode))throw RangeError('unknown example mode');
 const held=mode==='gap';
 return Promise.all(entries.map(async e=>{
  try{
   const m=await boundedLoad(load[e.id],loadMs);
   switch(e.id){
    case 'probe':{const r=m.audit(m.fixture(held?'contact_unknown':'valid'));if(!Number.isInteger(r.eligible)||r.planned!==5)throw Error('probe contract');const contact=r.rows.some(row=>row.state==='withheld'&&row.reason==='contact_unverified');
     const counts=en?`${r.eligible} / ${r.planned} planned points eligible; ${r.withheld} withheld`:`${r.eligible} / ${r.planned}점 근거 충족; ${r.withheld}점 보류`;
     const reason=contact?(en?' (probe contact unconfirmed)':' (탐침 접촉 미확인)'):'';
     return result(e.id,r.state==='reviewable'?'descriptive':'withheld',counts+reason);}
    case 'tft':{const r=m.reconstruct(held?0:12,held?2:4).filter(x=>x.gap>0);const ok=r.filter(x=>x.status==='reconstructed');if(r.length!==(held?2:4))throw Error('TFT contract');if(!ok.length)return result(e.id,'withheld',en?`0 / ${r.length} points reconstructed; endpoints withheld`:'0 / '+r.length+'점 복원; 끝단 보류');const mae=key=>ok.reduce((s,x)=>s+Math.abs(x[key]-x.reference),0)/ok.length;return result(e.id,ok.length===r.length?'descriptive':'withheld',ok.length+' / '+r.length+(en?' points reconstructed; linear MAE ':'점 복원; 선형 MAE ')+fmt(mae('linear'))+' nA, PCHIP '+fmt(mae('pchip'))+' nA');}
    case 'afm':{const r=m.analyze(m.makePair('localized',held?'missing':'declared'));if(r.planned!==48||!r.roi)throw Error('AFM contract');if(!r.summary)return result(e.id,'withheld',en?'Surface comparison withheld':'전체 비교 보류');return result(e.id,r.roi.status==='withheld'?'withheld':'descriptive',(en?'Whole-surface RMS difference ':'전체 차이 RMS ')+fmt(r.summary.overallRMS)+' nm; '+(r.summary.regionRMS===null?(en?'ROI withheld':'ROI 보류'):(en?'ROI RMS difference ':'ROI 차이 RMS ')+fmt(r.summary.regionRMS)+' nm'));}
    case 'nand':{const r=m.analyze(m.fixture(held?'missing':'nominal'));if(r.planned!==5)throw Error('NAND contract');return result(e.id,r.summary?'descriptive':'withheld',r.matched+' / '+r.planned+(en?' depths observed; ':'깊이 관측; ')+(r.summary?(en?'minimum observed axis ':'관측 최소 축 ')+fmt(r.summary.minObservedAxis)+' nm':(en?'geometry summary withheld':'형상 요약 보류')));}
    case 'lam':{const r=m.compare(m.fixture(held?'loss':'gain'),3);if(r.k!==3||r.positive!==3)throw Error('LAM synthetic contract');return result(e.id,'descriptive',(en?'3 synthetic inspections per method: ':'가상 3건씩 점검: ')+r.baselineHits+' / 3 → '+r.candidateHits+(en?' / 3 detected; synthetic comparison only':' / 3 포착; 운영 채택 판단 아님'));}
   }
   throw Error('unknown module');
  }catch{return result(e.id,'unavailable',en?'Module result unavailable. The other labs run independently.':'이 모듈 결과를 확인할 수 없습니다. 다른 모듈과 별개로 보류합니다.');}
 }));
}
export async function recordedEtch(load=loaders.lam,loadMs=DEFAULT_LOAD_MS){
 try{const m=await boundedLoad(load,loadMs);const a=m.totals(m.experiments.sensor.rows),b=m.totals(m.experiments.early.rows);if(a.n!==126||a.positive!==20||a.k!==15||a.baseline!==9||a.candidate!==8||b.n!==84||b.positive!==11||b.k!==10||b.baseline!==4||b.candidate!==6)throw Error('recorded contract');const batch33=m.experiments.early.rows.find(r=>r.batch==='33');if(batch33?.baselineAP!==0.525||batch33?.candidateAP!==0.398)throw Error('recorded AP contract');return {sensor:a,early:b,earlyBatch33AP:{baseline:batch33.baselineAP,candidate:batch33.candidateAP}};}catch{return null;}
}
