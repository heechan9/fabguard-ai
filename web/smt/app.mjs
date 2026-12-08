import {mountTeachingView} from './placement-teaching.mjs';
import {buildPlacementHousing} from './placement-housing.mjs';
import {mountPlacementDetails,detailPCB,PARTS} from './placement-details.mjs';
import {lotMissionSummary,placementPose,LOT_COLORS} from './interactive-model.mjs';
import {mountContextReview} from './context-review.mjs';
import {holdReasons} from './context-review-model.mjs';
import {robotPose,robotReview,DESTINATIONS,ROBOT_NAME,ROBOT_SCOPE} from './robot-cell-model.mjs';
import {mountRobotCell} from './robot-cell-view.mjs';
import {FloorAgv,AGV_NAME} from './floor-agv-model.mjs';
import {mountFloorAgv} from './floor-agv-view.mjs';
import {mountTransferRobot} from './transfer-robot-view.mjs';
import {TRANSFER_STAGE,TRANSFER_NAME,TRANSFER_SCOPE,transferPose,activeTransferBoard,transferRobotPose} from './transfer-robot-model.mjs';
import {mountIntro} from './intro.mjs';
import {detailMachine,dressFloor,shouldAutoRevealInterior} from './factory-visuals.mjs';
import {STATION_TERMS,plainCopy} from './terms.mjs';
import {TapGuard} from './gesture-model.mjs';
import {lotId,lotSummary} from './lot-model.mjs';
import {measurementEvidence} from './measurement-model.mjs';
import * as THREE from './vendor/three.module.js';
import {Simulation,STATIONS,FAULTS,assess,manufacturingEvents} from './simulation.mjs';
import {showEquipment} from './equipment.mjs';
import {mountInspection} from './inspection.mjs';
import {clampZoom,overviewDistance,stationZoom} from './camera-model.mjs';

const $=id=>document.getElementById(id),sim=new Simulation();
const reducedMotion=matchMedia('(prefers-reduced-motion: reduce)');
const inspection=mountInspection($('inspection-lab'));
const updateContextReview=mountContextReview($('context-review'));
let introBusy=false,robotCell,transferRobot,floorAgvView;
const placementDetails=new Map();
let placementSceneAvailable=false,teachingView=null;
function clearPartSelection(){teachingView?.close();const note=$('placement-part-note');if(note)note.textContent=placementSceneAvailable?'강조 없음 · 부품을 고르면 내부를 확대합니다. 실제 측정값이 아닙니다.':'3D 화면을 사용할 수 없어 부품 강조가 비활성화됐습니다. 공정 선택과 시뮬레이션은 사용할 수 있습니다.';for(const detail of placementDetails.values())detail.select(null);document.querySelectorAll('[data-placement-part]').forEach(b=>b.setAttribute('aria-pressed','false'));}
document.querySelectorAll('[data-placement-part]').forEach(button=>button.addEventListener('click',()=>{if(!placementSceneAvailable){clearPartSelection();return;}const part=button.dataset.placementPart;const station=[3,4].includes(activeStation)?activeStation:3;selectStation(station);insideView=true;updateInterior();focusStation(station);placementDetails.get(station)?.select(part);button.setAttribute('aria-pressed','true');$('placement-part-note').textContent=PARTS[part]+' 선택 · 구조 설명용 강조, 실제 측정값 아님'+(part==='pcb'?' · 기판이 실장기에 들어오면 테두리 표시':'');}));
const floorAgv=new FloorAgv();
function selectFloorAgv(follow=false){
 setAnatomyFocus(follow?'agv':'agv-route',follow?'AGV를 따라가요. 강조된 상자가 자재를 싣는 받침입니다.':'자재 운반의 전체 경로를 봐요. 가까이 보려면 AGV 따라가기를 누르세요.');
 clearPartSelection();
 $('floor-agv-select').setAttribute('aria-pressed','true');
 stationButtons.forEach(button=>{button.classList.remove('active');button.setAttribute('aria-pressed','false');});
 $('station-info').textContent=AGV_NAME+' · 별도 합성 자재 트레이의 고정 경로 운반·대기·경로 막힘 시연. 실제 주행·회피·안전 검증 아님.';
 $('equipment-reference').hidden=true;$('inside-view').disabled=true;
 $('transfer-robot-select').setAttribute('aria-pressed','false');$('robot-select').setAttribute('aria-pressed','false');
 insideView=false;updateInterior();targetX=follow?floorAgv.pose.x:0;targetY=.6;targetZ=follow?floorAgv.pose.z:5.5;
 zoom=stationZoom(follow?5.8:18,viewport.clientWidth/Math.max(1,viewport.clientHeight));azimuth=0;elevation=1.15;cameraUpdate();
 $('selected-station-caption').textContent=AGV_NAME+' · 고정 바닥 경로';
}
$('floor-agv-select').addEventListener('click',()=>selectFloorAgv());
$('floor-agv-reset').addEventListener('click',()=>{floorAgv.reset(sim.time);updateUI();draw();});
$('floor-agv-toggle').addEventListener('click',()=>{floorAgv.running=!floorAgv.running;updateUI();});
function selectTransferRobot(){selectStation(TRANSFER_STAGE);setAnatomyFocus('r02','집게가 기판을 들어 최종 검사 쪽으로 옮겨요.');$('transfer-robot-select').setAttribute('aria-pressed','true');$('station-info').textContent=TRANSFER_NAME+' · '+TRANSFER_SCOPE;$('selected-station-caption').textContent=TRANSFER_NAME+' · 냉각 → 최종 검사';targetX=positions[TRANSFER_STAGE];targetY=1.5;zoom=stationZoom(4.5,viewport.clientWidth/Math.max(1,viewport.clientHeight));azimuth=.35;elevation=.6;cameraUpdate();}
$('transfer-robot-select').addEventListener('click',selectTransferRobot);
function selectRobot(){selectStation(9);setAnatomyFocus('r01','움직이는 집게와 선택한 기판의 분류 경로를 보세요.');$('robot-select').setAttribute('aria-pressed','true');$('station-info').textContent=ROBOT_NAME+' · '+ROBOT_SCOPE+'. 기판 집기 → 이송 → 정상/불량 위치에 내려놓기. 측정 누락·조건 변경·정비 후 검토 대기는 검토 보류 위치로 이동합니다.';targetX=positions[9];targetY=1.25;zoom=.28;azimuth=.55;elevation=.8;cameraUpdate();}
$('robot-select').addEventListener('click',selectRobot);
let selected='PCB-001',activeStation=3,followInjected=false,insideView=false;
const compactView=matchMedia('(max-width: 900px)'),machineLabels=[];
function updateLabelVisibility(){for(const sprite of machineLabels)sprite.visible=!compactView.matches&&!insideView&&zoom>=.45;}
compactView.addEventListener('change',updateLabelVisibility);
const timeText=t=>`${String(Math.floor(t/60)).padStart(2,'0')}:${String(Math.floor(t%60)).padStart(2,'0')}`;
const anatomyStationSelect=$('anatomy-station');
const stationButtons=STATIONS.map((s,i)=>{const button=document.createElement('button');button.innerHTML=`<small>${String(i+1).padStart(2,'0')}</small>${STATION_TERMS[i].plain}<small>${i===6?'<abbr title="열로 납을 녹여 부품을 연결하는 납땜 공정">리플로우</abbr>':s.name}</small>`;button.addEventListener('click',()=>selectStation(i));$('station-strip').append(button);anatomyStationSelect.add(new Option(`${i+1}. ${STATION_TERMS[i].plain}`,String(i)));return button;});
function selectStation(i,focus=true){clearPartSelection();$('equipment-reference').hidden=false;$('inside-view').disabled=false;$('floor-agv-select').setAttribute('aria-pressed','false');$('transfer-robot-select').setAttribute('aria-pressed','false');$('robot-select').setAttribute('aria-pressed','false');activeStation=i;if(focus)setAnatomyFocus('station',STATION_TERMS[i].plain+' 공정을 확대했어요. 이동하는 기판과 작업 위치를 보세요.');stationButtons.forEach((b,j)=>{b.classList.toggle('active',i===j);b.setAttribute('aria-pressed',String(i===j));});$('station-info').textContent=`${STATION_TERMS[i].plain} (${STATIONS[i].name}) · ${STATION_TERMS[i].explanation}`;$('selected-station-caption').textContent=`선택한 공정 · ${String(i+1).padStart(2,'0')} ${STATION_TERMS[i].plain}`;showEquipment($('equipment-reference'),i);if(focus){insideView=shouldAutoRevealInterior(i);focusStation(i);updateInterior();}}
selectStation(3,false);
function arm(fault){sim.arm(fault);followInjected=true;updateUI();}
document.querySelectorAll('[data-fault]').forEach(b=>b.addEventListener('click',()=>arm(b.dataset.fault)));
$('play').addEventListener('click',()=>{if(sim.emergencyStopped||sim.boards.every(b=>b.done))return;sim.running=!sim.running;updateUI();});
$('reset').addEventListener('click',()=>{clearPartSelection();inspection.reset();sim.reset();floorAgv.reset(sim.time);if(reducedMotion.matches)sim.running=false;selected='PCB-001';followInjected=false;for(const g of boardMeshes.values()){scene?.remove(g);g.traverse(o=>{o.geometry?.dispose();if(o.material&&!Array.isArray(o.material))o.material.dispose();});}boardMeshes.clear();$('speed').value='1';sim.advance(.001);updateUI();});
$('peak-assumption').addEventListener('input',()=>{$('peak-assumption-value').textContent=$('peak-assumption').value+'°C';});
$('apply-peak').addEventListener('click',()=>{if(sim.boards.length>=12){updateUI();return;}sim.armPeak(Number($('peak-assumption').value));followInjected=true;updateUI();});
$('simulation-stop').addEventListener('click',()=>{sim.emergencyStop();updateUI();draw();});
$('release-stop').addEventListener('click',()=>{sim.releaseStop();updateUI();});
$('lot-mission').addEventListener('click',event=>{const button=event.target.closest('[data-lot-index]');if(!button)return;clearPartSelection();const members=sim.boards.slice(Number(button.dataset.lotIndex)*4,Number(button.dataset.lotIndex)*4+4);selected=(members.find(b=>!b.done)||members[0]).id;updateUI();draw();});
$('speed').addEventListener('change',e=>{sim.speed=Number(e.target.value);});
$('board-select').addEventListener('change',e=>{clearPartSelection();selected=e.target.value;updateUI();});
$('export').addEventListener('click',()=>{const blob=new Blob([JSON.stringify(sim.snapshot(),null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='fabguard-smt-synthetic-run.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
$('export-review').addEventListener('click',()=>{const blob=new Blob([JSON.stringify(manufacturingEvents(sim.snapshot()),null,2)],{type:'application/json'}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download='fabguard-smt-manufacturing-events.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
let prevOptions='',prevHistory='',prevEvidence='',prevLotMission='';

// Render explanatory diagrams from the live model, never from independent timers.
function updateMotionMaps(agv,transfer,sort){
 if(!$('agv-map'))return;
 const at=(id,x,y)=>$(id).setAttribute('transform','translate('+x.toFixed(2)+' '+y.toFixed(2)+')');
 $('agv-map').dataset.phase=agv.phase;
 at('agv-dot',62+(agv.x+8)*18.5,42+(agv.z-4)*49/3);
 $('r02-map').dataset.carrying=String(transfer.carrying);
 const p=transfer.position;
 at('r02-dot',p?210+p.x*139:76,p?84-(p.y-1.11)*72:84);
 const route=sort.route||'waiting';
 $('r01-map').dataset.route=route;
 for(const path of $('r01-map').querySelectorAll('[data-sort]'))path.dataset.active=String(path.dataset.sort===route);
 const travel=sort.position?Math.min(1,Math.abs(sort.position.z)/2.8):0;
 const target={ok:58,ng:23,review:94}[route]??58;
 at('r01-dot',62+289*travel,58+(target-58)*Math.max(0,(travel-.51)/.49));
}

function updateUI(){
 const lots=lotMissionSummary(sim.boards),lotKey=JSON.stringify([lots,lotId(sim.boards.findIndex(b=>b.id===selected))]);
 if(lotKey!==prevLotMission){const states={ng:'가상 NG',hold:'HOLD 포함 · 근거 필요',review:'검토 필요',complete:'4장 완료',running:'진행 중'};const focused=document.activeElement?.dataset?.lotIndex;
 $('lot-mission').replaceChildren(...lots.map((lot,index)=>{const button=document.createElement('button');button.type='button';button.dataset.lotIndex=String(index);button.dataset.state=lot.state;button.style.setProperty('--lot-color','#'+LOT_COLORS[index].toString(16));button.setAttribute('aria-pressed',String(lotId(sim.boards.findIndex(b=>b.id===selected))===lot.lot_id));button.innerHTML=`<b>${lot.lot_id} · ${states[lot.state]}</b><span>투입 ${lot.inserted}/4 · 완료 ${lot.completed} · 측정 대기 ${lot.waiting}</span><span>가상 NG ${lot.virtual_ng} · HOLD ${lot.hold}</span>`;return button;}));if(focused!==undefined)$('lot-mission').querySelector(`[data-lot-index="${focused}"]`)?.focus({preventScroll:true});prevLotMission=lotKey;}
 $('apply-peak').disabled=sim.boards.length>=12;$('simulation-stop').disabled=sim.emergencyStopped;$('release-stop').disabled=!sim.emergencyStopped;
 $('mission-status').textContent=sim.emergencyStopped?'합성 정지 잠금 · 정지 해제 후 계속 실행을 눌러야 재개됩니다. HOLD와 기록은 유지됩니다.':sim.pendingPeak!==null?`다음 기판 가정 · ${sim.pendingPeak}°C · 측정 단계 전에는 결과가 표시되지 않습니다.`:sim.boards.length===12?'12개 투입 완료 · 새 가정은 처음부터 실행 후 적용하세요.':!sim.running?'합성 일시정지 · 계속 실행을 눌러 시작하거나 재개하세요.':'가정 입력 대기 · 235–250°C는 데모 규칙이며 실제 공정·안전 기준이 아닙니다.';
 const placing=sim.boards.filter(board=>[3,4].includes(board.stage));$('placement-status').textContent='실장 동작 · '+(placing.length?placing.map(board=>`${board.id} · ${placementPose(board).phase} · ${placementPose(board).placed}/4개`).join(' / '):'실장 공정의 기판 없음')+' · 정해진 공정 진행률에 맞춘 설명용 동작';
 const agv=floorAgv.pose;
 const agvStatus=agv.cause+(floorAgv.running?'':' · AGV 일시정지');
 if($('floor-agv-status').textContent!==agvStatus)$('floor-agv-status').textContent=agvStatus;
 $('floor-agv-status').dataset.phase=agv.phase;
 $('floor-agv-toggle').textContent=floorAgv.running?'AGV 멈춤':'AGV 계속';
 if(followInjected){const b=sim.boards.at(-1);if(b.fault&&!sim.pending){selected=b.id;followInjected=false;}}
 const options=sim.boards.map(b=>b.id).join(',');if(options!==prevOptions){$('board-select').replaceChildren(...sim.boards.map(b=>{const o=document.createElement('option');o.value=b.id;o.textContent=b.id+(b.fault?` · ${plainCopy(FAULTS[b.fault])}`:'');return o;}));prevOptions=options;}
 inspection.selectBoard(selected);
 $('board-select').value=selected;const b=sim.boards.find(b=>b.id===selected)||sim.boards[0],a=assess(b);
 $('board-status').textContent=a.status.replace('가상 AOI NG','가상 불량').replace('가상 AOI OK','가상 최종검사 통과').replace('리플로우 온도 검토','납땜 가열 온도 확인 필요').replace('관측값 정상 범위','가상 측정값이 설정 범위 안에 있어요');$('board-status').className=`board-status ${a.level==='warn'?'warn':a.level==='danger'?'danger':b.stage<2?'waiting':''}`;
 $('lot-status').textContent='선택한 기판의 생산 묶음 · '+lotId(sim.boards.indexOf(b));
 $('lot-summary').textContent=lotSummary(sim.boards).map(g=>`${g.lot_id} · 투입 ${g.inserted}/4 · 완료 ${g.completed} · 가상 불량(NG) ${g.virtual_ng} · 측정 누락 ${g.missing_measurement}`).join('\n');
 $('board-location').textContent=b.done?'배출 완료':`현재 공정 · ${STATION_TERMS[Math.max(0,b.stage)].plain}`;
 $('volume').textContent=b.stage<2?'—':b.volume===null?'누락':`${b.volume}%`;$('peak').textContent=b.peak===null?'—':`${b.peak}°C`;$('reason').textContent=plainCopy(a.reason);
 const evidence=measurementEvidence(b),evidenceKey=JSON.stringify(evidence);
 if(prevEvidence!==evidenceKey){$('measurement-evidence').replaceChildren(...evidence.map(item=>{const card=document.createElement('article');card.className='measurement-card';const title=document.createElement('h3');title.textContent=item.label;card.append(title);for(const [label,value] of [['데모 기준 범위',item.range],['가상 측정값',item.measurement],['비교 결과',item.difference],['다음 확인',item.next]]){const p=document.createElement('p'),strong=document.createElement('strong');strong.textContent=label+' · ';p.append(strong,document.createTextNode(value));card.append(p);}return card;}));prevEvidence=evidenceKey;}
 updateContextReview(b);
 const review=robotReview(b);$('robot-review').dataset.state=review.state;
 for(const key of ['evidence','decision','next']){const node=$('robot-'+key);if(node.textContent!==review[key])node.textContent=review[key];}
 const transferring=activeTransferBoard(sim.boards);$('transfer-robot-active').textContent=transferring?'지금 이송하는 기판 · '+transferring.id+' · '+transferPose(transferring).phase:'지금 이송하는 기판 · 없음 · '+transferRobotPose(sim.boards,sim.time).phase;
 $('transfer-robot-phase').textContent='선택한 기판 · '+b.id+' · '+transferPose(b).phase;
 const moving=sim.boards.find(board=>board.stage===9);$('robot-active').textContent=moving?'지금 이송하는 기판 · '+moving.id:'지금 이송하는 기판 · 없음';
 const pose=robotPose(b);updateMotionMaps(agv,transferRobotPose(sim.boards,sim.time),pose);$('robot-phase').textContent='선택한 기판 · '+ROBOT_NAME+' · '+b.id+' · '+pose.phase+(pose.route?' → '+DESTINATIONS[pose.route].label:'');
 const historyKey=b.id+':'+b.history.length;if(prevHistory!==historyKey){$('history').replaceChildren(...b.history.slice().reverse().map(h=>{const li=document.createElement('li'),t=document.createElement('time'),s=document.createElement('span');t.textContent=timeText(h.time);s.textContent=h.stage<STATION_TERMS.length?`${STATION_TERMS[h.stage].plain} (${STATIONS[h.stage].name})${plainCopy(h.text.slice(STATIONS[h.stage].name.length))}`:h.text;li.append(t,s);return li;}));prevHistory=historyKey;}
 const done=sim.boards.length===12&&sim.boards.every(b=>b.done);$('play').textContent=done?'실험 완료':sim.running?'일시정지':'계속 실행';$('play').disabled=done||sim.emergencyStopped;$('export-review').disabled=!done;$('run-status').textContent=sim.emergencyStopped?'합성 E-stop · 정지 잠금':done?'기판 12개 완료':sim.running?'시뮬레이션 실행 중':'일시정지';$('run-dot').style.background=sim.running?'#1d9b7a':'#94a5ac';$('clock').textContent=timeText(sim.time);
 $('completed').textContent=sim.boards.filter(b=>b.done).length;$('ng-count').textContent=sim.boards.filter(b=>b.aoi==='NG').length;$('review-count').textContent=sim.boards.filter(b=>holdReasons(b).length>0).length;
 $('pending').textContent=sim.pending?`다음 기판에 적용 · ${plainCopy(FAULTS[sim.pending])}`:sim.boards.length===12?'투입 완료 · 처음부터 다시 시작하세요':'문제를 선택해 보세요';
 document.querySelectorAll('[data-fault]').forEach(button=>{button.disabled=sim.boards.length>=12;button.classList.toggle('armed',sim.pending===button.dataset.fault);button.setAttribute('aria-pressed',String(sim.pending===button.dataset.fault));});
}

// Concept geometry, not manufacturer CAD. No geometry or parameters imply physical validation.
const viewport=$('viewport'),boardMeshes=new Map(),machines=[],heads=[];
let renderer,scene,camera,selectionRing,anatomyOutline;let anatomyFocus='overview';const widths=STATIONS.map((_,i)=>i===6?4.4:i===0||i===10?1.7:i===5||i===7||i===9?1.45:2.25),positions=[];
let offset=0;for(let i=0;i<widths.length;i++){positions.push(offset+widths[i]/2);offset+=widths[i]+.65;}for(let i=0;i<positions.length;i++)positions[i]-=offset/2;
let targetX=0,targetY=.6,targetZ=0;
function focusStation(i){
 // Keep the placement feeder bank in frame; other station framing is unchanged.
 const placementInterior=insideView&&[3,4].includes(i);
 targetZ=placementInterior?.2:0;targetX=positions[i];targetY=placementInterior?1.1:1.4;azimuth=.35;elevation=.55;
 zoom=stationZoom(widths[i],viewport.clientWidth/Math.max(1,viewport.clientHeight))*(placementInterior?1.05:insideView?.65:1);cameraUpdate();
}
let azimuth=.55,elevation=.78,zoom=1,pinchDistance=0,pinchAngle=null;const pointers=new Map(),tapGuard=new TapGuard();
const color={shell:0xe4ecef,dark:0x344e5c,rail:0x5a7481,mint:0x43b998,amber:0xe8aa4e,red:0xd75948};
function box(parent,w,h,d,x,y,z,c,opacity=1){const mesh=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),new THREE.MeshStandardMaterial({color:c,roughness:opacity<1?.18:.52,metalness:opacity<1?.05:.28,transparent:opacity<1,opacity,depthWrite:opacity===1}));mesh.position.set(x,y,z);mesh.castShadow=opacity===1;mesh.receiveShadow=true;parent.add(mesh);return mesh;}
function cylinder(parent,radius,height,x,y,z,c){const mesh=new THREE.Mesh(new THREE.CylinderGeometry(radius,radius,height,12),new THREE.MeshStandardMaterial({color:c,roughness:.5}));mesh.position.set(x,y,z);parent.add(mesh);return mesh;}
function label(parent,text,x,y,z){const canvas=document.createElement('canvas');canvas.width=512;canvas.height=100;const ctx=canvas.getContext('2d');ctx.fillStyle='#bbd8dd';ctx.font='600 38px sans-serif';ctx.textAlign='center';ctx.fillText(text,256,56);const tex=new THREE.CanvasTexture(canvas),sprite=new THREE.Sprite(new THREE.SpriteMaterial({map:tex,depthTest:false,transparent:true}));sprite.position.set(x,y,z);sprite.scale.set(2.55,.5,1);parent.add(sprite);return sprite;}
function makeMachine(i){const group=new THREE.Group(),x=positions[i],w=widths[i];group.position.x=x;group.userData.station=i;scene.add(group);
 const cover=new THREE.Group();group.add(cover);group.userData.cover=cover;
 const placement=i===3||i===4,open=[0,5,7,9,10].includes(i);
 if(placement){
  const housing=buildPlacementHousing(group,cover,w,i===3?6:4);
  const head=cylinder(group,.11,.48,0,1.59,0,0x3d7485);heads.push({head,group,stage:i});const details=mountPlacementDetails(group,head,w,i===3?6:4);const select=details.select;details.select=part=>{select(part);housing.select(part);};placementDetails.set(i,details);
 }else{
 box(group,w,.65,1.7,0,.45,0,color.shell);box(group,w+.14,.13,1.9,0,.86,0,color.dark);
 for(const z of[-.61,.61])box(group,w+.5,.12,.1,0,1.03,z,color.rail);
 for(const lx of[-w*.36,w*.36])for(const z of[-.59,.59])cylinder(group,.055,.27,lx,.08,z,color.dark);
 box(group,w*.72,.39,.035,0,.46, .87,0xc3d0d8);box(group,.07,.18,.055,w*.28,.49,.9,0x6d8490);
 if(!open){
  box(cover,w,.13,1.9,0,2.17,0,color.shell);
  for(const xx of[-w/2+.06,w/2-.06])for(const z of[-.83,.83])box(cover,.1,1.25,.1,xx,1.55,z,color.shell);
  box(cover,w-.18,.98,.035,0,1.58,-.85,0x71a3ac,.16);
  box(cover,w-.18,.98,.035,0,1.58,.85,0x739aa7,.1);
  if(i===6){for(let k=0;k<6;k++){box(group,.46,.1,1.25,-1.7+k*.68,1.75,0,0xea9561,.62);}for(let k=0;k<8;k++)box(cover,.04,.1,.6,-1.7+k*.48,2.26,0,0x8ca3ad);}
  if(i===2||i===8){box(group,.34,.23,.34,0,1.92,0,color.dark);const scan=box(group,w-.35,.012,1.02,0,1.3,0,i===2?0x47c5c1:0x689fd3,.27);group.userData.scan=scan;}
  if(i===1){box(group,w-.3,.09,.82,0,1.63,0,0x869fab);}
  box(cover,.45,.35,.1,w*.23,2.47,.28,color.dark);box(cover,.34,.24,.015,w*.23,2.47,.341,0x75c7bb);
 }
 }
 if(i===0||i===10){for(let k=0;k<7;k++)box(group,.95,.04,.9,-.1,1.08+k*.1,0,0x55796d);box(group,.1,.9,1.25,-w/2+.1,1.43,0,color.dark);}
 if(i===7){for(let k=0;k<3;k++)cylinder(group,.18,.09,-.4+k*.4,.96,0,0x769ba7);}
 cylinder(group,.035,.5,w*.38,open?1.65:2.55,-.58,color.dark);const lamp=cylinder(group,.07,.15,w*.38,open?1.98:2.87,-.58,color.mint);group.userData.lamp=lamp;
 if(!placement)detailMachine(i,group,cover,w,box,cylinder);
 const sprite=label(group,String(i+1).padStart(2,'0')+'  '+STATIONS[i].name,0,open?2.55:3.45,0);sprite.visible=!compactView.matches;machineLabels.push(sprite);machines.push(group);
}
function makeBoard(b){const group=new THREE.Group();group.userData.boardId=b.id;const pcb=box(group,.67,.07,.79,0,0,0,0x287c63);group.userData.pcb=pcb;group.userData.chips=[];for(let k=0;k<4;k++){group.userData.chips.push(box(group,.13,.065,.16,-.19+(k%2)*.34,.065,-.2+Math.floor(k/2)*.34,0x273d46));}box(group,.64,.015,.065,0,.05,.34,LOT_COLORS[Math.floor((Number(b.id.slice(-3))-1)/4)]);for(let k=0;k<5;k++)box(group,.48,.006,.013,0,.041,-.31+k*.14,0xcbb776);detailPCB(group);scene.add(group);boardMeshes.set(b.id,group);return group;}
function cameraUpdate(){updateLabelVisibility();if(!camera)return;const aspect=viewport.clientWidth/Math.max(1,viewport.clientHeight),distance=overviewDistance(aspect)*zoom;camera.position.set(targetX+Math.sin(azimuth)*Math.cos(elevation)*distance,targetY+Math.sin(elevation)*distance,targetZ+Math.cos(azimuth)*Math.cos(elevation)*distance);camera.lookAt(targetX,targetY,targetZ);camera.aspect=aspect;camera.updateProjectionMatrix();}
function resize(){if(!renderer)return;renderer.setSize(viewport.clientWidth,viewport.clientHeight);cameraUpdate();}
try{
 scene=new THREE.Scene();scene.background=new THREE.Color(0x10253a);scene.fog=new THREE.Fog(0x10253a,65,130);camera=new THREE.PerspectiveCamera(42,1,.1,180);
 renderer=new THREE.WebGLRenderer({antialias:true,alpha:false});renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.toneMapping=THREE.ACESFilmicToneMapping;renderer.toneMappingExposure=1.05;renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;renderer.outputColorSpace=THREE.SRGBColorSpace;viewport.prepend(renderer.domElement);
 scene.add(new THREE.HemisphereLight(0xe4f1ff,0x41545b,1.8));const sun=new THREE.DirectionalLight(0xfff4e3,2.2);sun.position.set(-12,23,12);sun.castShadow=true;sun.shadow.mapSize.set(2048,2048);Object.assign(sun.shadow.camera,{left:-24,right:24,top:15,bottom:-15,far:70});sun.shadow.bias=-.001;sun.shadow.radius=3;scene.add(sun);const fill=new THREE.DirectionalLight(0x82bfc9,.9);fill.position.set(8,10,-12);scene.add(fill);
 const ground=box(scene,90,.08,50,0,-.2,0,0x17222b);ground.material.roughness=.92;ground.receiveShadow=true;
 const grid=new THREE.GridHelper(70,35,0x263942,0x21313b);grid.position.y=-.145;scene.add(grid);
 box(scene,offset+1,.08,4.2,-.3,-.09,0,0x17272e);
 for(const z of[-2.35,2.35]){box(scene,offset+2,.008,.025,-.3,-.13,z,0x397d75);}
 dressFloor(scene,positions,widths,box);
 for(let i=0;i<11;i++)makeMachine(i);
 robotCell=mountRobotCell(scene,positions[9],{box,cylinder,label});
 transferRobot=mountTransferRobot(scene,positions[TRANSFER_STAGE],{box,cylinder,label});
 floorAgvView=mountFloorAgv(scene,{box,cylinder,label});
 for(let i=0;i<10;i++){const x=(positions[i]+widths[i]/2+positions[i+1]-widths[i+1]/2)/2;box(scene,.65,.08,1.2,x,.94,0,color.dark);}
 selectionRing=new THREE.Mesh(new THREE.RingGeometry(.52,.58,32),new THREE.MeshBasicMaterial({color:0x39d6c4,side:THREE.DoubleSide,transparent:true,opacity:.85}));selectionRing.rotation.x=-Math.PI/2;scene.add(selectionRing);
 new ResizeObserver(resize).observe(viewport);resize();
 placementSceneAvailable=placementDetails.has(3)&&placementDetails.has(4);
}catch(error){$('view-error').hidden=false;console.error('3D initialization failed',error);}
teachingView=mountTeachingView({
 stations:machines, currentStation:()=>activeStation, available:placementSceneAvailable, reducedMotion,
 angles:()=>({azimuth,elevation,zoom}),
 restoreAngles:state=>{azimuth=state.azimuth;elevation=state.elevation;zoom=state.zoom;cameraUpdate();}
});
$('placement-focus').disabled=!placementSceneAvailable;
$('placement-focus').addEventListener('click',()=>{if(placementSceneAvailable)selectStation([3,4].includes(activeStation)?activeStation:3);});
document.querySelectorAll('[data-placement-part]').forEach(button=>{button.disabled=!placementSceneAvailable;});$('placement-clear').disabled=!placementSceneAvailable;clearPartSelection();

function updateInterior(){for(const m of machines)m.userData.cover.visible=!(insideView&&m.userData.station===activeStation);$('inside-view').setAttribute('aria-pressed',String(insideView));$('inside-note').hidden=!insideView;updateLabelVisibility();}
$('inside-view').addEventListener('click',()=>{teachingView.close();insideView=!insideView;focusStation(activeStation);updateInterior();});
function anatomyOverview(){
 setAnatomyFocus('overview','먼저 기판이 지나가는 전체 라인을 보세요. 공정을 고르면 확대합니다.');
 for(const id of ['floor-agv-select','transfer-robot-select','robot-select'])$(id).setAttribute('aria-pressed','false');
 clearPartSelection();insideView=false;updateInterior();targetX=0;targetY=.6;targetZ=0;azimuth=.55;elevation=.78;zoom=1;cameraUpdate();
}
$('camera-reset').addEventListener('click',anatomyOverview);
function setAnatomyFocus(key,note){
 anatomyFocus=key;const display=$('anatomy-note');
 if(!display)return;
 display.dataset.view=key;
 anatomyStationSelect.value=key==='station'||key==='mounter'?String(activeStation):'';
 display.textContent=renderer?note:(key==='overview'?'3D가 안 열리면 노즐·운반 도해에서 같은 움직임을 볼 수 있어요.':key==='station'?STATION_TERMS[activeStation].explanation+' (3D 미지원)':'이 브라우저는 3D를 열지 못했어요. 아래 동작 도해를 보세요.');
 for(const b of document.querySelectorAll('[data-anatomy]'))b.setAttribute('aria-pressed',String(b.dataset.anatomy===key));
}
function anatomyMounter(){
 selectStation(activeStation===4?4:3);
 setAnatomyFocus('mounter','노즐과 레일이 어떻게 맞물리는지 단계별로 살펴보세요.');
 if(!renderer){location.hash='assembly-experience';return;}
 $('teaching-assembly').click();
}
for(const b of document.querySelectorAll('[data-anatomy]'))b.addEventListener('click',()=>{
 const key=b.dataset.anatomy;
 ({overview:anatomyOverview,mounter:anatomyMounter,agv:()=>selectFloorAgv(true),r02:selectTransferRobot,r01:selectRobot})[key]();
 if(!renderer&&['agv','r02','r01'].includes(key))location.hash=key+'-map';
});
anatomyStationSelect.addEventListener('change',()=>{teachingView.close();if(anatomyStationSelect.value==='')anatomyOverview();else selectStation(Number(anatomyStationSelect.value));});
$('top-view').addEventListener('click',()=>{teachingView.close();azimuth=0;elevation=1.53;cameraUpdate();});
viewport.addEventListener('wheel',event=>{event.preventDefault();zoom=clampZoom(zoom*Math.exp(event.deltaY*.001));cameraUpdate();},{passive:false});
viewport.addEventListener('pointerdown',event=>{pointers.set(event.pointerId,{x:event.clientX,y:event.clientY});viewport.setPointerCapture(event.pointerId);tapGuard.down(event.pointerId);if(pointers.size===2){const [a,b]=[...pointers.values()];pinchDistance=Math.hypot(a.x-b.x,a.y-b.y);pinchAngle=Math.atan2(b.y-a.y,b.x-a.x);}});
viewport.addEventListener('pointermove',event=>{if(!pointers.has(event.pointerId))return;const prev=pointers.get(event.pointerId),dx=event.clientX-prev.x,dy=event.clientY-prev.y;tapGuard.move(event.pointerId,dx,dy);pointers.set(event.pointerId,{x:event.clientX,y:event.clientY});if(pointers.size===2){const[a,b]=[...pointers.values()],d=Math.hypot(a.x-b.x,a.y-b.y);const angle=Math.atan2(b.y-a.y,b.x-a.x);if(d>=12&&pinchDistance>=12){zoom=clampZoom(zoom*pinchDistance/d);if(pinchAngle!==null){const delta=angle-pinchAngle;azimuth-=Math.atan2(Math.sin(delta),Math.cos(delta));}}pinchDistance=d;pinchAngle=angle;}else if(pointers.size===1){azimuth-=dx*.006;elevation=Math.max(-.15,Math.min(1.53,elevation+dy*.006));}cameraUpdate();});
document.addEventListener('keydown',event=>{if(event.key==='Escape'){if(teachingView?.active)teachingView.close();else clearPartSelection();}});
$('placement-clear').addEventListener('click',clearPartSelection);
function pointerEnd(event){const clicked=tapGuard.end(event.pointerId);pointers.delete(event.pointerId);pinchDistance=0;pinchAngle=null;if(clicked&&renderer&&!teachingView.active){const rect=viewport.getBoundingClientRect(),ray=new THREE.Raycaster();ray.setFromCamera(new THREE.Vector2((event.clientX-rect.left)/rect.width*2-1,-(event.clientY-rect.top)/rect.height*2+1),camera);const hits=ray.intersectObjects([...boardMeshes.values()],true);if(hits.length){let obj=hits[0].object;while(obj&&!obj.userData.boardId)obj=obj.parent;if(obj){clearPartSelection();selected=obj.userData.boardId;updateUI();}}else{if(floorAgvView&&ray.intersectObject(floorAgvView.root,true).length){selectFloorAgv(true);return;}if(transferRobot&&ray.intersectObject(transferRobot.root,true).length){selectTransferRobot();return;}if(robotCell&&ray.intersectObject(robotCell.root,true).length){selectRobot();return;}const m=ray.intersectObjects(machines,true);if(m.length){let obj=m[0].object;while(obj&&obj.userData.station===undefined)obj=obj.parent;if(obj)selectStation(obj.userData.station);}}}}
viewport.addEventListener('pointerup',pointerEnd);viewport.addEventListener('pointercancel',event=>{tapGuard.end(event.pointerId,true);pointers.delete(event.pointerId);pinchDistance=0;pinchAngle=null;});
viewport.addEventListener('keydown',event=>{if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','+','-'].includes(event.key))return;event.preventDefault();if(event.key==='ArrowLeft')azimuth-=.1;if(event.key==='ArrowRight')azimuth+=.1;if(event.key==='ArrowUp')elevation=Math.min(1.53,elevation+.1);if(event.key==='ArrowDown')elevation=Math.max(-.15,elevation-.1);if(event.key==='+')zoom=clampZoom(zoom/1.2);if(event.key==='-')zoom=clampZoom(zoom*1.2);cameraUpdate();});

function paintAnatomyHighlight(source){
 if(anatomyOutline)anatomyOutline.visible=false;
 if(teachingView?.active||introBusy||anatomyFocus==='overview')return;
 let target;
 if(anatomyFocus==='agv'||anatomyFocus==='agv-route'){
  target=floorAgvView?.root.getObjectByName('synthetic-material-tray');
  if(anatomyFocus==='agv'){const p=floorAgv.pose;targetX=p.x;targetZ=p.z;cameraUpdate();}
 }else if(anatomyFocus==='r02') target=transferRobot?.root.getObjectByName('anatomy-gripper');
 else if(anatomyFocus==='r01') target=robotCell?.root.getObjectByName('anatomy-gripper');
 else if(anatomyFocus==='mounter')target=heads.find(({stage})=>stage===activeStation)?.head;
 else if(anatomyFocus==='station'){
  const group=machines[activeStation];
  const board=source.boards.find(b=>b.id===selected&&b.stage===activeStation&&!b.done)??source.boards.find(b=>b.stage===activeStation&&!b.done);
  target=group?.userData.scan??heads.find(({stage})=>stage===activeStation)?.head??(board&&boardMeshes.get(board.id)?.userData.pcb)??group?.userData.lamp;
 }
 if(!target)return;
 target.updateWorldMatrix(true,true);
 if(!anatomyOutline){anatomyOutline=new THREE.BoxHelper(target,0x88ffe3);anatomyOutline.material.depthTest=false;anatomyOutline.renderOrder=5;scene.add(anatomyOutline);}
 anatomyOutline.setFromObject(target);
 anatomyOutline.visible=true;
}

function draw(source=sim,paint=true){if(!renderer||!scene)return;const transferBoard=activeTransferBoard(source.boards);for(const b of source.boards){const mesh=boardMeshes.get(b.id)||makeBoard(b),stage=Math.max(0,Math.min(10,b.stage));const from=positions[stage]-widths[stage]/2-.24,to=positions[stage]+widths[stage]/2+.24;mesh.position.set(b.done?positions[10]+1.3:from+(to-from)*b.progress,1.11,b.done?((Number(b.id.slice(-3))-1)%6)*.15:0);const transfer=b===transferBoard?transferPose(b):null;if(transfer?.position){const p=transfer.position;mesh.position.set(positions[TRANSFER_STAGE]+p.x,p.y,p.z);}const pose=robotPose(b);if(pose.position){const stack=pose.phase==='내려놓기 완료'?(Number(b.id.slice(-3))-1)*.025:0;mesh.position.set(positions[9]+pose.position.x,pose.position.y+stack,pose.position.z);}
 mesh.visible=!b.done||b.id===selected;const placed=placementPose(b).placed;mesh.userData.chips.forEach((chip,index)=>{chip.visible=index<placed;});const a=assess(b);mesh.userData.pcb.material.color.setHex(a.level==='danger'?color.red:a.level==='warn'?color.amber:0x287c63);if(b.id===selected){selectionRing.position.set(mesh.position.x,1.2,mesh.position.z);}}
 for(let i=0;i<machines.length;i++){const group=machines[i],hasFault=source.boards.some(b=>b.stage===i&&assess(b).level!=='normal');group.userData.lamp.material.color.setHex(hasFault?color.amber:color.mint);if(group.userData.scan)group.userData.scan.position.y=1.2+.2*(1+Math.sin(source.time*4));}
 robotCell?.update(source.boards,selected);
 transferRobot?.update(source.boards,source.time);
 floorAgvView?.update(floorAgv.pose);
 for(const {head,stage} of heads){const board=source.boards.find(b=>b.stage===stage),pose=placementPose(board);head.position.set(board?(-widths[stage]/2-.24+(widths[stage]+.48)*board.progress)+pose.x:0,pose.y,pose.z);}for(const [stage,detail] of placementDetails){const board=source.boards.find(b=>b.stage===stage);detail.update(board,board?-widths[stage]/2-.24+(widths[stage]+.48)*board.progress:0);}
 if(paint){
  paintAnatomyHighlight(source);
  if(teachingView?.active)teachingView.render(renderer,performance.now());
  else renderer.render(scene,camera);
 }
}
if(reducedMotion.matches)sim.running=false;
reducedMotion.addEventListener('change',()=>{if(reducedMotion.matches){sim.running=false;updateUI();}});
sim.advance(.001);updateUI();let last=performance.now(),lastUI=0;
function frame(now){const dt=Math.min((now-last)/1000,.1);last=now;if(introBusy){requestAnimationFrame(frame);return;}if(!document.hidden)sim.advance(dt*sim.speed);floorAgv.update(sim.time);if(now-lastUI>100){updateUI();lastUI=now;}draw();requestAnimationFrame(frame);}requestAnimationFrame(frame);

// Optional browser agent surface. Uses the same validated actions as the visible UI.
if(document.modelContext?.registerTool){const lifecycle=new AbortController();addEventListener('pagehide',()=>lifecycle.abort(),{once:true});for(const tool of[
 {name:'read_smt_simulation',description:'Read the synthetic SMT run. No real factory or AI model is connected.',inputSchema:{type:'object',properties:{},additionalProperties:false},annotations:{readOnlyHint:true},execute:()=>sim.snapshot()},
 {name:'stage_smt_fault',description:'Arm one synthetic fault for the next PCB, replacing any pending fault.',inputSchema:{type:'object',properties:{fault:{type:'string',enum:Object.keys(FAULTS).filter(fault=>fault!=='temperature')}},required:['fault'],additionalProperties:false},annotations:{readOnlyHint:false},execute:input=>{if(!input||Object.keys(input).length!==1||!Object.hasOwn(FAULTS,input.fault))throw new Error('Invalid fault');arm(input.fault);return {pending_fault:sim.pending};}}
 ]){try{Promise.resolve(document.modelContext.registerTool(tool,{signal:lifecycle.signal})).catch(()=>{});}catch{}}}

// The introduction uses its own seeded run and camera. Restore the live view on every exit.
let introBoardIds;
mountIntro({scene,positions,available:()=>Boolean(renderer&&scene&&machines.length===11),
 begin(){clearPartSelection();introBoardIds=new Set(boardMeshes.keys());introBusy=true;selectionRing.visible=false;if(anatomyOutline)anatomyOutline.visible=false;},
 update(sample,station){
  const ids=new Set(sample.boards.map(b=>b.id));
  for(const [id,mesh] of boardMeshes)if(!ids.has(id))mesh.visible=false;
  draw(sample,false);for(const m of machines)m.userData.cover.visible=m.userData.station!==station;
  for(const sprite of machineLabels)sprite.visible=false;
 },
 end(){
  if(!introBusy)return;
  for(const [id,mesh] of boardMeshes)if(!introBoardIds.has(id)){
   scene.remove(mesh);mesh.traverse(o=>{o.geometry?.dispose();o.material?.dispose();});boardMeshes.delete(id);
  }
  introBusy=false;selectionRing.visible=true;updateInterior();draw();
 }
});
