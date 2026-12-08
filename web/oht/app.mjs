import {OhtSimulation,poseAt} from './model.mjs';
const reduceMotion=matchMedia('(prefers-reduced-motion: reduce)');
const $=id=>document.getElementById(id),sim=new OhtSimulation();
const english={wheelHint:'On desktop, focus the 3D picture before scrolling to zoom.',turnLeft:'↶ Rotate left',turnRight:'↷ Rotate right',turnReset:'Reset angle',cameraFollow:'Follow wafer carrier',zoomOut:'− Zoom out',zoomIn:'＋ Zoom in',zoomHome:'Reset size',zoomHint:'Drag with one finger to orbit. Pinch or twist with two fingers.',playHint:'Press Play. Watch it pick up at A and lower at B.',ackDetails:'Checking versus restarting',ackShort:'Recording a check does not clear the delay.',guideTitle:'Overhead transfer diagram',guideToggle:'Motion diagram',portA:'A · departure',portB:'B · arrival',expertSequence:'Expert details · transfer sequence',skip:'Skip to concept',smt:'Separate SMT / floor AGV',secom:'Real SECOM analysis',title:'Travel overhead. Lower to the load port.',lead:'Follow one wafer carrier (FOUP) as it travels overhead from A to B.',boundary:'Simulated transfer · No connection to real equipment',scene:'OHT-01 · Overhead transport concept',synthetic:'Synthetic geometry · Not physical dimensions',fallback:'3D is unavailable. The motion diagram follows the same simulation.',sceneLabel:'A ← Ceiling rail · Hoist · Synthetic FOUP → B',overview:'Overview',cameraA:'View load port A',cameraB:'View load port B',cameraNote:'Tap the carrier in 3D to follow it. Only the camera changes.',controlTitle:'PLAY THE EXPLANATION',caseLabel:'Illustrative case',normal:'Basic transfer · A → B',delay:'Long stop at B · Delay check',caseNote:'Changing cases resets time to zero and pauses.',play:'Play',reset:'Reset · Pause',replay:'Replay from start',clock:'Illustrative time',carrier:'FOUP location',ack:'Record a human check',ackNote:'This only records a check in this page. It is not recovery, delay clearance or work approval. Delay remains until reset, case change or Replay. Replay starts a new illustrative run, not recovery.',howTitle:'One container, continuous transfer',how:'Approach → stop → lower and pick → raise → travel to B → stop → lower and place → raise empty → return empty. The single container belongs to A, the hoist or B, never multiple places.',delayTitle:'How to read the long stop',delayBody:'The delay case stops for 8 illustrative seconds after arrival at B, then indicates a delay. The container stays on the vehicle; it never restarts automatically. A human check is not recovery. This timing is not an equipment threshold.',limitsTitle:'What this scene does not do',limits:'Separate from the SMT PCB line and floor AGV. SECOM, UR3 and Fledge sensors do not drive motion. No SLAM, real motion control, physical clearance, collision or safety validation, logistics optimization or throughput prediction. No manufacturer designs, models or logos are reproduced.',sourcesTitle:'Public terminology references',sources:'Muratec describes the basic ceiling-track, lifting-hoist and load-port-access concept. Daifuku presents Cleanway overhead cleanroom transport. These sources do not validate this synthetic geometry, timing or performance.'};
const korean=new Map([...document.querySelectorAll('[data-copy]')].map(el=>[el,el.textContent]));
let useGuide=false,webglFailed=false;
const orbit={yaw:Math.atan2(.35,1),pitch:Math.atan2(.55,Math.hypot(.35,1))};
const turnIds=['oht-turn-left','oht-turn-right','oht-turn-reset'];
let en=new URLSearchParams(location.search).get('lang')==='en',focus='overview',renderer,scene,camera,view,frame,lastStatus='';
const phases={approach:['A로 접근','Approach A'],'stop-a':['A 정차','Stop at A'],'lower-pick':['하강 · 집기 준비','Lower to pick'],pick:['A에서 집기','Pick at A'],'raise-loaded':['용기와 상승','Raise loaded'],'travel-loaded':['B로 이동','Travel to B'],'stop-b':['B 정차','Stop at B'],'lower-place':['하강 · 놓기 준비','Lower to place'],place:['B에 놓기','Place at B'],'raise-empty':['빈 호이스트 상승','Raise empty'],'return-empty':['빈 차량 복귀','Return empty'],complete:['완료 · B에 용기','Complete · container at B'],'long-stop':['B에서 긴 정차','Long stop at B'],delayed:['지연 · 사람 확인 필요','Delayed · human check needed']};
function words(ko,eng){return en?eng:ko;}
function setText(id,text){if($(id).textContent!==text)$(id).textContent=text;}
function render(){
 const active=document.activeElement,p=sim.pose;
 const text=`${words(sim.running?'재생 중':'정지',sim.running?'Playing':'Paused')} · ${phases[p.phase][en?1:0]}`;
 if(text!==lastStatus){$('status').textContent=text;lastStatus=text;}
 $('status').dataset.phase=p.phase;
 const time=sim.time.toFixed(1);if($('clock').value!==time)$('clock').value=time;
 setText('carrier-location',p.owner==='hoist'?words('호이스트에 부착','Attached to hoist'):p.owner==='port-a'?words('로드포트 A','Load port A'):words('로드포트 B','Load port B'));
 setText('play',reduceMotion.matches?words('다음 단계','Next step'):sim.running?words('일시정지','Pause'):words('재생','Play'));
 setText('play-hint',reduceMotion.matches?words('동작 줄이기: 버튼을 누를 때마다 한 단계씩 바뀝니다.','Reduced motion: advance one phase at a time.'):words('재생을 누르고, A에서 집어 B에 내려놓는 모습을 보세요.','Press Play. Watch it pick up at A and lower at B.'));$('play').disabled=sim.time>=sim.end;
 $('ack').disabled=!p.delayed||sim.acknowledged;
 $('delay-state').dataset.delayed=String(p.delayed);
 setText('delay-state',p.delayed?words('지연 유지 · 확인 기록으로 해제되지 않음','Delay latched · a check does not clear it'):words('지연 미표시 · 실제 장비 정상 판정 아님','No delay indication · not a real-equipment health verdict'));
 setText('ack-state',sim.acknowledged?words(`확인 기록 있음 · 설명 시간 ${sim.ackTime.toFixed(1)}초 · 지연 유지`,`Check recorded · illustrative time ${sim.ackTime.toFixed(1)}s · delay remains`):words('확인 기록 없음','No check recorded'));
 if(active===$('play')&&$('play').disabled)$('replay').focus();
 if(active===$('ack')&&$('ack').disabled&&sim.acknowledged)$('ack-state').focus();
 view?.update(p,focus==='follow');
 if(focus==='follow'&&renderer&&!renderer.domElement.hidden)refreshCamera();
 if(useGuide || !renderer) updateDiagram(p);
 const beat=p.phase==='travel-loaded'?'travel':p.phase.startsWith('lower')?'lower':'stop';
 $('viewport').dataset.beat=beat;
 setText('oht-beat',phases[p.phase][en?1:0]);
}
function updateDiagram(p){
 const x=v=>340+35*v,y=v=>249-(v-1.65)*44;
 const hx=x(p.x),hy=y(p.hoistY),cx=x(p.carrierX),cy=y(p.carrierY);
 $('oht-guide-vehicle').setAttribute('transform','translate('+hx+' 0)');
 $('oht-guide-belt').setAttribute('d','M'+(hx-12)+' 114V'+(hy-24)+'m24 0V114');
 $('oht-guide-hoist').setAttribute('transform','translate('+hx+' '+hy+')');
 $('oht-guide-foup').setAttribute('transform','translate('+cx+' '+cy+')');
 $('oht-guide-beacon').setAttribute('fill',p.delayed?'#ff8560':'#8df2df');
 $('oht-drop-line').setAttribute('transform','translate('+(hx-480)+' 0)');
}
function applyGestureMode(){
 const diagram=useGuide||!renderer||webglFailed;
 for(const id of turnIds)$(id).disabled=diagram;
 if(diagram)setText('oht-gesture-hint',words('도해는 두 손가락으로 크기를 바꿀 수 있어요. 회전은 3D 화면에서만 됩니다.','Pinch to zoom the diagram. Rotation is available in the 3D scene only.'));
 else setText('oht-gesture-hint',words('한 손가락으로 돌리고, 두 손가락으로 확대하거나 비틀어 보세요.','Drag with one finger to orbit. Pinch or twist with two fingers.'));
}
function syncView(){
 const diagram=useGuide||!renderer||webglFailed;
 $('oht-guide').toggleAttribute('hidden',!diagram);
 $('oht-guide-toggle').setAttribute('aria-pressed',String(diagram));
 $('oht-guide-toggle').disabled=webglFailed;
 if(renderer)renderer.domElement.hidden=diagram;
 for(const b of document.querySelectorAll('[data-camera]'))b.disabled=diagram;
 applyGestureMode();
 if(diagram)updateDiagram(sim.pose);
}
$('oht-guide-toggle').addEventListener('click',()=>{useGuide=!useGuide;syncView();if(!useGuide)resize();});
function canvasLabel(){return words('설명용 OHT 3D 장면. 아래 상태 설명과 시점 버튼을 사용하세요.','Explanatory OHT 3D scene. Use the text status and view buttons below.');}
function language(){
 document.documentElement.lang=en?'en':'ko';
 for(const [el,ko]of korean)el.textContent=en?english[el.dataset.copy]:ko;
 $('language').textContent=en?'한국어':'English';$('language').lang=en?'ko':'en';
 document.querySelector('nav').setAttribute('aria-label',words('주요 화면','Navigation'));
 document.querySelector('.camera-controls').setAttribute('aria-label',words('시점 선택','Camera views'));
 document.querySelector('.oht-orbit').setAttribute('aria-label',words('3D 회전','3D rotation'));
 applyGestureMode();
 document.querySelector('.oht-zoom').setAttribute('aria-label',words('화면 확대·축소','Zoom controls'));
 lastStatus='';if(renderer)renderer.domElement.setAttribute('aria-label',canvasLabel());render();
}
$('language').addEventListener('click',()=>{en=!en;const url=new URL(location.href);if(en)url.searchParams.set('lang','en');else url.searchParams.delete('lang');history.replaceState(null,'',url);language();});

function stepWithoutMotion(){
 const phase=sim.pose.phase;
 // All phase boundaries in the illustrative model are on whole seconds.
 let next=Math.min(sim.end,Math.floor(sim.time)+1);
 while(next<sim.end&&poseAt(next,sim.scenario).phase===phase)next+=1;
 sim.play();sim.advance(next-sim.time);sim.pause();
}
$('play').addEventListener('click',()=>{if(reduceMotion.matches)stepWithoutMotion();else if(sim.running)sim.pause();else sim.play();render();});
reduceMotion.addEventListener('change',()=>{if(reduceMotion.matches)sim.pause();render();});
$('reset').addEventListener('click',()=>{sim.reset();render();});
$('replay').addEventListener('click',()=>{if(reduceMotion.matches)sim.reset();else sim.replay();render();});
$('scenario').addEventListener('change',()=>{sim.reset($('scenario').value);render();});
$('ack').addEventListener('click',()=>{sim.acknowledge();render();});
document.addEventListener('visibilitychange',()=>{if(document.hidden){sim.pause();render();}});
$('scenario').value=sim.scenario;
language();
function fallback(){webglFailed=true;useGuide=true;$('view-error').hidden=false;syncView();}
let resize=()=>{},refreshCamera=()=>{};syncView();

let zoom=1,pinch=null;
const zoomControls=['oht-zoom-out','oht-zoom-in','oht-zoom-home'];
function changeZoom(value){
 zoom=Math.max(.8,Math.min(3,value));
 $('viewport').style.setProperty('--oht-zoom',String(zoom));
 $('viewport').dataset.zoom=zoom.toFixed(2);
 if(camera){camera.zoom=zoom;camera.updateProjectionMatrix();}
 $(zoomControls[0]).disabled=zoom<=.8;
 $(zoomControls[1]).disabled=zoom>=3;
}
$(zoomControls[0]).addEventListener('click',()=>changeZoom(zoom/1.25));
$(zoomControls[1]).addEventListener('click',()=>changeZoom(zoom*1.25));
$(zoomControls[2]).addEventListener('click',()=>changeZoom(1));
const gesture=$('viewport');
function fingerDistance(t){return Math.hypot(t[0].clientX-t[1].clientX,t[0].clientY-t[1].clientY);}
function pinchMove(event){
 if(renderer?.domElement.contains(event.target))return;
 if(event.touches.length!==2){pinch=null;return;}
 const distance=fingerDistance(event.touches);
 if(!Number.isFinite(distance)||distance<2)return;
 if(event.cancelable)event.preventDefault();
 if(!pinch)pinch={distance,zoom};
 else changeZoom(pinch.zoom*distance/pinch.distance);
}
gesture.addEventListener('touchstart',pinchMove,{passive:false});
gesture.addEventListener('touchmove',pinchMove,{passive:false});
for(const name of ['touchend','touchcancel'])gesture.addEventListener(name,()=>{pinch=null;},{passive:true});
changeZoom(1);

const initialOrbit={...orbit};
function setOrbit(yaw,pitch){
 orbit.yaw=Math.atan2(Math.sin(yaw),Math.cos(yaw));
 orbit.pitch=Math.max(-.2,Math.min(1.38,pitch));
 $('viewport').dataset.yaw=orbit.yaw.toFixed(3);
 $('viewport').dataset.pitch=orbit.pitch.toFixed(3);
 refreshCamera();
}
function resetOrbit(){setOrbit(initialOrbit.yaw,initialOrbit.pitch);}
$(turnIds[0]).addEventListener('click',()=>setOrbit(orbit.yaw+.24,orbit.pitch));
$(turnIds[1]).addEventListener('click',()=>setOrbit(orbit.yaw-.24,orbit.pitch));
$(turnIds[2]).addEventListener('click',resetOrbit);
function bindOrbit(canvas,onTap){
 canvas.tabIndex=0;
 canvas.addEventListener('wheel',event=>{
  if(document.activeElement!==canvas&&!event.ctrlKey&&!event.metaKey)return;
  if(!event.cancelable)return;
  event.preventDefault();
  const pixels=event.deltaY*(event.deltaMode===1?16:event.deltaMode===2?Math.max(1,canvas.clientHeight):1);
  changeZoom(zoom*Math.exp(-Math.max(-180,Math.min(180,pixels))*.004));
 },{passive:false});
 const pointers=new Map();let tap=null;
 const pair=()=>{const [a,b]=[...pointers.values()];return a&&b?{distance:Math.hypot(b.x-a.x,b.y-a.y),angle:Math.atan2(b.y-a.y,b.x-a.x)}:null;};
 canvas.addEventListener('pointerdown',e=>{
  if(e.pointerType==='mouse'&&e.button!==0)return;
  if(pointers.size===0)tap={id:e.pointerId,x:e.clientX,y:e.clientY};else tap=null;
  pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});canvas.setPointerCapture(e.pointerId);
 });
 canvas.addEventListener('pointermove',e=>{
  const old=pointers.get(e.pointerId);if(!old)return;
  if(tap&&Math.hypot(e.clientX-tap.x,e.clientY-tap.y)>7)tap=null;
  const before=pair();
  pointers.set(e.pointerId,{x:e.clientX,y:e.clientY});
  if(pointers.size===1){if(tap)return;setOrbit(orbit.yaw-(e.clientX-old.x)*.009,orbit.pitch+(e.clientY-old.y)*.006);return;}
  if(pointers.size!==2||!before)return;
  const after=pair();if(before.distance<8||after.distance<8)return;
  const delta=after.angle-before.angle;
  changeZoom(zoom*after.distance/before.distance);
  setOrbit(orbit.yaw-Math.atan2(Math.sin(delta),Math.cos(delta)),orbit.pitch);
 });
 canvas.addEventListener('pointerup',e=>{if(tap?.id===e.pointerId&&pointers.size===1&&Math.hypot(e.clientX-tap.x,e.clientY-tap.y)<=7)onTap(e);tap=null;pointers.delete(e.pointerId);});
 for(const name of ['pointercancel','lostpointercapture'])canvas.addEventListener(name,e=>{tap=null;pointers.delete(e.pointerId);});
}

for(const button of document.querySelectorAll('[data-camera]'))button.addEventListener('click',()=>{focus=button.dataset.camera;changeZoom(1);resetOrbit();for(const b of document.querySelectorAll('[data-camera]'))b.setAttribute('aria-pressed',String(b===button));resize();});
// Text controls and time must not depend on successful or prompt WebGL imports.
let last;
function tick(now){const dt=last===undefined?0:Math.min(.1,Math.max(0,(now-last)/1000));last=now;sim.advance(dt);render();if(renderer&&!renderer.domElement.hidden){try{renderer.render(scene,camera);}catch{fallback();}}frame=requestAnimationFrame(tick);}
frame=requestAnimationFrame(tick);
window.addEventListener('pagehide',()=>{sim.pause();cancelAnimationFrame(frame);});
window.addEventListener('pageshow',event=>{if(event.persisted){last=undefined;frame=requestAnimationFrame(tick);}});
try{
 const [THREE,{mountOht,cameraPose}]=await Promise.all([import('../smt/vendor/three.module.js'),import('./view.mjs')]);
 scene=new THREE.Scene();camera=new THREE.PerspectiveCamera(42,1,.1,150);changeZoom(zoom);
 renderer=new THREE.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,2));renderer.domElement.setAttribute('aria-label',canvasLabel());renderer.domElement.setAttribute('role','img');renderer.domElement.setAttribute('aria-describedby','oht-gesture-hint oht-wheel-hint');$('viewport').prepend(renderer.domElement);const pick=new THREE.Raycaster();bindOrbit(renderer.domElement,e=>{
  if(!view)return;const bounds=renderer.domElement.getBoundingClientRect();
  if(!bounds.width||!bounds.height)return;
  pick.setFromCamera(new THREE.Vector2(2*(e.clientX-bounds.left)/bounds.width-1,1-2*(e.clientY-bounds.top)/bounds.height),camera);
  if(pick.intersectObject(view.carrier,true).length)document.querySelector('[data-camera=follow]').click();
 });
 scene.add(new THREE.HemisphereLight(0xffffff,0x425869,2));const light=new THREE.DirectionalLight(0xffffff,2.2);light.position.set(2,9,6);scene.add(light);
 view=mountOht(scene,{label(parent,text,x,y,z){const canvas=document.createElement('canvas');canvas.width=256;canvas.height=64;const ctx=canvas.getContext('2d');ctx.fillStyle='#142431';ctx.fillRect(0,0,256,64);ctx.font='bold 32px system-ui';ctx.fillStyle='#edf3f8';ctx.textAlign='center';ctx.fillText(text,128,44);const sprite=new THREE.Sprite(new THREE.SpriteMaterial({map:new THREE.CanvasTexture(canvas),depthTest:false}));sprite.position.set(x,y,z);sprite.scale.set(1.6,.4,1);parent.add(sprite);}});
 const theme=()=>{const dark=document.documentElement.dataset.theme==='dark';scene.background=new THREE.Color(dark?0x14283c:0xaab6c5);view.theme(dark);};theme();new MutationObserver(theme).observe(document.documentElement,{attributes:true,attributeFilter:['data-theme']});
 refreshCamera=()=>cameraPose(camera,camera.aspect,focus,sim.pose,orbit);
 resize=()=>{const el=$('viewport');camera.aspect=el.clientWidth/Math.max(1,el.clientHeight);camera.updateProjectionMatrix();renderer.setSize(el.clientWidth,el.clientHeight);refreshCamera();};new ResizeObserver(resize).observe($('viewport'));syncView();resize();
 renderer.domElement.addEventListener('webglcontextlost',event=>{event.preventDefault();fallback();});
}catch{fallback();}
