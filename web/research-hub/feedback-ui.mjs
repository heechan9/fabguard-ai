import {compareFeedback} from './feedback.mjs';

const byId = key => document.getElementById('feedback-' + key);
const delay = byId('delay');
const mode = byId('mode');

function card(tag, title, value, active) {
  const block = document.createElement(tag);
  if (active) block.classList.add('chosen');
  const head = document.createElement('strong');
  head.textContent = title;
  const note = document.createElement('span');
  note.textContent = value;
  block.append(head, note);
  return block;
}

function refresh() {
  const report = compareFeedback(Number(delay.value), mode.value);
  const {groups, selected, available, hits, gained, lost, reference, failures} = report;
  byId('known').textContent = '과거 36개 중 결과를 받은 시료 ' + available + '개';
  byId('groups').replaceChildren(...groups.map(({tool, count, total}) => {
    const active = selected.some(row => row.tool === tool);
    return card('li', '장비 ' + tool + (active ? ' · 선택' : ''),
      '불합격 ' + count + ' / ' + total, active);
  }));
  byId('picks').replaceChildren(...selected.map(row =>
    card('li', row.id + ' · ' + row.points + '점', row.failed ? '검사 불합격' : '검사 합격', row.failed)));
  const list = values => values.join(', ') || '없음';
  byId('result').textContent = '불합격 ' + failures + '개 중 ' + hits + '개 포착';
  byId('change').textContent = '기준(' + list(reference) + ')과 비교해 새로 찾은 불합격 ' +
    list(gained) + ' · 놓친 불합격 ' + list(lost);
  byId('announce').textContent = byId('known').textContent + '. 검사 대상 ' +
    list(selected.map(row => row.id)) + '. ' + byId('result').textContent + '. ' + byId('change').textContent;
}
delay.addEventListener('change', refresh);
mode.addEventListener('change', refresh);
refresh();
byId('body').hidden = false;
byId('loading').hidden = true;
