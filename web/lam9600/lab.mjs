import {experiments,totals,fixture,compare} from './model.mjs';
const $=id=>document.getElementById(id);
function cellRow(target,values){const tr=document.createElement('tr');for(const value of values){const td=document.createElement('td');td.textContent=String(value);tr.append(td);}target.append(tr);}
function add(svg,tag,attrs,text){const el=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,String(v));if(text!==undefined)el.textContent=text;svg.append(el);}
function renderAggregate(){
 const key=$('experiment').value,d=experiments[key],t=totals(d.rows);
 $('scope').textContent=key==='sensor'?'126장 일치 자료 · 장비 129장 중 광센서와 일치하지 않은 3장 제외 · 다른 차수 정상 기준 · 차수당 5장':'84장 비교 · 차수 31에서 2장 보류(의도적 이상 1장 포함) · 앞 번호 차수 정상 기준 · 차수당 5장';
 for(const [id,k] of [['n','n'],['positive','positive'],['budget','k']])$(id).textContent=String(t[k]);
 $('baseline-label').textContent=d.baseline+' 포착';$('candidate-label').textContent=d.candidate+' 포착';$('base-col').textContent=d.baseline;$('cand-col').textContent=d.candidate;
 $('baseline').textContent=t.baseline+' / '+t.positive;$('candidate').textContent=t.candidate+' / '+t.positive;$('delta').textContent=(t.delta>0?'+':'')+t.delta;
 $('interpretation').textContent=key==='sensor'?'포착 9→8건, 미포착 11→12건. 앞 번호 차수만 사용한 별도 보조 비교는 5→5건(검사량 10장). 광센서 추가의 이득을 입증하지 못했습니다.':'포착 4→6건, 미포착 7→5건. 차수 31 AP는 상승, 33 AP는 하락했습니다. 초기 20회는 약 19.3~20.8초의 기록 범위이며 경보 시간 절감값이 아닙니다.';
 $('rows').replaceChildren();for(const r of d.rows)cellRow($('rows'),[r.batch,r.n,r.positive,r.k,r.baseline,r.candidate,r.baselineAP?.toFixed(3)??'—',r.candidateAP?.toFixed(3)??'—']);
 const svg=$('chart');svg.replaceChildren();add(svg,'text',{x:12,y:18},'● 기준 / Baseline');add(svg,'text',{x:220,y:18},'■ 비교 / Candidate');for(const [i,r] of d.rows.entries()){const y=38+i*52;add(svg,'text',{x:12,y:y+20},r.batch);for(const [j,v] of [r.baseline,r.candidate].entries()){add(svg,'rect',{x:85,y:y+j*18,width:v*55,height:12,fill:j?'#9acbff':'#8ef0bd'});add(svg,'text',{x:94+v*55,y:y+j*18+10},v+' / '+r.positive);}}add(svg,'text',{x:85,y:207},'각 차수 검사량 5장 · 포착 수');
}
function renderSynthetic(){const k=Number($('k').value),rows=fixture($('scenario').value),r=compare(rows,k);$('synthetic-status').textContent='가상 비교: '+k+' / 8건씩 점검 · 고정 이상 3건';$('s-base').textContent=r.baselineHits+' / 3';$('s-candidate').textContent=r.candidateHits+' / 3';for(const key of Object.keys(r.groups))$(key).textContent=String(r.groups[key]);$('synthetic-rows').replaceChildren();for(const x of rows)cellRow($('synthetic-rows'),[x.id,x.positive?'가상 이상':'가상 정상',x.baseline,x.candidate,r.baseline.includes(x.id)?'선택':'—',r.candidate.includes(x.id)?'선택':'—']);}
$('experiment').addEventListener('change',renderAggregate);$('scenario').addEventListener('change',renderSynthetic);$('k').addEventListener('input',renderSynthetic);renderAggregate();renderSynthetic();
