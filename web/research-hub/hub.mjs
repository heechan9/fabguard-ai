import {entries,runExamples,recordedEtch} from './model.mjs';
const $=id=>document.getElementById(id);
const el=(tag,text,cls)=>{const e=document.createElement(tag);if(text!==undefined)e.textContent=text;if(cls)e.className=cls;return e;};
function card(title,kind,detail,state,path,linkText='상세 연구실 →'){const a=el('article');if(state)a.dataset.state=state;a.append(el('span',kind,'kind'),el('h3',title),el('p',detail));if(path){const link=el('a',linkText);link.href=path;a.append(link);}return a;}
const controls = {
 ko: {title:'02 · 독립 합성 예제 실행', help:'합성 프로브 측정점을 확인하고 보류 이유를 읽어 보세요. 아래 다섯 연구실은 각자의 입력으로 계산합니다.', language:'예제 언어', label:'예제 묶음', reference:'기준 예제', gap:'근거 누락 / 악화 예제', run:'예제 실행', idle:'미실행', changed:'조건 변경 · 예제를 실행하세요.', busy:'독립 예제 계산 중', error:'실행 결과 미확인', probe:'합성 프로브', link:'상세 연구실 →', states:{descriptive:'기술통계 / 합성 결과',withheld:'근거 보류 / 일부 결과만',unavailable:'실행 결과 미확인'}},
 en: {title:'02 · Run independent synthetic examples', help:'Check the synthetic probe points and see why a point was withheld. The five labs below use separate inputs.', language:'Example language', label:'Example set', reference:'Reference example', gap:'Missing evidence / deterioration', run:'Run example', idle:'Not run', changed:'Selection changed. Run the example.', busy:'Running independent examples', error:'Result unavailable', probe:'Synthetic probe', link:'Open lab →', states:{descriptive:'Descriptive synthetic result',withheld:'Evidence withheld / partial result',unavailable:'Result unavailable'}}
};
const englishNames = {probe:'Probe station', tft:'TFT curve reconstruction', afm:'AFM surface comparison', nand:'3D NAND channel hole', lam:'LAM 9600 etch'};
const language = $('example-language');
language.value = new URLSearchParams(location.search).get('lang') === 'en' ? 'en' : 'ko';
let version = 0;
let guideStep = null;
const guideModes = ['reference', 'gap'];
const guideCopy = {
 ko: {
  start:'3단계 안내 시작', previous:'이전', next:'다음', restart:'다시 시작', exit:'안내 종료',
  titles:['기준 예제 읽기','접촉 근거가 빠진 예제 읽기','보류된 점 재확인하기'],
  notes:['분모는 계획한 합성 측정점 수이고, 분자는 비교에 필요한 근거를 갖춘 점 수입니다.',
   '보류된 점도 분모에 남습니다. 결과에 표시된 이유를 확인하세요.',
   '탐침 접촉 근거가 빠지면 해당 점의 비교를 보류합니다. 담당자가 접촉 기록을 확인한 뒤 그 점을 다시 검토합니다.'],
  scope:'합성 예제에서 근거를 확인하는 절차입니다. 실제 장비의 측정 성능은 평가하지 않았습니다.'
 },
 en: {
  start:'Start three-step guide', previous:'Previous', next:'Next', restart:'Restart', exit:'Exit guide',
  titles:['Read the reference example','Read the example with missing contact evidence','Recheck a withheld point'],
  notes:['The denominator counts planned synthetic points. The numerator counts points with enough evidence for comparison.',
   'Withheld points stay in the denominator. Read the reason in the result.',
   'When probe contact is undocumented, comparison for that point is withheld. A reviewer checks the contact record before reconsidering the point.'],
  scope:'This guide demonstrates an evidence check on synthetic inputs. Measured equipment performance has not been evaluated.'
 }
};

function clear(message = controls[language.value].changed) {
 version++;
 $('outputs').replaceChildren();
 $('outputs').removeAttribute('aria-busy');
 $('status').textContent = message;
}

function setLanguage(initial = false) {
 const copy = controls[language.value];
 $('examples').lang = language.value;
 $('example-title').textContent = copy.title;
 $('example-help').textContent = copy.help;
 $('language-label').textContent = copy.language;
 $('example-label').textContent = copy.label;
 for (const option of $('example').options) option.textContent = copy[option.value];
 $('run').textContent = copy.run;
 const guide = guideCopy[language.value];
 $('guide-start').textContent = guide.start;
 $('guide-prev').textContent = guide.previous;
 $('guide-exit').textContent = guide.exit;
 $('guide-start').hidden = guideStep !== null;
 if (guideStep === null) clear(initial ? copy.idle : copy.changed);
 else showGuideStep(guideStep, false);
}

async function run(mode, guided = false) {
 const id = ++version;
 const lang = language.value;
 const copy = controls[lang];
 $('outputs').replaceChildren();
 $('outputs').setAttribute('aria-busy','true');
 $('status').textContent = copy.busy;
 try {
  const results = await runExamples(mode, undefined, undefined, lang);
  if (id !== version) return;
  if (!guided) for (const r of results) {
   const entry = entries.find(e => e.id === r.id);
   const name = lang === 'en' ? englishNames[r.id] : entry.name;
   $('outputs').append(card(name, copy.states[r.state], r.detail, r.state, entry.path, copy.link));
  }
  const probe = results.find(r => r.id === 'probe');
  $('status').textContent = `${copy[mode]} · ${copy.probe}: ${probe.detail}`;
  if (guided && probe.state !== 'unavailable') $('guide-note').textContent = guideCopy[lang].notes[guideStep];
 } catch {
  if (id === version) $('status').textContent = copy.error;
 } finally {
  if (id === version) $('outputs').removeAttribute('aria-busy');
 }
}
// Guided and standalone runs share the same version counter and live result.
function showGuideStep(step, focusHeading = true) {
 guideStep = step;
 const guide = guideCopy[language.value];
 const explanationOnly = step === guideModes.length;
 $('guide-heading').hidden = false;
 $('guide-nav').hidden = false;
 $('guide-start').hidden = true;
 $('example').labels[0].hidden = true;
 $('run').hidden = true;
 $('guide-heading').textContent = `${step + 1} / ${guide.titles.length} · ${guide.titles[step]}`;
 $('guide-note').textContent = explanationOnly ? guide.notes[step] : '';
 $('guide-prev').disabled = step === 0;
 $('guide-next').textContent = explanationOnly ? guide.restart : guide.next;
 if (focusHeading) $('guide-heading').focus();
 if (explanationOnly) {
  clear(guide.scope);
  return;
 }
 run(guideModes[step], true);
}

function exitGuide() {
 guideStep = null;
 $('guide-heading').hidden = true;
 $('guide-nav').hidden = true;
 $('guide-start').hidden = false;
 $('example').labels[0].hidden = false;
 $('run').hidden = false;
 clear(controls[language.value].idle);
 $('guide-start').focus();
}

async function recorded(){const d=await recordedEtch();$('recorded').replaceChildren();if(!d){$('recorded').append(el('p','공개 집계 모듈 미확인 — 숫자 표시 보류'));return;}for(const [key,title] of [['sensor','A · 장비 센서와 OES'],['early','B · 전체 기록과 초기 20회']]){const x=d[key];$('recorded').append(card(title,'공개 오프라인 집계',x.n+'장 · 검사 '+x.k+'장 · 의도적 이상 '+x.positive+'장; '+x.baseline+' → '+x.candidate+'건 포착; 현장 개선 미검증'+(key==='early'?' · 차수 33 평균 정밀도(AP) '+d.earlyBatch33AP.baseline.toFixed(3)+' → '+d.earlyBatch33AP.candidate.toFixed(3)+' 하락; 전체 순위 품질 개선의 근거가 아님':''),null,'/lam9600/index.html'));}}
setLanguage(true);
language.addEventListener('change', () => setLanguage());
$('example').addEventListener('change', () => clear());
$('run').addEventListener('click', () => run($('example').value));
$('guide-start').addEventListener('click', () => showGuideStep(0));
$('guide-prev').addEventListener('click', () => showGuideStep(guideStep - 1));
$('guide-next').addEventListener('click', () => showGuideStep((guideStep + 1) % guideCopy[language.value].titles.length));
$('guide-exit').addEventListener('click', exitGuide);
recorded();

// Reload can restore a fragment's scroll offset without restoring its tab order.
if (['#review', '#feedback'].includes(location.hash) &&
    performance.getEntriesByType('navigation')[0]?.type === 'reload' &&
    document.activeElement === document.body) {
  document.getElementById(location.hash.slice(1))?.focus({preventScroll: true});
}
