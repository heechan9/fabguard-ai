import {makePair,analyze} from './model.mjs';
const $=id=>document.getElementById(id);
const fmt=x=>x===null?'—':Number.isInteger(x)?String(x):x.toFixed(3);
const ns='http://www.w3.org/2000/svg';
function add(svg,tag,attrs,text){const el=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,String(v));if(text!==undefined)el.textContent=text;svg.append(el);}
function shade(v,diff){const t=diff?(Math.max(-3,Math.min(3,v))+3)/6:(Math.max(-1,Math.min(15,v))+1)/16;return diff?'rgb('+Math.round(175+70*t)+','+Math.round(220-30*t)+','+Math.round(245-110*t)+')':'rgb('+Math.round(180+65*t)+','+Math.round(224-18*t)+','+Math.round(210-70*t)+')';}
function draw(id,points,key){const svg=$(id);svg.replaceChildren();const cell=38,originX=38,originY=14;for(const p of points){const x=originX+p.x*cell,y=originY+p.y*cell,v=p[key];add(svg,'rect',{x,y,width:cell-1,height:cell-1,fill:v===null?'#204735':shade(v,key==='difference')});add(svg,'text',{x:x+cell/2,y:y+cell/2+4,'text-anchor':'middle',class:v===null?'missing-text':'cell-text'},fmt(v));if(p.stepRegion)add(svg,'rect',{x:x+1,y:y+1,width:cell-3,height:cell-3,class:'region-border'});}for(let y=0;y<6;y++)add(svg,'text',{x:29,y:originY+y*cell+22,'text-anchor':'end'},y);for(let x=0;x<8;x++)add(svg,'text',{x:originX+x*cell+19,y:242,'text-anchor':'middle'},x);add(svg,'text',{x:7,y:10},'y');add(svg,'text',{x:344,y:242},'x');}
function render(){
  const r=analyze(makePair($('scenario').value,$('roi-mode').value)),s=r.summary;
  const scanReasons={incomplete_grid:'측정점 누락',invalid_coordinates_or_values:'좌표·값 오류',nonfinite_metric:'유한 수치 범위 초과'};
  const roiReasons={roi_missing:'ROI 정보 없음',roi_invalid:'ROI 범위 또는 형식 오류',scan_withheld:'전체 스캔 보류'};
  $('status').textContent=r.status==='withheld'?'전체 비교 보류 / Withheld — '+(scanReasons[r.reason]??r.reason)+'; invalid '+r.invalid:'전체 기술통계 계산 완료 / Descriptive only';
  $('roi-status').textContent=r.roi.status==='withheld'?'ROI 보류 / Withheld — '+(roiReasons[r.roi.reason]??r.roi.reason):'ROI 기술통계 / Descriptive only — x='+r.roi.bounds.xMin+'~'+r.roi.bounds.xMax+', y='+r.roi.bounds.yMin+'~'+r.roi.bounds.yMax;
  $('coverage').textContent=r.matched+' / '+r.planned;
  $('roi-coverage').textContent=r.roi.planned===null?'—':r.roi.matched+' / '+r.roi.planned;
  for(const [id,key] of [['overall','overallMAE'],['region','regionMAE'],['overall-rms','overallRMS'],['region-rms','regionRMS'],['trace-step','traceStep'],['retrace-step','retraceStep']])$(id).textContent=fmt(s?s[key]:null);
  for(const [id,key] of [['trace-map','trace'],['retrace-map','retrace'],['diff-map','difference']])draw(id,r.points,key);
  const frag=document.createDocumentFragment();
  for(const p of r.points){const tr=document.createElement('tr');for(const v of [p.x,p.y,p.stepRegion===null?'ROI 미정':p.stepRegion?'ROI':'기타',fmt(p.trace),fmt(p.retrace),fmt(p.difference)]){const td=document.createElement('td');td.textContent=String(v);tr.append(td);}frag.append(tr);}
  $('rows').replaceChildren(frag);
}
$('scenario').addEventListener('change',render);$('roi-mode').addEventListener('change',render);render();
