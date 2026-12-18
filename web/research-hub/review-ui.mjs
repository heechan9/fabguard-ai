import {compare, inputs} from './review.mjs';

const titles = ['① 종합 점수 차이', '② 일대일 최소 점수 차이', '③ 정상 예측 검토 유지 + ②'];
const budget = document.getElementById('review-budget');
const truth = document.getElementById('review-truth');

function element(tag, text) {
  const node = document.createElement(tag);
  node.textContent = text;
  return node;
}

function render() {
  const k = Number(budget.value);
  const {rows, results, wrong} = compare(k, truth.value);
  document.getElementById('review-title').textContent = '같은 ' + k + '개를 다시 봐도';
  document.getElementById('review-denominator').textContent =
    '전체 오답 ' + wrong + '개 중 각 재검토 목록에 포함된 수';
  const countsList = document.getElementById('review-counts');
  countsList.replaceChildren(...results.slice(0, 2).map(({caught}, i) => {
    const item = document.createElement('div');
    item.append(element('dt', '방식 ' + (i + 1)), element('dd', caught + '개'));
    return item;
  }));
  const cards = results.map(({ids, caught, missed, falseNormal}, i) => {
    const card = document.createElement('article');
    const strip = document.createElement('div');
    strip.className = 'review-strip';
    strip.setAttribute('aria-hidden','true');
    for (const {id, prediction, truth} of rows) {
      const cell = element('span', id);
      if (ids.includes(id)) cell.classList.add('picked');
      if (prediction !== truth) cell.classList.add('wrong');
      cell.append(element('b', prediction !== truth ? '×' : '·'));
      strip.append(cell);
    }
    const score = element('p', '재검토 목록에 포함된 오답 ');
    score.append(element('strong', caught + '개 / 전체 오답 ' + wrong + '개'));
    card.append(element('h3', titles[i]), strip, score,
      element('p', '검토 순서  ' + ids.join(' → ')),
      element('p', '검토 밖 오답 ' + missed + '개 · 그중 정상 오인 ' + falseNormal + '개'));
    return card;
  });
  document.getElementById('review-results').replaceChildren(...cards);
  document.getElementById('review-rows').replaceChildren(...rows.map(row => {
    const tr = document.createElement('tr');
    if (row.prediction !== row.truth) tr.className = 'wrong';
    const id = element('th', row.id);
    id.scope = 'row';
    tr.append(id, ...[row.prediction, row.truth, row.gap.toFixed(3), row.margin.toFixed(3)]
      .map(value => element('td', value)));
    return tr;
  }));
  const counts = results.map((result, i) => titles[i] + ' ' + result.caught + '개').join(', ');
  document.getElementById('review-summary').textContent =
    '합성 시료 ' + rows.length + '개 중 ' + k + '개 재검토. 전체 오답 ' + wrong + '개 중 재검토 목록에 포함된 오답은 ' + counts + '입니다.';
}

const tiles = document.getElementById('review-samples');
tiles.replaceChildren(...inputs.map(([id]) => element('li', id)));
const show = document.getElementById('review-show');
show.addEventListener('click', () => {
  document.getElementById('review-intro').hidden = true;
  document.getElementById('review-example').hidden = false;
  render();
  document.getElementById('review-title').focus();
});
show.disabled = false;
for (const control of [budget, truth]) {
  control.addEventListener('change', render);
  control.disabled = false;
}

// Replay fixed records for one synthetic sample. Navigation never creates a decision.
const lotStep = document.getElementById('lot-step');
const lotNote = document.getElementById('lot-note');
const lotNext = document.getElementById('lot-next');
const lotScenario = document.getElementById('lot-scenario');
const scenarioLabel = document.getElementById('lot-scenario-label');
const recommendation = lotNote.textContent;
const stepTitles = [lotStep.textContent, '2. 검사 담당자 재검사', '3. 품질 엔지니어 판정 기록'];
const nextLabels = [lotNext.textContent, '엔지니어 기록 보기', '처음부터 보기'];
const lotRecords = {
  complete: [
    recommendation,
    '검사 담당자가 같은 시료의 막 두께를 다시 측정해 R-01에 107 µm를 기록했습니다. 엔지니어 검토 전까지 최종 판정은 미확정입니다.',
    '품질 엔지니어는 M-01과 R-01을 대조하고, 재검사값 107 µm도 예시 상한을 넘은 것을 확인했습니다. S-01의 최종 판정을 “기준 이탈”로 기록했습니다.',
  ],
  missing: [
    recommendation,
    '검사 담당자의 재검사 기록 R-01에 막 두께 값이 없습니다. 같은 시료를 다시 확인해야 하며 최종 판정은 미확정입니다.',
    '품질 엔지니어는 R-01에 재검사값이 없어 S-01의 판정을 보류하고 재측정을 요청했습니다. 최종 합격·불합격은 미확정입니다.',
  ],
};
let lotStage = 0;

lotScenario.addEventListener('change', () => {
  lotNote.textContent = lotRecords[lotScenario.value][lotStage];
});
lotNext.addEventListener('click', () => {
  lotStage = (lotStage + 1) % stepTitles.length;
  if (lotStage === 0) lotScenario.value = 'complete';
  scenarioLabel.hidden = lotStage !== 1;
  lotStep.textContent = stepTitles[lotStage];
  lotNote.textContent = lotRecords[lotScenario.value][lotStage];
  lotNext.textContent = nextLabels[lotStage];
  lotStep.focus();
});
