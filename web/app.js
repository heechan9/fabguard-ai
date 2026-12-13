import { translateEnglish } from "./english-copy.mjs";
import { explanationScope } from "./explanation-scope.mjs";
import { mountEvidence } from "./smt/evidence.mjs";
import { renderHeroEvidence, renderPortfolioStory, storyEvidence } from "./portfolio-story.mjs";
import { beginnerLines } from "./home-copy.mjs";
import { renderPublicGuide } from "./public-guide.mjs";
import { openDetailsForHash } from "./progressive-disclosure.mjs";
const app = document.querySelector("#app");
document.querySelector('.skip-link')?.addEventListener('click', event => {
  event.preventDefault();
  app.focus({preventScroll: true});
  app.scrollIntoView({behavior: 'auto', block: 'start'});
});
const language = new URLSearchParams(location.search).get("lang") === "en" ? "en" : "ko";
const isEnglish = language === "en";
document.documentElement.lang = language;
if (isEnglish) document.querySelector('meta[name="description"]')?.setAttribute("content", "Offline semiconductor manufacturing risk prioritisation and human review on public data");
let state = { summary: null, risks: null, phase1: null, dkasc: null, globalE2E: null, globalCandidates: null };
let professionalEvidenceHtml = "";

const languageToggle = document.querySelector("#language-toggle");
if (languageToggle) {
  languageToggle.textContent = isEnglish ? "한국어" : "EN";
  languageToggle.setAttribute("aria-label", isEnglish ? "한국어로 전환" : "Switch to English");
  languageToggle.addEventListener("click", () => {
    const params = new URLSearchParams(location.search);
    if (isEnglish) params.delete("lang"); else params.set("lang", "en");
    const query = params.toString();
    location.assign(`${location.pathname}${query ? `?${query}` : ""}${location.hash || "#summary"}`);
  });
}

if (isEnglish) {
  const navLabels = { overview: "Overview", summary: "Project", global: "Global data", risks: "Review queue", limitations: "Validation & limits" };
  document.querySelectorAll("nav a[data-route]").forEach(link => { link.textContent = navLabels[link.dataset.route] || link.textContent; });
  const externalLabels = { '/secom/index.html': 'Semiconductor analysis', '/smt/index.html': '3D process lab', '/equipment/index.html': 'Equipment CSV check', '/robot/ur3/index.html': 'UR3 sensor records', '/research/index.html': 'Research evidence' };
  document.querySelectorAll('.cc-navigation a').forEach(link => { if (externalLabels[link.getAttribute('href')]) link.textContent = externalLabels[link.getAttribute('href')]; });
}

// Keep secondary destinations available without crowding the four primary screens.
const moreNavigation = document.querySelector('.cc-more');
if (moreNavigation) {
  const trigger = moreNavigation.querySelector('summary');
  if (isEnglish) trigger.textContent = 'More screens';
  moreNavigation.querySelectorAll('a').forEach(link => link.addEventListener('click', () => { moreNavigation.open = false; }));
  document.addEventListener('click', event => { if (!moreNavigation.contains(event.target)) moreNavigation.open = false; });
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && moreNavigation.open) { moreNavigation.open = false; trigger.focus(); event.preventDefault(); }
  });
}

const pct = value => `${(Number(value) * 100).toFixed(1)}%`;
const num = (value, digits = 3) => Number(value).toFixed(digits);
const esc = value => String(value ?? "").replace(/[&<>'"]/g, char => ({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"}[char]));
const COUNTRY_CODES = {
  "United States": "us", France: "fr", Germany: "de", Spain: "es", Italy: "it",
  Canada: "ca", Finland: "fi", "South Korea": "kr", Japan: "jp", Taiwan: "tw",
};
const flagImage = (code, label) => { const src = `/assets/flags/${code}.svg`; return `<img class="flag-img" src="${src}" width="40" height="30" alt="${esc(label)} 국기" loading="lazy">`; };
const candidateFlag = candidate => flagImage(COUNTRY_CODES[candidate.country], candidate.country);
const candidateTone = status => status === "PARTIAL E2E" ? "next" : status === "DEFERRED" ? "deferred" : "candidate";
const dataRole = (kind, label) => `<span class="data-role data-role--${kind}"><i aria-hidden="true"></i>${esc(label)}</span>`;

const shortTimestamp = value => {
  const match = String(value ?? "").match(/^\d{4}-(\d{2}-\d{2})[ T](\d{2}:\d{2})/);
  return match ? `${match[1]} ${match[2]}` : String(value ?? "");
};

function validateSummaryDataset(ds) {
  if (!ds || typeof ds !== "object") throw new Error("데이터셋 메타데이터(summary.dataset)가 존재하지 않습니다.");
  const { samples, measurement_features, pass_count, fail_count } = ds;
  if (!Number.isFinite(samples) || samples <= 0) throw new Error("dataset.samples 데이터 계약이 올바르지 않습니다.");
  if (!Number.isFinite(measurement_features) || measurement_features <= 0) throw new Error("dataset.measurement_features 데이터 계약이 올바르지 않습니다.");
  if (!Number.isFinite(pass_count) || pass_count < 0) throw new Error("dataset.pass_count 데이터 계약이 올바르지 않습니다.");
  if (!Number.isFinite(fail_count) || fail_count < 0) throw new Error("dataset.fail_count 데이터 계약이 올바르지 않습니다.");
  if (pass_count + fail_count !== samples) throw new Error("pass_count + fail_count !== samples 데이터 계약 불일치입니다.");
}

function validatePhase1(phase1) {
  if (!phase1 || phase1.status !== "scenario_and_provisional_validation") throw new Error("Phase 1 검증 상태가 올바르지 않습니다.");
  const values = [phase1.ece?.before, phase1.ece?.after, phase1.top10_capture?.low, phase1.top10_capture?.high, phase1.walk_forward?.min, phase1.walk_forward?.max];
  if (!values.every(Number.isFinite)) throw new Error("Phase 1 수치 데이터 계약이 올바르지 않습니다.");
  if (phase1.ece.after > phase1.ece.before) throw new Error("Phase 1 확률 보정 수치가 원본 증거와 일치하지 않습니다.");
  if (phase1.top10_capture.low > phase1.top10_capture.high) throw new Error("Phase 1 신뢰구간 순서가 올바르지 않습니다.");
  if (!Number.isInteger(phase1.walk_forward.folds) || phase1.walk_forward.folds <= 0) throw new Error("Phase 1 walk-forward 구간 수가 올바르지 않습니다.");
  const paired = phase1.paired_model_comparison;
  const pairedValues = [paired?.paired_repeats, paired?.mean_difference, paired?.challenger_repeat_wins, paired?.two_sided_exact_sign_flip_p];
  if (!pairedValues.every(Number.isFinite)) throw new Error("Phase 1 paired 비교 데이터 계약이 올바르지 않습니다.");
  if (paired.reference_candidate !== "l1_logistic_c_0.01" || paired.challenger_candidate !== "random_forest_depth_none_leaf_8") throw new Error("Phase 1 paired 비교 후보가 올바르지 않습니다.");
  if (paired.pairing_unit !== "repeat_mean_of_shared_5_folds") throw new Error("Phase 1 paired 비교 단위가 올바르지 않습니다.");
  if (!Number.isInteger(paired.paired_repeats) || paired.paired_repeats <= 0) throw new Error("Phase 1 paired repeat 수가 올바르지 않습니다.");
  if (!Number.isInteger(paired.challenger_repeat_wins) || paired.challenger_repeat_wins < 0 || paired.challenger_repeat_wins > paired.paired_repeats) throw new Error("Phase 1 paired 승리 수가 올바르지 않습니다.");
  if (paired.two_sided_exact_sign_flip_p < 0 || paired.two_sided_exact_sign_flip_p > 1) throw new Error("Phase 1 paired p-value가 올바르지 않습니다.");
  if (paired.statistically_significant_at_0_05 !== (paired.two_sided_exact_sign_flip_p < 0.05)) throw new Error("Phase 1 paired 유의성 해석이 원본 증거와 일치하지 않습니다.");
}

function validateDKASC(dkasc) {
  if (!dkasc || dkasc.status !== "observed_e2e_validated" || dkasc.source_type !== "observed") throw new Error("DKASC 검증 상태가 올바르지 않습니다.");
  const values = [dkasc.normalized_rows, dkasc.interval_minutes, dkasc.remaining_missing_power, dkasc.quality_score];
  if (!values.every(Number.isFinite)) throw new Error("DKASC 수치 데이터 계약이 올바르지 않습니다.");
  if (!Number.isInteger(dkasc.normalized_rows) || dkasc.normalized_rows <= 0) throw new Error("DKASC 행 수가 올바르지 않습니다.");
  if (dkasc.quality_score < 0 || dkasc.quality_score > 1) throw new Error("DKASC 품질점수가 올바르지 않습니다.");
  if (dkasc.frictionless_valid !== true) throw new Error("DKASC Frictionless 검증이 통과되지 않았습니다.");
  if (!/^[a-f0-9]{64}$/.test(dkasc.normalized_sha256)) throw new Error("DKASC SHA-256 계약이 올바르지 않습니다.");
}

function validateGlobalE2E(summary) {
  if (!summary || summary.schema_version !== "fabguard-global-e2e/v1" || summary.status !== "cross_source_e2e_validated") throw new Error("국제 E2E 요약 상태가 올바르지 않습니다.");
  for (const key of ["pvlive_gb_2025", "pvgis_brussels_2020"]) {
    const item = summary.sources?.[key];
    if (!item || item.status !== "sdt_contract_validated" || item.frictionless_valid !== true) throw new Error(`${key} E2E 검증 상태가 올바르지 않습니다.`);
    if (!Number.isInteger(item.input_rows) || item.input_rows <= 0 || !Number.isFinite(item.sampling_minutes)) throw new Error(`${key} E2E 수치가 올바르지 않습니다.`);
    if (!/^[a-f0-9]{64}$/.test(item.input_sha256)) throw new Error(`${key} SHA-256 계약이 올바르지 않습니다.`);
  }
  const enedis = summary.sources?.enedis_france_2024;
  if (!enedis || enedis.status !== "sdt_contract_validated" || enedis.source_type !== "estimated" || enedis.frictionless_valid !== true || enedis.input_rows !== 17568 || enedis.missing_energy_rows !== 207 || enedis.data_quality_warning !== true || !/^[a-f0-9]{64}$/.test(enedis.input_sha256)) throw new Error("Enedis E2E 검증 상태가 올바르지 않습니다.");
  const meteo = summary.sources?.meteo_france_paris_2024;
  if (!meteo || meteo.status !== "meteo_france_resource_contract_validated" || meteo.source_type !== "observed" || meteo.frictionless_valid !== true || meteo.input_rows !== 8784 || !/^[a-f0-9]{64}$/.test(meteo.input_sha256)) throw new Error("Météo-France E2E 검증 상태가 올바르지 않습니다.");
}

function validateGlobalCandidates(registry) {
  if (!registry || registry.schema_version !== "fabguard-global-candidates/v1" || registry.status !== "planning_only") throw new Error("국제 데이터 후보 레지스트리 상태가 올바르지 않습니다.");
  if (!Array.isArray(registry.candidates) || registry.candidates.length === 0) throw new Error("국제 데이터 후보 목록이 비어 있습니다.");
  const countries = new Set();
  for (const candidate of registry.candidates) {
    for (const key of ["country", "flag", "sources", "role", "status", "gate"]) {
      if (typeof candidate[key] !== "string" || !candidate[key].trim()) throw new Error(`국제 데이터 후보의 ${key} 필드가 올바르지 않습니다.`);
    }
    if (countries.has(candidate.country)) throw new Error("국제 데이터 후보 국가가 중복되었습니다.");
    countries.add(candidate.country);
  }
}

function candidateRegistry(registry) {
  return `<details class="candidate-registry">
    <summary><span>EXPANSION CANDIDATES</span><strong>${isEnglish ? "View country and robotics data candidates" : "후속 국가·로봇 데이터 후보 보기"}</strong><small>${isEnglish ? `${registry.candidates.length} countries · research list, not connected sources` : `${registry.candidates.length}개 국가 · 연결 완료가 아닌 조사 목록`}</small></summary>
    <div class="candidate-intro">${isEnglish ? "Candidates advance to implementation only after checks for official provenance, access, licensing, units, time zones and independent research value." : "후보는 공식 출처·접근성·라이선스·단위·시간대·독립적 연구가치를 통과한 뒤에만 구현 단계로 승격합니다."}</div>
    <div class="candidate-list">${registry.candidates.map(candidate => `<article class="${candidateTone(candidate.status)}"><div class="candidate-top">${candidateFlag(candidate)}<b>${esc(candidate.country)}</b><em>${esc(candidate.status)}</em></div><h3>${esc(candidate.sources)}</h3><p>${esc(candidate.role)}</p><small>GATE · ${esc(candidate.gate)}</small></article>`).join("")}</div>
    <p class="candidate-boundary">${isEnglish ? "Planning registry only. Inclusion does not mean the source is connected, validated or evidence of semiconductor-model performance." : esc(registry.claim_boundary)}</p>
  </details>`;
}

async function load() {
  try {
    const [summaryResponse, riskResponse, phase1Response, dkascResponse, globalE2EResponse, candidatesResponse] = await Promise.all([fetch("/data/summary.json"), fetch("/data/priority_top50.json"), fetch("/data/phase1_summary.json"), fetch("/data/dkasc_summary.json"), fetch("/data/global_e2e_summary.json"), fetch("/data/global_candidates.json")]);
    if (!summaryResponse.ok || !riskResponse.ok || !phase1Response.ok || !dkascResponse.ok || !globalE2EResponse.ok || !candidatesResponse.ok) throw new Error("결과 파일 응답이 올바르지 않습니다.");
    state.summary = await summaryResponse.json();
    state.risks = await riskResponse.json();
    state.phase1 = await phase1Response.json();
    state.dkasc = await dkascResponse.json();
    state.globalE2E = await globalE2EResponse.json();
    state.globalCandidates = await candidatesResponse.json();
    validateSummaryDataset(state.summary?.dataset);
    storyEvidence(state.summary);
    validatePhase1(state.phase1);
    validateDKASC(state.dkasc);
    validateGlobalE2E(state.globalE2E);
    validateGlobalCandidates(state.globalCandidates);
    route();
  } catch (error) {
    app.innerHTML = `<section class="state"><p class="kicker">SYSTEM ERROR</p><h2>결과를 불러오지 못했습니다.</h2><p>${esc(error.message)}</p><button class="button" id="retry-load">다시 시도</button></section>`;
    app.querySelector('#retry-load').addEventListener('click', () => location.reload());
    if (isEnglish) { translateEnglish(); app.querySelector(".state>p:not(.kicker)").textContent = "Result data could not be verified. Check the source files and retry."; }
  }
}

const selectedTest = () => state.summary.test.find(row => row.candidate === state.summary.selected_model);
const top10 = () => state.summary.top_k.find(row => Math.abs(row.k_fraction - 0.1) < 0.001);

function waferVisual() {
  return `<figure class="hero-visual home-fab-visual"><img src="/assets/fabguard-dusk-hero-v3.jpg" alt="" fetchpriority="high"><div class="visual-shade"></div><figcaption>${isEnglish ? "Concept artwork · not a real fab or field deployment." : "콘셉트 이미지 · 실제 공장·현장 배포 사진이 아닙니다."}</figcaption></figure>`;
}

function beginnerEntry() {
  const lines = beginnerLines(language);
  return `<section class="absolute-beginner" aria-labelledby="beginner-title"><h2 id="beginner-title">${isEnglish ? "At a glance" : "한눈에 보기"}</h2><ol>${lines.map(line => `<li>${line}</li>`).join("")}</ol></section>`;
}

function summaryView() {
  const test = selectedTest();
  const ten = top10();
  const baseline = state.summary.test.find(row => row.family === "dummy");
  const ds = state.summary.dataset;
  const queueSize = state.risks.length;
  const dkasc = state.dkasc;
  const pvlive = state.globalE2E.sources.pvlive_gb_2025;
  const pvgis = state.globalE2E.sources.pvgis_brussels_2020;
  const enedis = state.globalE2E.sources.enedis_france_2024;
  const meteo = state.globalE2E.sources.meteo_france_paris_2024;
  app.innerHTML = `
    <section class="hero project-intro home-review-hero">
      <div class="hero-copy">
        <div class="status-chip"><i></i> ${isEnglish ? "RESEARCH PROTOTYPE" : "연구용 프로토타입"}</div>
        <h1>${isEnglish ? "With the same number of checks,<br><span>what should we review first to find more defects?</span>" : "같은 수만큼 점검할 때,<br><span>무엇을 먼저 보면 불량을 더 찾을 수 있을까?</span>"}</h1>
        <p class="lead">${isEnglish ? "FabGuard ranks records for review and withholds a result if evidence is missing. Engineers make the final decision." : "FabGuard는 점검 순서를 제안합니다. 근거가 부족하면 보류하고, 최종 판단은 엔지니어가 합니다."}</p>
        <div class="hero-actions">
          <a class="button home-review-primary" href="#measured-evidence">${isEnglish ? "See offline evidence" : "실제 데이터 결과 보기"} <span aria-hidden="true">→</span></a>
          <a class="text-link home-review-secondary" href="#principle-demos">${isEnglish ? "Try the demos" : "원리 체험하기"} <span aria-hidden="true">→</span></a>
        </div>
        <p class="intro-boundary">${isEnglish ? "Reviewers make the final decision. No operational verdict or equipment control." : "최종 판단은 검토자가 합니다. 운영 판정이나 장비 제어는 하지 않습니다."}</p>
      </div>
      ${waferVisual()}
    </section>
    <section class="home-research-band" id="measured-evidence" aria-labelledby="measured-evidence-title">
      <h2 id="measured-evidence-title">${isEnglish ? "What measured records showed" : "실제 데이터에서 확인한 결과"}</h2>
      <p>${isEnglish ? "Separate offline evaluations, not combined or validated on a live factory line." : "데이터별 오프라인 평가입니다. 서로 합산하지 않으며 실제 공장 운영 효과는 검증하지 않았습니다."}</p>
      <div class="home-research-grid">
        <article><h3>UCI SECOM</h3><p>${isEnglish ? `The first ${ten.inspection_count} reviews caught ${ten.captured_fail}/${ten.total_fail} failures. The remaining ${ten.total_fail - ten.captured_fail} fell outside the queue; the holdout was previously exposed.` : `상위 ${ten.inspection_count}건 점검에서 불량 ${ten.captured_fail}/${ten.total_fail}건 포착. ${ten.total_fail - ten.captured_fail}건은 범위 밖이었고, 홀드아웃에 사전 노출이 있었습니다.`}</p><a href="#result">${isEnglish ? "SECOM results" : "SECOM 결과"} →</a></article>
        <article><h3>LAM 9600</h3><p>${isEnglish ? "Adding optical signals: 9→8 catches in 15 checks. A separate early-window comparison: 4→6 in 10 checks. Faults were deliberately induced." : "광학 신호 추가 비교: 15장 점검에서 9→8건. 별도 초기 관측 비교: 10장 점검에서 4→6건. 의도적으로 만든 이상입니다."}</p><a href="/lam9600/index.html">${isEnglish ? "Etch benchmark" : "식각 비교 결과"} →</a></article>
        <article><h3>OTFT</h3><p>${isEnglish ? "Current-change MAE fell from 2.429 to 2.002 percentage points. In five shuffled folds, each method checked 2 of 20 devices per fold (10 total). Both caught 10 of 16 devices with at least a 20% change in either direction. This measured drift, not manufacturing defects." : "전류 변화율 평균 절대오차 2.429→2.002%p. 무작위 5분할에서 두 방법 모두 폴드당 20개 중 2개씩, 총 10개를 점검했습니다. 전류가 20% 이상 증가하거나 감소한 소자 16개 중 각각 10개를 포착했습니다. 제조 불량 여부는 미확인입니다."}</p><a href="https://github.com/heechan9/fabguard-ai#otft-offline-study">${isEnglish ? "OTFT study notes" : "OTFT 검증 기록"} →</a></article>
      </div>
    </section>
    <section class="home-research-band" id="principle-demos" aria-labelledby="principle-demos-title">
      <h2 id="principle-demos-title">${isEnglish ? "Try the checks yourself" : "원리를 직접 체험하기"}</h2>
      <p>${isEnglish ? "Local CSV checks and synthetic examples demonstrate the rules, not field performance." : "브라우저에서 입력 조건과 보류 규칙을 확인하는 실습입니다. 실제 라인 성능과는 별개입니다."}</p>
      <div class="home-research-grid">
        <article><h3>CSV · SPC</h3><p>${isEnglish ? "Try a synthetic receipt or screen your CSV separately." : "합성 접수 예제로 시작하거나 내 CSV를 따로 점검합니다."}</p><a href="/equipment/#synthetic-receipt">${isEnglish ? "Try CSV checks" : "CSV 점검 체험"} →</a><a class="text-link" href="/equipment/#csv-screening">${isEnglish ? "Check my CSV" : "내 CSV 점검"} →</a></article>
        <article><h3>TFT</h3><p>${isEnglish ? "Compare gap reconstruction on a synthetic current curve." : "가상 전류 곡선에 결측 구간을 만들고 복원 방법을 비교합니다."}</p><a href="/tft/index.html">${isEnglish ? "TFT curve lab" : "TFT 곡선 실습"} →</a></article>
        <article><h3>AFM</h3><p>${isEnglish ? "Compare a whole synthetic scan with a selected region." : "가상 표면의 전체 영역과 선택 영역을 비교합니다."}</p><a href="/afm/index.html">${isEnglish ? "AFM surface lab" : "AFM 표면 실습"} →</a></article>
      </div>
    </section>
    <section class="home-review-evidence" aria-label="${isEnglish ? "Public SECOM study" : "SECOM 공개 데이터 연구"}">
      ${beginnerEntry()}
      <div><p class="lead">${isEnglish ? "A separate research project that shows review priorities and evidence using public SECOM data." : "SECOM 공개 데이터로 점검 순서와 판단 근거를 보여주는 연구 프로젝트입니다."}</p>
      ${renderHeroEvidence(state.summary, language)}
      <p class="intro-failure">${isEnglish ? `Fixed threshold ${test.threshold}: Fail recall ${pct(test.fail_recall)}. Automatic defect detection is not established.` : `분류 기준 ${test.threshold}에서 Fail 재현율 ${pct(test.fail_recall)}. 자동 불량 탐지 성능은 입증되지 않았습니다.`}</p>
      <p class="intro-boundary">${isEnglish ? "No automatic defect decisions or process control. The 3D lab is a separate synthetic demonstration." : "자동 불량 판정·공정 제어는 하지 않습니다. 3D는 별도 합성 체험입니다."}</p>
      <div class="home-evidence-links"><a class="text-link" href="#risks">${isEnglish ? "Open saved review queue" : "저장된 우선점검 목록"} →</a><a class="text-link" href="#overview">${isEnglish ? "Operations overview" : "운영 개요"} →</a></div></div>
    </section>
    <section class="answer-strip" id="answer-overview" aria-label="${isEnglish ? "FabGuard summary" : "FabGuard 핵심 요약"}">${isEnglish ? `<article><span>PROBLEM</span><strong>Not every production record<br>can be inspected at once</strong></article><article class="active"><span>FABGUARD</span><strong>Ranks records for review<br>and shows evidence limits</strong></article><article><span>HUMAN ROLE</span><strong>Engineers inspect<br>and decide the action</strong></article><article class="boundary"><span>CURRENT BOUNDARY</span><strong>Public-data experiment<br>not field validated</strong></article>` : `<article><span>문제</span><strong>모든 생산 건을<br>동시에 볼 수 없음</strong></article><article class="active"><span>FabGuard</span><strong>위험도 순으로 추천하고<br>근거의 한계까지 표시</strong></article><article><span>사람의 역할</span><strong>엔지니어가 확인하고<br>최종 조치를 결정</strong></article><article class="boundary"><span>현재 경계</span><strong>공개데이터 실험<br>현장 효과는 미검증</strong></article>`}</section>
    <section class="global-section" id="global" aria-labelledby="global-title">
      <div class="global-heading">
        <div><p class="kicker">GLOBAL DATA NETWORK / SYSTEM DEMO</p><h2 id="global-title">${isEnglish ? "Different countries.<br><span>One audit contract.</span>" : "서로 다른 국가의 데이터를<br><span>같은 감사 규칙으로.</span>"}</h2></div>
        <div class="global-summary"><strong>4</strong><span>${isEnglish ? "DATA ROLES" : "데이터 유형"}</span><p>${isEnglish ? "Observed, estimated, reference and synthetic data stay distinct. Provenance and validation status matter more than country count." : "관측 · 추정 · 기준 · 합성을 구분하며, 국가 수보다 출처와 검증 상태를 우선합니다."}</p><div class="data-role-key" aria-label="${isEnglish ? "Data-role colour key" : "데이터 유형 색상 구분"}">${dataRole("observed", isEnglish ? "Observed" : "관측")}${dataRole("estimated", isEnglish ? "Estimated" : "추정")}${dataRole("reference", isEnglish ? "Reference" : "기준")}${dataRole("synthetic", isEnglish ? "Synthetic" : "합성")}</div></div>
      </div>
      <div class="tool-rail" aria-label="데이터 처리 도구">
        <article class="complete"><span>01 · INGEST</span><strong><span class="tool-flag" aria-hidden="true">🌐</span> Fledge</strong><p>합성 센서 REST 연결·재시작·중복격리 검증</p>${dataRole("synthetic", "합성")}<b>LOCAL VERIFIED</b></article>
        <article class="complete"><span>02 · STRUCTURE</span><strong><span class="tool-flag" aria-hidden="true">🌐</span> Frictionless</strong><p>스키마 오류를 SDT 실행 전에 차단</p><b>VALIDATED</b></article>
        <article class="complete"><span>03 · PV QUALITY</span><strong>${flagImage("us", "미국")} Solar Data Tools</strong><p>합성·호주 관측·영국 추정·EU 기준 PV 품질 파이프라인 실행</p><b>MULTI-SOURCE VALIDATED</b></article>
        <article class="complete"><span>04 · AUDIT</span><strong>${flagImage("kr", "대한민국")} FabGuard</strong><p>출처·시각·단위·해시·주장 경계 기록</p><b>IMPLEMENTED</b></article>
      </div>
      <div class="country-grid" aria-label="국가별 데이터 검증 상태">
        <article class="country-card verified"><div class="country-top">${flagImage("us", isEnglish ? "United States" : "미국")}<b>${isEnglish ? "UNITED STATES" : "미국"}</b><em>${isEnglish ? "VERIFIED" : "검증됨"}</em></div><h3>UCI SECOM</h3><p>${isEnglish ? "Canonical data for semiconductor process review-ranking research" : "반도체 공정 위험순위 연구의 정본 데이터"}</p><dl><div><dt>${isEnglish ? "ROLE" : "역할"}</dt><dd>${isEnglish ? "Manufacturing evidence" : "제조 연구 근거"}</dd></div><div><dt>${isEnglish ? "STATUS" : "현황"}</dt><dd>${isEnglish ? "V1 complete" : "V1 완료"}</dd></div></dl></article>
        <article class="country-card verified"><div class="country-top">${flagImage("au", isEnglish ? "Australia" : "호주")}<b>${isEnglish ? "AUSTRALIA" : "호주"}</b><em>${isEnglish ? "VERIFIED" : "검증됨"}</em></div><h3>DKASC</h3><p>${isEnglish ? "Observed 2025 time series from Alice Springs" : "Alice Springs 2025 실제 관측 시계열"}</p><dl><div><dt>${isEnglish ? "ROLE" : "역할"}</dt><dd>${dataRole("observed", isEnglish ? "Observed" : "관측")}</dd></div><div><dt>${isEnglish ? "STATUS" : "현황"}</dt><dd>${isEnglish ? "E2E contract validated" : "E2E 계약 검증"}</dd></div></dl></article>
        <article class="country-card verified"><div class="country-top">${flagImage("gb", isEnglish ? "Great Britain" : "영국")}<b>${isEnglish ? "GREAT BRITAIN" : "영국"}</b><em>${isEnglish ? "VERIFIED" : "검증됨"}</em></div><h3>PV_Live</h3><p>${isEnglish ? "Estimated national solar generation for Great Britain" : "GB 국가 단위 태양광 발전 추정값"}</p><dl><div><dt>${isEnglish ? "ROLE" : "역할"}</dt><dd>${dataRole("estimated", isEnglish ? "Estimated" : "추정")}</dd></div><div><dt>${isEnglish ? "STATUS" : "현황"}</dt><dd>${pvlive.input_rows.toLocaleString()}${isEnglish ? " intervals · E2E validated" : "개 간격 · E2E 검증"}</dd></div></dl></article>
        <article class="country-card verified"><div class="country-top">${flagImage("eu", isEnglish ? "European Union" : "유럽연합")}<b>${isEnglish ? "EUROPEAN UNION" : "유럽연합"}</b><em>${isEnglish ? "VERIFIED" : "검증됨"}</em></div><h3>JRC PVGIS</h3><p>${isEnglish ? "Reference solar time series based on Brussels weather and models" : "Brussels 기상·모델 기반 태양광 기준 시계열"}</p><dl><div><dt>${isEnglish ? "ROLE" : "역할"}</dt><dd>${dataRole("reference", isEnglish ? "Reference" : "기준")}</dd></div><div><dt>${isEnglish ? "STATUS" : "현황"}</dt><dd>${pvgis.input_rows.toLocaleString()}${isEnglish ? " hours · E2E validated" : "시간 · E2E 검증"}</dd></div></dl></article>
        <article class="country-card next"><div class="country-top">${flagImage("fr", isEnglish ? "France" : "프랑스")}<b>${isEnglish ? "FRANCE" : "프랑스"}</b><em>${isEnglish ? "E2E · QUALITY WARNING" : "E2E · 품질 경고"}</em></div><h3>RTE · Enedis · Météo-France</h3><p>${isEnglish ? "National generation revisions · distribution solar · observed Paris weather" : "국가 발전량 수정 이력 · 배전망 태양광 · 파리 관측 기상"}</p><dl><div><dt>${isEnglish ? "ROLE" : "역할"}</dt><dd><span class="role-pair">${dataRole("estimated", isEnglish ? "Grid estimate" : "전력망 추정")}${dataRole("observed", isEnglish ? "Weather observed" : "기상 관측")}</span></dd></div><div><dt>${isEnglish ? "STATUS" : "현황"}</dt><dd>${isEnglish ? `Enedis ${enedis.input_rows.toLocaleString()} intervals · Météo-France ${meteo.input_rows.toLocaleString()} hours verified · RTE 17,568 intervals verified · quality warning retained` : `Enedis ${enedis.input_rows.toLocaleString()}개 간격 · Météo-France ${meteo.input_rows.toLocaleString()}시간 검증 · RTE 17,568개 간격 검증 · 품질 경고 유지`}</dd></div></dl></article>
      </div>
      <div class="dkasc-evidence" aria-label="호주 DKASC 관측 데이터 검증 결과">
        <div><span>${flagImage("au", "호주")} OBSERVED DATA</span><strong>${dkasc.normalized_rows.toLocaleString()}</strong><small>5분 간격 정규화 슬롯</small></div>
        <div><span>DATA QUALITY</span><strong>${pct(dkasc.quality_score)}</strong><small>SDT 품질점수</small></div>
        <div><span>CONTRACT</span><strong>PASS</strong><small>Frictionless ${esc(dkasc.frictionless_version)}</small></div>
        <div><span>UNIT BOUNDARY</span><strong>kW 추정</strong><small>원본 스키마 직접 확인 대기</small></div>
      </div>
      ${candidateRegistry(state.globalCandidates)}
      <div class="global-boundary"><span>CLAIM BOUNDARY</span><p>PV 확장은 데이터 수집·품질·감사 호환성 데모입니다. 태양광 결과를 SECOM 모델의 외부검증이나 패널 고장진단·현장 성과로 주장하지 않습니다.</p></div>
    </section>
    <section class="plain-guide" aria-label="FabGuard 작동 방식"><div><span>01 · 데이터 입력</span><strong>생산 과정의 측정값</strong><p>공개 데이터에 포함된 ${ds.samples.toLocaleString()}건의 생산 기록과 ${ds.measurement_features}개 익명 변수를 사용합니다.</p></div><div><span>02 · AI 분석</span><strong>위험도가 높은 순서로 정렬</strong><p>모든 생산 건을 판정하지 않고, 제한된 점검 시간을 어디에 먼저 쓸지 제안합니다.</p></div><div><span>03 · 사람의 판단</span><strong>엔지니어가 확인하고 결정</strong><p>실제 센서·설비·공정 이력을 대조한 뒤 재검사와 설비점검 여부를 결정합니다.</p></div></section>
    <section class="data-strip" aria-label="프로젝트 데이터 요약"><div><span>01</span><strong>${ds.samples.toLocaleString()}</strong><small>분석한 생산 기록</small></div><div><span>02</span><strong>${ds.measurement_features}</strong><small>익명 측정변수</small></div><div><span>03</span><strong>${ten.total_fail}</strong><small>검증구간 실제 불량</small></div><div><span>04</span><strong>${queueSize}</strong><small>우선점검 생산 건</small></div></section>
    <section class="story-section" id="result"><div class="section-intro"><p class="kicker">${isEnglish ? "CURRENT RESULT" : "현재 결과"}</p><h2>${isEnglish ? `Reviewing ${ten.inspection_count} records first<br>captured ${ten.captured_fail} failures.` : `${ten.inspection_count}건을 먼저 봤을 때<br>불량 ${ten.captured_fail}건을 찾았습니다.`}</h2><p>${isEnglish ? `This result reviews the highest-ranked 10% instead of inspecting the whole temporal holdout. ${ten.total_fail - ten.captured_fail} of ${ten.total_fail} failures remained outside that review budget. The result is provisional because the holdout was exposed during an engineering smoke run; independent manufacturing data are still required.` : `전체 검증구간을 무작정 확인하는 대신 AI 위험도가 높은 상위 10%를 먼저 살펴본 결과입니다. 전체 불량 ${ten.total_fail}건 중 ${ten.total_fail - ten.captured_fail}건은 이 범위 밖에 남았습니다. 홀드아웃 사전 노출이 있는 잠정 결과이며 독립 제조 데이터 검증이 필요합니다.`}</p></div><div class="command-panel"><div class="panel-head"><span>${isEnglish ? "VALIDATION RESULT" : "검증 결과 요약"}</span><span class="live"><i></i> ${isEnglish ? "PROVISIONAL" : "잠정 결과"}</span></div><div class="metrics-grid"><article><span>${isEnglish ? "RANKING QUALITY" : "위험순위 품질 지표"}</span><strong>${num(test.pr_auc_average_precision)}</strong><small>PR-AUC · ${isEnglish ? "higher is better" : "높을수록 불량 순위화가 좋음"}</small></article><article><span>${isEnglish ? "FAILURES CAPTURED" : "먼저 찾은 불량"}</span><strong>${ten.captured_fail}<em> / ${ten.total_fail}</em></strong><small>${isEnglish ? `${ten.inspection_count} reviews captured ${pct(ten.fail_capture_rate)} of holdout failures` : `${ten.inspection_count}건 점검으로 전체 불량의 ${pct(ten.fail_capture_rate)} 포착`}</small></article><article><span>${isEnglish ? "LIFT OVER PREVALENCE" : "전체 불량률 대비 농축도"}</span><strong>${num(ten.lift, 2)}<em>${isEnglish ? "×" : "배"}</em></strong><small>${isEnglish ? "review-set failure rate ÷ holdout failure rate" : "점검 범위 내 불량률 ÷ 검증구간 전체 불량률"}</small></article></div><div class="caution"><span>${isEnglish ? "READ THIS" : "꼭 확인하세요"}</span><p>${isEnglish ? "This does not prove factory impact or physical root cause. It tests a review-prioritisation approach on public data." : "실제 공장 성과나 불량 원인을 입증한 결과가 아닙니다. 공개 데이터에서 우선점검 방식의 가능성을 시험한 결과입니다."}</p></div></div></section>
    <section class="advanced-evidence"><div class="section-heading"><div><p class="kicker">PHASE 1 / 고급 검증</p><h2>점추정치보다<br>변동성과 불확실성을 봅니다.</h2></div><p>후기 평가 구간은 같지만, Phase1은 학습 구간의 앞 80%로 학습하고 뒤 20%로 보정합니다. 학습 구간 전체를 사용하는 V1과 조건이 다릅니다. 비용은 실제 금액이 아니라 시나리오 가정값입니다.</p></div><div class="evidence-cards"><article><span>확률 보정 · ECE</span><strong>${state.phase1.ece.before.toFixed(3)} <i>→</i> ${state.phase1.ece.after.toFixed(3)}</strong><p>예측 확률과 실제 결과의 차이가 감소했습니다. 단, ${state.phase1.ece.bins}개 구간 중 표본이 존재한 구간은 ${state.phase1.ece.populated_bins}개입니다.</p></article><article><span>비용 시나리오 내 최저</span><strong>상위 ${pct(state.phase1.best_cost.k_fraction)}</strong><p>${num(state.phase1.best_cost.total_cost, 0)}점 · 무점검 ${num(state.phase1.best_cost.no_review_cost, 0)}점 대비 ${num(state.phase1.best_cost.reduction, 0)}점 감소</p></article><article><span>${state.phase1.walk_forward.folds}구간 Walk-forward PR-AUC</span><strong>${state.phase1.walk_forward.min.toFixed(3)}–${state.phase1.walk_forward.max.toFixed(3)}</strong><p>구간별 변동이 커서 단일 홀드아웃 수치를 대표 성능으로 볼 수 없습니다.</p></article><article><span>RF vs Logistic · 학습 CV paired</span><strong>Δ ${state.phase1.paired_model_comparison.mean_difference.toFixed(4)} · p=${state.phase1.paired_model_comparison.two_sided_exact_sign_flip_p.toFixed(4)}</strong><p>학습 CV에서 RF가 ${state.phase1.paired_model_comparison.paired_repeats}개 repeat 중 ${state.phase1.paired_model_comparison.challenger_repeat_wins}개에서 높았지만, 5% 기준 통계적 유의성은 확인되지 않았습니다. 후기 평가의 RF 우위를 뜻하지 않습니다. 25개 중첩 fold를 독립 표본으로 세지 않았습니다.</p></article></div><div class="uncertainty-note"><b>${Math.round(state.phase1.top10_capture.confidence * 100)}% 부트스트랩 구간</b><p>상위 10% 불량 포착률은 ${pct(state.phase1.top10_capture.low)}–${pct(state.phase1.top10_capture.high)}로 넓습니다(${state.phase1.top10_capture.bootstrap_replicates.toLocaleString()}회). 희소 불량 표본이 작아 실제 현장 성능으로 확대 해석할 수 없습니다.</p></div></section>
    <section class="pipeline-section"><div class="section-heading"><div><p class="kicker">SYSTEM / 02</p><h2>누출을 막고, 위험을 정렬하다.</h2></div><p>모든 전처리는 학습 폴드에만 적합하고 마지막 25% 구간은 시간순 홀드아웃으로 분리했습니다.</p></div><div class="pipeline"><article><span>01</span><i>DATA</i><h3>SECOM 입력</h3><p>${ds.samples.toLocaleString()}건 · ${ds.measurement_features}변수</p></article><article><span>02</span><i>GUARD</i><h3>누출 방지 전처리</h3><p>학습 폴드 내부 적합</p></article><article><span>03</span><i>MODEL</i><h3>위험도 산출</h3><p>비교·선택·홀드아웃</p></article><article><span>04</span><i>ACTION</i><h3>우선점검 큐</h3><p>Top-k 의사결정 지원</p></article></div></section>
    <section class="budget-section"><div class="section-heading"><div><p class="kicker">EVIDENCE / 03</p><h2>점검 범위별 Fail 포착률</h2></div><p>위험도가 높은 생산 건부터 확인했을 때의 시간순 홀드아웃 결과입니다.</p></div><div class="budget-grid">${state.summary.top_k.map((row, index) => `<article><div class="budget-top"><span>TOP ${pct(row.k_fraction)}</span><b>0${index + 1}</b></div><strong>${pct(row.fail_capture_rate)}</strong><div class="bar"><i style="width:${row.fail_capture_rate * 100}%"></i></div><p>${row.inspection_count}건 점검 <span>·</span> Fail ${row.captured_fail}건 포착</p></article>`).join("")}</div></section>
    <section class="decision-section"><div class="section-heading"><div><p class="kicker">HUMAN-IN-THE-LOOP · SMART FACTORY FIT / 04–05</p><h2>현장 요구에서 점검 큐로,<br>판단과 개선은 사람에게.</h2></div><p>실제 도입 전 현장의 문제와 점검 가능 건수를 먼저 확인한 뒤 MES·FDC·검사 이력을 FabGuard의 검토 순서와 연결합니다. AI는 순서만 제안하고, 엔지니어가 맥락을 확인해 조치와 결과를 기록합니다.</p></div><div class="decision-flow"><article><b>01</b><i>FIELD NEED</i><h3>현장 요구 정의</h3><p>어떤 판단을 도울지, 하루에 몇 건을 실제로 확인할 수 있는지 먼저 정합니다.</p></article><article><b>02</b><i>DATA & PRIORITY</i><h3>근거로 순서 제안</h3><p>생산 이력과 연속 점수를 점검 가능 건수에 맞춰 정렬합니다.</p></article><article><b>03</b><i>HUMAN AUTHORITY</i><h3>엔지니어 판단</h3><p>4M·변동점·품질 이력을 대조하고 재검사·설비점검 여부를 결정합니다.</p></article><article><b>04</b><i>FEEDBACK & AUDIT</i><h3>결과와 피드백 기록</h3><p>조치·최종 품질·사람의 override를 다음 운영규칙을 검토할 근거로 남깁니다.</p></article></div><div class="design-boundary"><span>DESIGN BOUNDARY</span><p>중요 익명변수는 원인이 아닌 점검 후보입니다. SECOM만으로 4M 범주, 실제 센서, 수율 개선 또는 비용 절감 효과를 규명하지 않습니다.</p></div><div class="implementation-note"><b>CURRENT BOUNDARY</b><p>V1은 공개 SECOM 데이터의 오프라인 위험순위화와 Top-K 점검 큐만 구현했습니다. 현장 요구 확인, 실시간 MES/FDC 연동, 생산 제어와 피드백 저장은 목표 구조이며 구현 완료 기능이 아닙니다.</p></div></section>`;

  const expertSelectors = ".advanced-evidence,.pipeline-section,.budget-section,.decision-section";
  if (!professionalEvidenceHtml) professionalEvidenceHtml = [...app.querySelectorAll(expertSelectors)].map(section => section.outerHTML).join("");
  const requestedView = location.hash.replace(/^#/, "") || "summary";
  if (requestedView === "global") {
    [...app.children].forEach(section => { if (!section.classList.contains("global-section")) section.remove(); });
    app.insertAdjacentHTML("beforeend", `<section id="country-evidence" class="panel evidence-section"></section>`);
    mountEvidence().then(() => { if (isEnglish) translateEnglish(); });
  } else {
    app.querySelector(".global-section")?.remove();
    app.querySelectorAll(expertSelectors).forEach(section => section.remove());
    app.querySelector(".hero")?.setAttribute("data-section", "01");
    app.querySelector(".plain-guide")?.remove();
    app.querySelector(".data-strip")?.remove();
    const result = app.querySelector(".story-section");
    result?.setAttribute("data-section", "02");
    result?.insertAdjacentHTML("afterend", `<section class="evidence-entry smt-entry"><div><p class="kicker">SMT 3D LAB · SYNTHETIC SCENARIO</p><h2>공정 흐름을 직접 살펴보세요.</h2><p>PCB 이동·납 부족·과열·센서 누락을 조작하는 가상 실험실입니다. SECOM 모델을 SMT에 적용하지 않으며, 국가별 실제 분석 근거를 따로 확인할 수 있습니다.</p></div><a class="button" href="/smt/">SMT 3D 실험실 <span>→</span></a></section>`);
    result?.insertAdjacentHTML("afterend", `<section class="evidence-entry"><div><p class="kicker">FOR PROFESSIONAL REVIEW</p><h2>검증 설계와 한계를<br>더 확인하시겠어요?</h2><p>시간순 검증, 불확실성, 현장 적용 경계와 실패 기록을 한 화면에서 확인할 수 있습니다.</p></div><a class="button" href="#limitations">방법론과 한계 전체 보기 <span>→</span></a></section>`);
    result?.insertAdjacentHTML("afterend", renderPortfolioStory(state.summary));
    const professional = document.createElement("details");
    professional.className = "professional-details";
    professional.id = "professional-details";
    professional.innerHTML = `<summary><span>${isEnglish ? "Expert explanation and evidence" : "전문 설명과 근거 보기"}</span><small>${isEnglish ? "Evaluation · methods · limits · source records" : "평가 수치 · 검증 방법 · 한계 · 원자료"}</small></summary><div class="professional-body"></div>`;
    const body = professional.querySelector('.professional-body');
    [...app.children].filter(section => !section.matches('.hero, .home-review-evidence, .home-research-band')).forEach(section => body.append(section));
    app.append(professional);
    app.querySelector('#principle-demos')?.insertAdjacentHTML('afterend', renderPublicGuide(language));
  }
}

function risksView() {
  if (!state.risks.length) { app.innerHTML = `<section class="state"><h2>표시할 우선점검 생산 건이 없습니다.</h2></section>`; return; }
  app.innerHTML = `<section class="page-hero"><div><p class="kicker">우선점검 목록</p><h1>먼저 확인할<br><span>저장된 생산 기록</span></h1><p class="lead">위험점수 순으로 정렬한 저장 목록입니다. 한 건을 선택해 근거와 한계를 확인하세요.</p><p class="lead queue-boundary">위험점수는 불량 확정값이 아닙니다. RF 전체 중요 변수는 모든 건에 같으며, 개별 위험 원인을 뜻하지 않습니다.</p></div><div class="queue-stat"><span>현재 표시</span><strong id="queue-visible-count">${state.risks.length}</strong><small id="queue-total-count">저장 목록 전체 ${state.risks.length}건</small></div></section><section class="table-shell"><div class="panel-head"><span>시간순 검증구간 · 위험도 상위 목록</span><span class="live"><i></i> 데이터 준비됨</span></div><div class="scroll-hint">← 좌우로 밀어 전체 열 보기 →</div><div class="table-wrap"><table><thead><tr><th>순위</th><th>생산 건 ID</th><th>측정 시각</th><th>위험점수</th><th>실제 결과</th><th>근거 범위</th></tr></thead><tbody>${state.risks.map(row => `<tr data-id="${esc(row.sample_id)}" tabindex="0" role="link" aria-label="${esc(row.sample_id)} 상세 점검 결과 열기"><td><b>#${String(row.rank).padStart(2, "0")}</b></td><td>${esc(row.sample_id)}</td><td><span class="timestamp-full">${esc(row.timestamp)}</span><span class="timestamp-short">${esc(shortTimestamp(row.timestamp))}</span></td><td class="risk"><span>${pct(row.risk_score)}</span></td><td><i class="label-dot ${row.label === 1 ? "fail" : "pass"}"></i>${row.label === 1 ? "불량" : "정상"}</td><td>${esc(explanationScope(row.evidence_scope).label)}</td></tr>`).join("")}</tbody></table></div></section>`;
  document.querySelectorAll("tr[data-id]").forEach(row => {
    const openDetail = () => { location.hash = `detail/${encodeURIComponent(row.dataset.id)}`; };
    row.addEventListener("click", openDetail);
    row.addEventListener("keydown", event => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        openDetail();
      }
    });
  });
}

function detailView(id) {
  const row = state.risks.find(item => item.sample_id === id);
  if (!row) { app.innerHTML = `<section class="state"><h2>생산 건을 찾을 수 없습니다.</h2><a class="button" href="#risks">목록으로</a></section>`; return; }
  const scope = explanationScope(row.evidence_scope);
  const features = scope.showFeatures ? String(row.suggested_features).split(";") : [];
  app.innerHTML = `<section class="page-hero detail-hero"><div><p class="kicker">우선순위 ${String(row.rank).padStart(2, "0")}</p><h1>${esc(row.sample_id)}</h1><p class="lead">${esc(row.timestamp)} · 시간순 검증구간의 생산 건</p></div><a class="text-link" href="#risks">← 우선점검 목록</a></section><section class="detail-grid"><article><span>AI 위험점수</span><strong>${pct(row.risk_score)}</strong></article><article><span>고정 기준 예측</span><strong>${row.prediction === 1 ? "불량" : "정상"}</strong></article><article><span>데이터의 실제 결과</span><strong>${row.label === 1 ? "불량" : "정상"}</strong></article></section><section class="evidence-panel"><div><p class="kicker">${esc(scope.label)}</p><h2>${esc(scope.title)}</h2><p>${esc(scope.description)}</p></div><div class="features">${features.map((feature, index) => `<span><b>0${index + 1}</b>${esc(feature)}</span>`).join("")}</div></section><section class="review-prompt"><span>엔지니어 확인</span><p><b>다음 단계:</b> 익명 변수의 실제 센서·공정 매핑 → 4M 및 변동점 기록 → 품질 이력 대조 → 재검사·설비점검 여부를 사람이 결정합니다.</p></section><div class="caution full"><span>해석할 때 주의</span><p>${esc(row.limitation)}</p></div>`;
  const reviewLink = document.createElement("a");
  reviewLink.className = "button";
  reviewLink.href = `/review/?sample=${encodeURIComponent(row.sample_id)}${isEnglish ? "&lang=en" : ""}`;
  reviewLink.textContent = isEnglish ? "Offline review note · export / import" : "오프라인 검토 메모 · 저장 / 불러오기";
  app.querySelector(".review-prompt").append(reviewLink);

}

function limitationsView() {
  app.innerHTML = `<section class="page-hero"><div><p class="kicker">${isEnglish ? "VALIDATION AND LIMITS" : "검증과 한계"}</p><h1>${isEnglish ? "How it was tested,<br><span>and what it does not claim</span>" : "어떻게 검증했고,<br><span>무엇을 말하지 않는가</span>"}</h1><p class="lead">${isEnglish ? "The validation design and claim boundaries are public so the result cannot be presented more strongly than the evidence allows." : "결과를 과장하지 않기 위해 검증 방식과 주장하지 않는 범위를 누구나 확인할 수 있게 공개합니다."}</p></div><div class="validation-seal"><span>V1</span><small>${isEnglish ? "PROVISIONAL<br>INDEPENDENT VALIDATION NEEDED" : "잠정 모델<br>독립 검증 필요"}</small></div></section>
    <section class="validation-grid"><article><b>01</b><p class="kicker">VALIDATION DESIGN</p><h2>${isEnglish ? "Temporal validation" : "시간순 검증"}</h2><p>${isEnglish ? "Model selection used 5×5 repeated stratified cross-validation inside the training period. The last 25% was kept as a later temporal holdout, and preprocessing was fitted inside each training fold." : "학습 데이터 내부 5×5 반복 층화 교차검증과 마지막 25% 시간순 홀드아웃을 분리했습니다. 전처리는 각 학습 폴드에만 적합했습니다."}</p></article><article><b>02</b><p class="kicker">MODEL SELECTION</p><h2>${isEnglish ? "Selection rule" : "선택 기준"}</h2><p>${isEnglish ? "Random Forest had the highest training-CV average precision. Fail recall was zero at the untuned 0.5 threshold, so the repository discloses that failure and separately evaluates continuous-score Top-K ranking rather than claiming automated classification." : "Random Forest는 학습 구간 CV의 PR-AUC가 가장 높아 선택했습니다. 0.5 임계값의 Fail recall은 0이었지만, 목표가 자동 판정이 아닌 위험순위화이므로 연속 위험점수의 Top-k 성능을 별도로 평가했습니다."}</p></article><article><b>03</b><p class="kicker">RESULT STATUS</p><h2>${isEnglish ? "Provisional result" : "잠정 결과"}</h2><p>${isEnglish ? "The holdout was exposed during an engineering smoke run. Anonymous variables do not establish physical causality or yield impact; confirmed performance requires a new independent dataset." : "개발 스모크 과정에서 홀드아웃이 먼저 노출됐습니다. 익명 변수의 원인성이나 실제 수율 개선을 주장하지 않으며, 확정 성능에는 독립 데이터 재검증이 필요합니다."}</p></article></section>
    <section class="principles-note"><div><p class="kicker">OPERATING PRINCIPLES / 04</p><h2>확률모델 위에<br>가드레일을 둡니다.</h2></div><div class="principles-list"><p><b>PROBABILISTIC SIGNAL</b> 위험점수는 확정 판정이 아니라 검토 순서를 만드는 신호입니다.</p><p><b>DETERMINISTIC GUARDRAIL</b> 점검예산·표시형식·익명변수 한계·인간 승인을 고정합니다.</p><p><b>HUMAN AUTHORITY</b> 재검사·설비점검·공정조치는 엔지니어가 결정합니다.</p></div><small>Industrial AI·생산기술·생산관리·스마트제조 자료는 운영 설계에만 참고했으며 학습 데이터, 성능 증거 또는 반도체 공정 원인 근거로 사용하지 않았습니다.</small></section>
    <section class="evidence-ladder"><div><p class="kicker">EVIDENCE LADDER / 05</p><h2>측정한 것과<br>검증할 것을 분리합니다.</h2><p>스마트제조 연구에서 사용하는 성과지표를 향후 검증 항목으로 참고하되, FabGuard V1의 효과로 전용하지 않습니다.</p></div><div class="evidence-levels"><article class="measured"><span>MEASURED</span><h3>모델·운영 시뮬레이션</h3><p>PR-AUC · Top-K 포착률 · Lift · 점검 건수</p></article><article><span>FIELD VALIDATION</span><h3>제조 운영 KPI</h3><p>불량률 · 가동률 · 리드타임 · 의사결정시간</p></article><article><span>NOT CLAIMED</span><h3>사업 성과</h3><p>수율 · 제조원가 · 비용절감 · 매출</p></article></div><div class="implementation-note"><b>CLAIM BOUNDARY</b><p>현재 측정값은 고정 공개데이터의 오프라인 실험 결과입니다. 제조·사업 KPI에는 실제 시스템 연동, 작업 기록과 전후 또는 대조 검증이 필요합니다.</p></div></section>
    <section><div class="section-heading"><div><p class="kicker">FIELD EFFECT / 06</p><h2>도입 전후가 아니라,<br>반사실과 비교합니다.</h2></div><p>현장 KPI가 변해도 곧바로 FabGuard의 효과라고 결론내리지 않습니다. 실제 도입 전 처리·비교조건과 주요 지표를 먼저 고정합니다.</p></div><div class="validation-grid"><article><b>01</b><p class="kicker">CONTROLLED PILOT</p><h2>무작위·단계적 도입</h2><p>가능하면 shift·라인·기간 블록을 배정해 FabGuard 점검 큐 제공군과 기존 절차군을 비교합니다. 전면 도입 시에는 도입 순서를 나눈 단계적 시험을 검토합니다.</p></article><article><b>02</b><p class="kicker">QUASI-EXPERIMENT</p><h2>이중차분·컷오프</h2><p>유사한 미도입 라인과 변화 차이를 비교하거나, 고정된 점검 cutoff가 실제 배정을 결정할 때만 경계 주변의 국소 효과를 검토합니다.</p></article><article><b>03</b><p class="kicker">VALIDITY CHECKS</p><h2>가정·라벨·교란 기록</h2><p>평행추세, cutoff 조작, 동시 공정 변경과 함께 점검된 건에만 결과가 남는 선택적 라벨 편향 및 인간 override를 감사합니다.</p></article></div><div class="implementation-note"><b>PROPOSED PROTOCOL</b><p>위 내용은 향후 현장검증 계획이며 완료된 실험이 아닙니다. 현재 FabGuard가 증명한 범위는 공개데이터의 오프라인 모델·Top-K 결과뿐입니다.</p></div></section>
    <section class="research-note"><div class="research-note-heading"><b class="sequence-number">07</b><p class="kicker">EXTERNAL CONTEXT</p><h2>유사한 실패 양상,<br>직접 비교는 아님.</h2></div><div><p>최근 공개된 독립 벤치마크(Patel, 2026)에서도 SECOM 데이터에 무작위 층화 80/20 분할을 적용한 Random Forest의 F1이 0%로 보고되어, FabGuard가 시간순 25% 홀드아웃에서 관찰한 고정 임계값 분류 실패와 유사한 양상을 보였습니다.</p><p>분할 방식과 평가 지표가 달라 직접 비교할 수는 없지만, 이 사례는 SECOM의 극심한 클래스 불균형에서 고정 임계값 기반 이진 분류가 실패할 수 있음을 보여주는 제한적인 외부 근거입니다.</p><a class="text-link" href="https://arxiv.org/abs/2606.24173" target="_blank" rel="noreferrer">독립 벤치마크 확인 ↗</a></div></section>
    <section class="boundary-quote"><span>THE HONEST RESULT</span><blockquote>${isEnglish ? `“At the 0.5 threshold, the model classified no Fail records.<br>That failure redirected the project from automated classification to <em>review ranking</em>.”` : `“0.5 임계값에서는 Fail을 분류하지 못했습니다.<br>그래서 자동 판정이 아닌 <em>위험순위화</em>에 집중했습니다.”`}</blockquote><p>${isEnglish ? "The failed performance is disclosed and reframed as decision support under a limited inspection budget." : "실패한 성능을 감추지 않고, 제한된 점검 예산에서 활용 가능한 의사결정 근거로 재정의했습니다."}</p></section>
    <section class="professional-evidence" aria-label="방법론과 운영 설계"><div class="section-heading"><div><p class="kicker">PROFESSIONAL EVIDENCE</p><h2>방법론에서 현장 경계까지.</h2></div><p>홈에서 분리한 검증·운영 근거입니다. 공개데이터 결과와 향후 현장 설계를 구분합니다.</p></div>${professionalEvidenceHtml}</section>`;

  const fieldSection = [...app.querySelectorAll("section")].find(section => section.querySelector(".kicker")?.textContent.includes("FIELD EFFECT"));
  app.querySelector(".principles-note")?.setAttribute("data-validation-step", "04");
  app.querySelector(".evidence-ladder")?.setAttribute("data-validation-step", "05");
  fieldSection?.setAttribute("data-validation-step", "06");
  fieldSection?.classList.add("field-effect-section");
  fieldSection?.querySelectorAll(".validation-grid article>b").forEach((number, index) => { number.textContent = `06${String.fromCharCode(65 + index)}`; });
  const research = app.querySelector(".research-note");
  if (research) {
    const details = document.createElement("details");
    details.className = "validation-details";
    details.innerHTML = `<summary><span>07 · EXTERNAL CONTEXT</span><strong>독립 벤치마크 비교 근거 보기</strong></summary>`;
    research.replaceWith(details);
    details.append(research);
  }
}

function syncNavigation(hash) {
  const activeRoute = hash.startsWith("detail/") ? "risks" : (hash === "result" || hash === "process" || hash === "answer-overview" || hash === "measured-evidence" || hash === "principle-demos") ? "summary" : hash;
  document.querySelectorAll("nav a[data-route]").forEach(link => {
    const active = link.dataset.route === activeRoute;
    link.classList.toggle("active", active);
    if (active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  });
}

function finishRoute(hash) {
  syncNavigation(hash);
  openDetailsForHash('#' + hash);
  const target = hash === "result" ? document.querySelector(".story-section") : hash === "answer-overview" ? document.querySelector("#answer-overview") : hash === "global" ? document.querySelector(".global-section") : hash === "process" ? document.querySelector("#process") : hash === "measured-evidence" || hash === "principle-demos" ? document.getElementById(hash) : null;
  // Focus belongs to this render, never to a delayed callback that could steal
  // the next keyboard action from the navigation or a disclosure control.
  if (target) {
    if (!target.hasAttribute('tabindex')) target.setAttribute('tabindex', '-1');
    target.focus({ preventScroll: true });
  }
  window.setTimeout(() => {
    if ((location.hash.replace(/^#/, "") || "summary") !== hash) return;
    if (target) {
      if (target.isConnected) target.scrollIntoView({ behavior: "auto", block: "start" });
    }
    else window.scrollTo({ top: 0, behavior: "auto" });
  }, 50);
}

function route() {
  if (!state.summary) return;
  const hash = location.hash.replace(/^#/, "") || "summary";
  document.body.classList.toggle('cc-overview-page', hash === 'overview');
  if (hash === "overview") {
    app.innerHTML = `<section class="state"><p>${isEnglish ? 'Loading saved records…' : '저장된 기록을 불러오는 중…'}</p></section>`;
    import('./command-center.mjs').then(({mountCommandCenter}) => {
      if ((location.hash.replace(/^#/, '') || 'summary') !== 'overview') return;
      mountCommandCenter(app, state, language);
    }).catch(() => {
      if ((location.hash.replace(/^#/, '') || 'summary') !== 'overview') return;
      app.innerHTML = `<section class="state"><h1>${isEnglish ? 'Overview unavailable' : '운영 개요를 표시할 수 없습니다'}</h1><p>${isEnglish ? 'No equipment status has been inferred.' : '장비 상태를 정상으로 추정하지 않습니다.'}</p><a class="button" href="#risks">${isEnglish ? 'Open the saved queue' : '기존 점검 목록 열기'}</a></section>`;
    });
  } else if (hash === "summary" || hash === "result" || hash === "answer-overview" || hash === "global" || hash === "process" || hash === "measured-evidence" || hash === "principle-demos") summaryView(); else if (hash === "risks") risksView(); else if (hash === "limitations") { if (!professionalEvidenceHtml) summaryView(); limitationsView(); } else if (hash.startsWith("detail/")) detailView(decodeURIComponent(hash.slice(7))); else app.innerHTML = `<section class="state"><h2>화면을 찾을 수 없습니다.</h2><a class="button" href="#summary">처음으로</a></section>`;
  if (isEnglish) translateEnglish();
  finishRoute(hash);
}

window.addEventListener("hashchange", route);
load();
