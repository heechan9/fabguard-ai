/* Independent fictional evidence contract; no actual instruments, private files or defect judgment. */
function fixture(mode='valid'){
 const modes=['valid','mixed_units','unknown_unit','contact_unknown','compliance','duplicate','wrong_direction','foreign_device','late_record','missing_point','reverse_valid'];
 if(!modes.includes(mode))throw new RangeError('unknown synthetic scenario');
 const direction=mode==='reverse_valid'?'reverse':'forward';
 const voltages=direction==='reverse'?[2,1.5,1,.5,0]:[0,.5,1,1.5,2];
 const records=voltages.map((voltage,index)=>({index,device:'SYNTH-D01',pad:'P1',sweep:'S1',direction,voltage,voltageUnit:'V',current:voltage*4,currentUnit:'nA',contact:'confirmed',status:'observed',measuredAt:90+index,availableAt:95+index}));
 const r=records[2];
 switch(mode){
  case 'mixed_units': r.current=r.current/1000000;r.currentUnit='mA';r.voltage=r.voltage*1000;r.voltageUnit='mV';break;
  case 'unknown_unit':r.currentUnit=null;break;
  case 'contact_unknown':r.contact='unknown';break;
  case 'compliance':r.status='compliance';break;
  case 'duplicate':records.push({...r});break;
  case 'wrong_direction':r.direction='reverse';break;
  case 'foreign_device':r.device='SYNTH-D02';break;
  case 'late_record':r.availableAt=101;break;
  case 'missing_point':records.splice(2,1);break;
 }
 return {kind:'synthetic_probe_v1',device:'SYNTH-D01',pad:'P1',sweep:'S1',direction,cutoff:100,voltages,records};
}

function audit(input){
 const plan=input?.direction==='reverse'?[2,1.5,1,.5,0]:[0,.5,1,1.5,2];
 const withheld=(reason)=>({state:'withheld',reason,planned:5,received:Array.isArray(input?.records)?input.records.length:0,eligible:0,withheld:5,unmatched:0,rows:plan.map((v,index)=>({index,plannedV:v,voltageV:null,currentNA:null,state:'withheld',reason})),segments:[]});
 if(input?.kind!=='synthetic_probe_v1'||!['forward','reverse'].includes(input.direction)||input.device!=='SYNTH-D01'||input.pad!=='P1'||input.sweep!=='S1'||input.cutoff!==100||!Array.isArray(input.voltages)||input.voltages.length!==5||!plan.every((v,i)=>Object.hasOwn(input.voltages,i)&&input.voltages[i]===v)||!Array.isArray(input.records)||input.records.length>20)return withheld('invalid_contract');
 const groups=Array.from({length:5},()=>[]);let unmatched=0;
 for(const r of input.records){if(!Number.isInteger(r?.index)||r.index<0||r.index>=5){unmatched++;continue;}groups[r.index].push(r);}
 const rows=groups.map((group,index)=>{
  const base={index,plannedV:plan[index],voltageV:null,currentNA:null,state:'withheld'};
  const hold=reason=>({...base,reason});
  if(group.length===0)return hold('missing_point');
  if(group.length!==1)return hold('duplicate_point');
  const r=group[0];
  if(r.device!==input.device||r.pad!==input.pad||r.sweep!==input.sweep)return hold('identity_mismatch');
  if(r.direction!==input.direction)return hold('direction_mismatch');
  if(!Number.isFinite(r.measuredAt)||!Number.isFinite(r.availableAt)||r.measuredAt>r.availableAt||r.availableAt>input.cutoff)return hold('availability_unverified');
  if(r.contact!=='confirmed')return hold('contact_unverified');
  if(r.status!=='observed')return hold(r.status==='compliance'?'instrument_limit':'status_unverified');
  if(typeof r.voltageUnit!=='string'||typeof r.currentUnit!=='string')return hold('unit_unverified');
  const vScale=Object.hasOwn({V:1,mV:.001},r.voltageUnit)?{V:1,mV:.001}[r.voltageUnit]:null;
  const iScale=Object.hasOwn({A:1e9,mA:1e6,uA:1e3,nA:1},r.currentUnit)?{A:1e9,mA:1e6,uA:1e3,nA:1}[r.currentUnit]:null;
  if(vScale===null||iScale===null)return hold('unit_unverified');
  if(!Number.isFinite(r.voltage)||!Number.isFinite(r.current))return hold('invalid_value');
  const voltageV=r.voltage*vScale,currentNA=r.current*iScale;
  if(!Number.isFinite(voltageV)||!Number.isFinite(currentNA))return hold('invalid_value');
  if(Math.abs(voltageV-plan[index])>1e-12)return hold('voltage_mismatch');
  return {...base,voltageV,currentNA,state:'eligible',reason:''};
 });
 const eligible=rows.filter(r=>r.state==='eligible').length;
 const segments=rows.slice(0,-1).map((a,index)=>({from:index,to:index+1,state:a.state==='eligible'&&rows[index+1].state==='eligible'&&!unmatched?'eligible':'withheld'}));
 return {state:eligible===5&&!unmatched?'reviewable':'withheld',reason:unmatched?'unmatched_record':eligible===5?'':'point_evidence_missing',planned:5,received:input.records.length,eligible,withheld:5-eligible,unmatched,rows,segments};
}
export {fixture,audit};
