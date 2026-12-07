/* Original synthetic 8×6 grid; explicit ROI metadata; paired differences, not surface roughness. */
function makePair(scenario,roiMode='declared'){
  if(!['agree','localized','offset','missing','mismatch'].includes(scenario))throw new RangeError('unknown scenario');
  if(!['declared','missing','outside'].includes(roiMode))throw new RangeError('unknown ROI scenario');
  const trace=[],retrace=[];
  for(let y=0;y<6;y++)for(let x=0;x<8;x++){
    const z=(x>=4?12:0)+(y%3-1);
    trace.push({x,y,z});
    const delta=scenario==='offset'?2:['localized','missing','mismatch'].includes(scenario)?(x===3?3:x===4?-3:0):0;
    if(scenario==='missing'&&x===4&&y===2)continue;
    retrace.push({x:scenario==='mismatch'&&x===4&&y===2?8:x,y,z:z+delta});
  }
  return {trace,retrace,roi:roiMode==='declared'?{xMin:3,xMax:4,yMin:0,yMax:5}:roiMode==='outside'?{xMin:3,xMax:8,yMin:0,yMax:5}:null};
}

function validateROI(roi){
  if(roi===null||roi===undefined)return {status:'withheld',reason:'roi_missing',bounds:null};
  const keys=['xMin','xMax','yMin','yMax'];
  if(typeof roi!=='object'||Array.isArray(roi)||Object.keys(roi).length!==4||keys.some(k=>!Object.hasOwn(roi,k)||!Number.isInteger(roi[k]))||roi.xMin<0||roi.xMax>=8||roi.yMin<0||roi.yMax>=6||roi.xMin>roi.xMax||roi.yMin>roi.yMax)return {status:'withheld',reason:'roi_invalid',bounds:null};
  return {status:'declared',reason:'',bounds:{xMin:roi.xMin,xMax:roi.xMax,yMin:roi.yMin,yMax:roi.yMax}};
}

function analyze(pair){
  const cols=8,rows=6,n=cols*rows;
  const roi=validateROI(pair.roi),bnd=roi.bounds;
  const mapScan=scan=>{const m=new Map();let invalid=0;if(!Array.isArray(scan))return {m,invalid:1};for(const p of scan){if(!p||!Number.isInteger(p.x)||!Number.isInteger(p.y)||p.x<0||p.x>=cols||p.y<0||p.y>=rows||!Number.isFinite(p.z)){invalid++;continue;}const id=p.y*cols+p.x;if(m.has(id)){invalid++;continue;}m.set(id,p.z);}return {m,invalid};};
  const a=mapScan(pair.trace),b=mapScan(pair.retrace);
  const points=Array.from({length:n},(_,i)=>{const x=i%cols,y=Math.floor(i/cols);return {x,y,trace:a.m.get(i)??null,retrace:b.m.get(i)??null,stepRegion:bnd?x>=bnd.xMin&&x<=bnd.xMax&&y>=bnd.yMin&&y<=bnd.yMax:null};});
  const matched=points.filter(p=>p.trace!==null&&p.retrace!==null).length,invalid=a.invalid+b.invalid;
  const reason=invalid?'invalid_coordinates_or_values':matched!==n?'incomplete_grid':'';
  const roiPlanned=bnd?(bnd.xMax-bnd.xMin+1)*(bnd.yMax-bnd.yMin+1):null;
  const roiMatched=bnd?points.filter(p=>p.stepRegion&&p.trace!==null&&p.retrace!==null).length:null;
  const withheld=why=>({status:'withheld',reason:why,planned:n,matched,invalid,roi:{...roi,status:'withheld',reason:roi.reason||'scan_withheld',planned:roiPlanned,matched:roiMatched},points:points.map(p=>({...p,difference:null})),summary:null});
  if(reason)return withheld(reason);
  const p=points.map(p=>({...p,difference:p.retrace-p.trace}));
  const avg=xs=>xs.reduce((s,v)=>s+v,0)/xs.length;
  const rms=xs=>Math.hypot(...xs)/Math.sqrt(xs.length);
  const region=bnd?p.filter(p=>p.stepRegion):null;
  const step=k=>avg(p.filter(p=>p.x>=4).map(p=>p[k]))-avg(p.filter(p=>p.x<4).map(p=>p[k]));
  const summary={overallMAE:avg(p.map(p=>Math.abs(p.difference))),overallRMS:rms(p.map(p=>p.difference)),regionMAE:region?avg(region.map(p=>Math.abs(p.difference))):null,regionRMS:region?rms(region.map(p=>p.difference)):null,regionN:region?region.length:null,traceStep:region?step('trace'):null,retraceStep:region?step('retrace'):null};
  if(Object.values(summary).some(v=>v!==null&&!Number.isFinite(v)))return withheld('nonfinite_metric');
  return {status:'descriptive_only',reason:'',planned:n,matched,invalid,roi:{...roi,status:bnd?'descriptive_only':'withheld',planned:roiPlanned,matched:roiMatched},points:p,summary};
}
export {makePair,analyze};
