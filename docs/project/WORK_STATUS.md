# FabGuard 작업 상태와 다음 검증

## 2026-12-25 갱신 — 공개와 별도 연구의 경계

점검 기준: 공개 main [adc933a](https://github.com/heechan9/fabguard-ai/commit/adc933a2081bd0c3062e55144cd03353aad0d570) (이번 문서 변경 직전). 실제 공개 합성 결과 지연 실습 [#298](https://github.com/heechan9/fabguard-ai/pull/298)은 병합 상태입니다. 별도 오프라인 연구의 검증은 [12월 연구 업데이트](../research/DECEMBER_2026_RESEARCH_UPDATE.md)에 최신 상태로 요약합니다.

- 공개: 기존 연구실과 점검 흐름, 새 독립 소형 LOT·계측 예제, 산출물의 검증 범위 설명.
- 별도 연구: 공개 자료 InterQ·LAM/PVD 후속 비교, 품질 참고자료 검색, 계측·재현/복구·LOT 계보. 공개 모델, 운영 임계값·기존 정본 결과는 변경하지 않음.
- 아직 확인할 범위: 사용자 Windows 원본 전체 실행, 독립 신규 생산 LOT, 실제 도구/권한·MES·장비 연결, 정식 파일럿 효과.
- 단순 관련 연구 후보와 이미 검증한 실험을 구분. 별도 연구에 대한 CI 성공은 공개 웹 운영 배포나 현장 검증과 다릅니다.

아래 9월 상태 기록은 당시 스냅샷으로 보존합니다.

## 2026-09-26 갱신 — 확인 근거와 현재 상태

점검일: **2026-09-26**. 확인 기준 main: [`b807b4a`](https://github.com/heechan9/fabguard-ai/commit/b807b4ad335f6abfde699650d72e359c3147790e)
(`docs: clarify equipment SPC audit scope (#145)`). GitHub API로 PR 상태·CI를 직접 조회하고,
로컬에서 테스트를 다시 실행해 확인했다. 아래는 이 커밋 기준 상태이며, 다음 작업 전에
원격 main·PR·CI를 다시 확인한다.

### 병합된 최근 PR

- [#143](https://github.com/heechan9/fabguard-ai/pull/143) `docs: 실험 현황과 로봇 기능 방향 README 반영` — merged 2026-09-26 12:29 UTC
- [#144](https://github.com/heechan9/fabguard-ai/pull/144) `feat: 장비 CSV를 오프라인 SPC 점검 목록에 연결` — merged 2026-09-26 12:58 UTC
- [#145](https://github.com/heechan9/fabguard-ai/pull/145) `docs: 반영된 장비 CSV 점검 범위와 감사 경계 명확화` — merged 2026-09-26 13:44 UTC

### 열려 있는 Draft PR (병합되지 않음)

- [#137](https://github.com/heechan9/fabguard-ai/pull/137) — SECOM 시간순 순위 개선 가설 2개의 부정적 결과 보존 기록. `main`의 대표 V1 성능·모델·임계값·웹 표시는 바꾸지 않음. 노출된 홀드아웃 재사용 탐색 결과이며 독립 성능 확증으로 인용하지 않음.
- [#140](https://github.com/heechan9/fabguard-ai/pull/140) — KAMP S14/CN7/RG3 시간순 사출 불량 실험. 제품명 제외 RF가 후기 Top221 중 6/8건을 포착했으나 날짜별 Top10%(총 225건)에서는 0/8건. 운영 효과로 인용하지 않음.
- [#142](https://github.com/heechan9/fabguard-ai/pull/142) — SCATIM 공개 사출 데이터의 별도 외부 공정 품질 회귀 실험. #137·#140과 코드·결과를 공유하지 않으며 세 실험의 성능을 합산하지 않음.

세 PR 모두 GitHub API 조회 결과 `state: open`, `draft: true`이며 각 PR 본문이 위 경계를 자체적으로 명시한다.
README·CHANGELOG에서 완료 기능이나 독립 검증으로 소개된 곳은 확인되지 않았다.

### CI·테스트 재확인

- 기준 커밋의 GitHub Actions 체크: [`test` 성공](https://github.com/heechan9/fabguard-ai/actions/runs/36246175641/job/108415684427).
- 로컬 재실행(이 점검에서 직접 수행): `node --test 'tests/web/*.test.mjs'` **65/65 통과**,
  `PYTHONPATH=src python -m pytest tests/` **194 통과·3 skip·217 서브테스트 통과**.

### 장비 CSV → 오프라인 SPC 점검 (PR #144/#145) 경계 재확인

`/equipment/`의 CSV→SPC 점검 목록은 **오프라인 통계적 선별**이다. 사용자가 선언한 출처의
동일 장비·Recipe·패드 위치·시간순 측정값에서 고정 기준(베이스라인) 대비 이탈을
`pending` 상태로만 표시한다. 다음은 이 기능이 **의미하지 않는 것**이다.

- 사람의 검토·승인 결정이 기록된 것이 아니다 (`review_status`는 항상 `pending`).
- 실장비 연결이나 실제 장비 데이터 진위가 검증된 것이 아니다.
- 제품 불량 여부나 규격 합격/불합격이 판정된 것이 아니다.
- JSON 내보내기의 SHA-256은 사용자 파일과 계산 결과의 연결 증거일 뿐, 출처 인증이 아니다.

브라우저에서 파일 선택 → 분석 → JSON 저장까지 이어지는 실제 DOM 상호작용(E2E)은
이번 점검에서도 **미검증으로 남긴다** — `screenEquipmentCSV`/`parseCSV` 등 순수 함수 단위
테스트와 다운로드 가능한 합성 CSV의 종단 계산 테스트는 통과했지만, 실제 브라우저 클릭
흐름을 구동하는 자동 테스트나 수동 확인 기록은 저장소에 없다.

---

아래는 **2026-09-24 UTC 시점 기록이며 원문 그대로 보존한다.** 이후 절의 "현재 확인된 범위"·
"최근 검증 근거"·"다음 작업"은 위 2026-09-26 갱신 내용으로 덮어쓰지 않았다 — 당시 시점의
기록으로 읽는다.

점검일: **2026-09-24 UTC**. 확인 기준 main: [`20f1baf`](https://github.com/heechan9/fabguard-ai/commit/20f1baf3c81a7aec05567a5681063586aa40a635).
아래는 해당 커밋 기준 상태다. 다음 작업 전에 원격 main·PR·CI를 다시 확인한다.

## 현재 결론

RTE 연간 수집·SDT 실행, SMT 데스크톱 녹화, V1 저장 예측의 별도 재계산 검사는 병합 완료다.
점검 당시 열린 PR은 **0개**다. 기능·검증 기록을 갖춘 공개 데이터 기반 포트폴리오이며,
실제 제조 현장 성능이나 외부 전문가 검토가 완료된 시스템은 아니다.

## 완료한 작업과 남은 범위

| 영역 | 현재 확인된 범위 | 남은 범위 |
|---|---|---|
| SECOM V1 | [정본 결과](../../results/v1/RESULTS_SUMMARY.md), Phase 1; [#133](https://github.com/heechan9/fabguard-ai/pull/133)에서 저장 예측 392건의 지표·Top-K 별도 재계산 일치 | 새 모델 재추론과 독립 제조 데이터 평가가 아님. [홀드아웃 노출](../TEST_EXPOSURE.md)에 따른 잠정 상태 유지 |
| 자료 정정 이력 | [원본 해시·정정 근거·확정·후속 변경 검사](../INDEPENDENT_EVIDENCE_AUDIT.md) 구현, CI 연결 | 실제 제공자 정정 기록은 0개. 제공자 신원 인증·공식 검토를 뜻하지 않음 |
| RTE 2024 | [#132](https://github.com/heechan9/fabguard-ai/pull/132) 병합. [366일·17,568행 및 SDT 실행](../../results/rte-france-national-solar-2024/README.md) 완료 | 발전량 결측 2개·consolidated 2개·SDT 품질 경고 유지. 국가 집계 추정값으로 개별 설비 진단 불가 |
| SMT 녹화 | [#110](https://github.com/heechan9/fabguard-ai/pull/110) 병합·배포. 사용자 Windows Chrome 확인과 MP4 파일 검사 기록 | 모바일 실제 녹화·다른 브라우저 codec·전체 상태 동일성 계측은 미검증 |
| 교육 체험 | [#111](https://github.com/heechan9/fabguard-ai/pull/111) 병합. 알람 읽음/해소 구분·정비 사례·초기화 검증 기록 | 모든 모바일 기기·브라우저에서 검증했다는 뜻은 아님 |
| Fledge | [REST·복구·기존 WSL2 연동 기록](../FLEDGE_OPERATIONAL_VALIDATION.md) | 이번 점검에서 실 Fledge 재실행 없음. 물리 센서·운영 DB·공식 upstream 기여는 별도 |
| SMT→SPC→검토 | [합성 이벤트와 고정 기준·판단 감사](../MANUFACTURING_REVIEW_SLICE.md) 구현 | 실장비 자동 공급·인증된 검토자·다중 사용자 DB는 미구현 |
| 장비 CSV | 열 매핑·입력 검사와 별도의 [합성 SPC 체험](../SPC_SCREENING.md) | 업로드 CSV의 SPC 분석 연결은 후속 확장 |
| 기타 PV·기상 | [국가별 정본 목록](../../results/catalog.json)의 출처별 검증 기록 | 이번에 전부 재수집·재실행하지 않음. SECOM 외부 성능 증거로 합치지 않음 |
| NVIDIA AOI | [실행 전 계약](../validation/NVIDIA_TAO_AOI_EXPERIMENT_CONTRACT.md) | 이미지·라벨·GPU 확보와 실제 학습·평가 필요 |

SMT PC 확인은 중단 후 처음부터 재녹화, 닫은 뒤 덮개 잔류 없음, MP4 외부 재생에 대한
사용자 보고다. 제공 MP4의 H.264·1080×1920·9.951633초·전체 디코딩 검사는 별도 기록이다.
기존 검사 환경의 WebGL 제한과 502 관찰은 [과거 기록](WORK_STATUS_20260922_23.md)에 보존한다.
사용자 PC 성공만으로 과거 502의 근본 원인이 확정됐다고 해석하지 않는다.

## 최근 검증 근거

- [#133 PR CI](https://github.com/heechan9/fabguard-ai/actions/runs/35945744360):
  Python 총 197개 중 **194 통과·3 skip**, 웹 **51 통과**, 별도 재계산·정정 레지스트리 검사 성공.
- [병합 후 CI](https://github.com/heechan9/fabguard-ai/actions/runs/35945826254) 및 기준 커밋의 Vercel 상태 성공.
- 이 문서 정리는 새 모델 실험·원자료 재수집·브라우저 재검사를 수행한 기록이 아니다.
  CI 성공과 배포 성공을 실제 GPU·모바일 조작 검증으로 대체하지 않는다.

## 다음 작업

| 순서 | 작업 | 담당·선행조건 | 완료 기준 |
|---|---|---|---|
| 1 | [외부 검토 자료](../review/EXTERNAL_REVIEW_BRIEF.md) 전달 대상 결정·전달 | 최희찬; 검토자와 전달 경로 결정. 자료 작성 완료, 발송·회신은 아직 없음 | 대상자가 질문과 근거를 열람 가능 |
| 2 | 실제 피드백 기록·후속 처리 | 외부 검토자 응답 필요; Codex가 근거 대조·수정 보조 | 검토 버전·의견·수용/보류 사유·후속 PR 연결 |
| 3 | 모바일·브라우저 확인 | 자동 탐색 검증과 실기기 녹화 확인을 구분 | 기기·브라우저·조작·결과·제약 기록 |
| 선택 | 실제 업로드 CSV→SPC 연결 | 기준 구간·단위·최소 표본·관리한계 정책을 먼저 결정 | 합성 체험과 분리된 입력→분석 검증 |
| 후속 연구 | 독립 제조 데이터·AOI·실장비·Mistral | 데이터 자격·장비·실험별 실행 조건 확보 | 해당 실험계약에 따른 실제 실행 증거 |

현재 필수 추가 PC 작업을 요청하는 상태는 아니다. 모바일 녹화는 선택 검증이며,
독립 제조 데이터·전문가 응답·GPU 등 외부 조건이 필요한 일은 코드 정리만으로 완료할 수 없다.

## 과거 기록과 기여

[2026-09-22~23 인수인계 원문](WORK_STATUS_20260922_23.md)은 당시 대기 상태와
PR #39의 미채택 연구 후보를 보존한다. 과거의 Draft·44일 중단·미완료 표시는 현재 할 일 목록이 아니다.

최희찬은 상태 정리와 외부 검토 준비를 요청했다. Codex는 원격 상태와 정본 근거를 대조해
현재/과거 기록을 분리하고 검토 자료를 작성했다. 실제 전문가 의견은 만들어 넣지 않았다.
