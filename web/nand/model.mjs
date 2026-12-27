/* Independent fictional geometry fixture; no actual NAND measurements or process settings. */
function fixture(mode='nominal'){
  if(!['nominal','narrow','missing','duplicate','invalid'].includes(mode))throw new RangeError('unknown mode');
  const depths=[0,500,1000,1500,2000];
  const records=depths.map((depth,i)=>({depth,x:120-8*i,y:116-6*i}));
  if(mode==='narrow')records[2].x=60;
  if(mode==='missing')records.splice(2,1);
  if(mode==='duplicate')records.push({...records[1]});
  if(mode==='invalid')records[2].y=0;
  return {depths,records};
}

function analyze(data){
  const planned=[0,500,1000,1500,2000],seen=new Map(),byDepth=new Map(),ambiguous=new Set();let invalid=0;
  if(!Array.isArray(data?.records)||!Array.isArray(data?.depths)||data.depths.length!==5||!planned.every((v,i)=>Object.hasOwn(data.depths,i)&&data.depths[i]===v))return {status:'withheld',reason:'plan_invalid',planned:5,matched:0,invalid:1,rows:planned.map(depth=>({depth,x:null,y:null})),summary:null};
  for(const r of data.records){
    if(!r||!planned.includes(r.depth)){invalid++;continue;}
    const entries=byDepth.get(r.depth)??[];
    entries.push(r);byDepth.set(r.depth,entries);
  }
  for(const [depth,entries] of byDepth){
    if(entries.length!==1){ambiguous.add(depth);invalid+=entries.length;continue;}
    const r=entries[0];
    if(!Number.isFinite(r.x)||!Number.isFinite(r.y)||r.x<=0||r.y<=0){invalid++;continue;}
    seen.set(depth,{x:r.x,y:r.y});
  }
  const rows=planned.map(depth=>({depth,x:seen.get(depth)?.x??null,y:seen.get(depth)?.y??null,...(ambiguous.has(depth)?{ambiguous:true}:{})}));
  const matched=seen.size;
  const reason=invalid?'invalid_or_duplicate':matched!==5?'missing_depth':'';
  if(reason)return {status:'withheld',reason,planned:5,matched,invalid,rows,summary:null};
  const min=Math.min(...rows.flatMap(r=>[r.x,r.y]));
  const summary={minObservedAxis:min,sampledRatio:2000/min,topBottomX:rows[0].x-rows[4].x,topBottomY:rows[0].y-rows[4].y};
  if(Object.values(summary).some(v=>!Number.isFinite(v)))return {status:'withheld',reason:'nonfinite',planned:5,matched,invalid,rows,summary:null};
  return {status:'descriptive_only',reason:'',planned:5,matched,invalid,rows,summary};
}
export {fixture,analyze};
