<div align="center">

# FabGuard AI

### 같은 수만큼 점검할 때, 무엇을 먼저 보면 불량을 더 찾을 수 있을까?

**FabGuard는 점검 순서를 제안합니다. 근거가 부족하면 보류하고, 최종 판단과 조치는 엔지니어가 합니다.**

</div>

### 실제 기록에서 확인한 결과

| 데이터 | 비교 결과 |
|---|---|
| [SECOM](results/v1/RESULTS_SUMMARY.md) · 불량 점검 순위 | 후기 392건 중 40건을 우선 점검해 불량 **5/24건** 포착. 나머지 19건은 점검 범위 밖. 홀드아웃 노출이 있는 잠정 결과. |
| [LAM 9600](https://github.com/heechan9/fabguard-ai/blob/cc3a5cd2569d49087b3c03d5b6b9ae9d25a21d46/docs/research/LAM9600_OFFLINE_BENCHMARK.md) · 식각 이상 비교 | 센서에 광학 신호를 더한 비교는 **9→8건**(15장 점검). 별도의 초기 관측 비교는 **4→6건**(10장 점검). 의도적으로 만든 이상이며 양산 검증은 아닙니다. |
| [OTFT](#otft-offline-study) · 전류 변화 예측 | 평균 오차 **2.429→2.002%p**. 무작위 5분할에서 폴드당 2개씩 총 10개 점검. 두 방법 모두 드리프트 기준 대상 **10/16개** 포착. 불량 판정이 아닙니다. |

각 데이터에서 별도로 수행한 오프라인 평가입니다. 실제 공장에 설치해 수율 개선이나 자동 불량 판정을 검증한 것은 아닙니다.

### 최근 연구 업데이트 · 2026-12-26

[12월 24~25일 연구·검증 요약 (한/영)](docs/research/DECEMBER_2026_RESEARCH_UPDATE.md)에서 공개 CiP-DMD 가공 자료, 식각·PVD 비교, 계측 증거, 품질 자료 수집, 재현·복구 및 LOT 계보 연구를 구분해 확인할 수 있습니다. **기존 SECOM 정본과 공개 운영 모델은 그대로이며**, 별도 오프라인 연구 결과를 현장 실증으로 해석하지 않습니다. 새 [합성 LOT 예제](tests/test_public_lot_genealogy_example.py)와 [합성 계측 예제](tests/test_public_metrology_reference_examples.py)는 원장 누락·알람 오류·국소 신호·반복 관측·구간 통계의 반례를 보여 줍니다.

**2026-12-26 공개판 확인** · [기준 커밋 `1471431`](https://github.com/heechan9/fabguard-ai/commit/1471431adc05b461abe775f1fdb847886cbc2c9a): [#302](https://github.com/heechan9/fabguard-ai/pull/302)로 네덜란드 TU/e QMS 공개 자료의 선언 열 구조를 검토하는 [읽기 전용 입력 진단](docs/QMS_SOURCE_LAYOUT.md)을 병합했습니다. 누락·비수치·상대시간 역전·미선언 필드를 구분하고, 불명확한 채널을 추정하거나 입력을 승인하지 않습니다. 공개 저장소의 합성 테스트와 CI·CodeQL·wheel 검사를 확인했으며, 해당 기준 커밋의 [Vercel 성공 상태](https://vercel.com/heechan9/fabguard-ai/98PLBrNVCyZ5sNwoLw1v43mJr4eV)도 확인했습니다. QMS 진단은 오프라인 Python 기능으로 웹 UI에 연결되었다는 뜻이 아닙니다. 실제 계측 보정·웨이퍼 식별·양산 성능·SECOM 모델 승격의 근거는 아닙니다.

**추가 오프라인 합성 검증 도구:** [SEM 교정·AOI 계보·완료 LOT 시점 확인](docs/research/SYNTHETIC_EVIDENCE_DIAGNOSTICS.md). 선언 간 불일치, 분할 간 중복 후보, 결정 이후 가용 기록을 점검하며 실제 데이터나 모델 승인 없이 항상 HOLD를 유지합니다.

**원리 체험:** [장비 CSV 점검](https://fabguard-ai.vercel.app/equipment/) · [TFT 합성 곡선](https://fabguard-ai.vercel.app/tft/index.html) · [AFM 합성 표면](https://fabguard-ai.vercel.app/afm/index.html)

**3D·별도 확장:** [SMT 실장기](https://fabguard-ai.vercel.app/smt/) · [OHT 이송](https://fabguard-ai.vercel.app/oht/) · [UR3 공개 센서 기록](https://fabguard-ai.vercel.app/robot/ur3/index.html)

<!-- primary-navigation -->
<p align="center">
  <a href="https://fabguard-ai.vercel.app/"><strong>🌐 웹 데모 보기 →</strong></a> ·
  <a href="https://fabguard-ai.vercel.app/research-hub/index.html"><strong>통합 연구실</strong></a> ·
  <a href="https://fabguard-ai.vercel.app/smt/">SMT 3D 실험실</a> ·
  <a href="https://fabguard-ai.vercel.app/secom/">반도체 분석</a> ·
  <a href="https://fabguard-ai.vercel.app/tft/index.html">TFT 합성 곡선 연구실</a> ·
  <a href="https://github.com/heechan9/fabguard-ai/blob/main/results/v1/RESULTS_SUMMARY.md">📊 정본 결과</a> ·
  <a href="https://github.com/heechan9/fabguard-ai/blob/main/docs/PHASE1_ADVANCED_VALIDATION.md">🔬 상세 검증 결과</a> ·
  <a href="https://github.com/heechan9/fabguard-ai/blob/main/docs/validation/REPRODUCIBILITY.md">🧪 재현 방법</a> ·
  <a href="https://github.com/heechan9/fabguard-ai/blob/main/docs/project/ROADMAP.md">🗺️ 로드맵</a>
</p>
<!-- /primary-navigation -->

**파일 찾기:** [전체 문서 지도](docs/README.md) · [웹 코드 안내](web/README.md) · [결과 자료 목록](results/README.md)

<div align="center">

<img src="docs/assets/fabguard-dusk-hero-v3.jpg" alt="FabGuard의 목표 운영상과 엔지니어 중심 의사결정을 표현한 독자 제작 콘셉트 이미지" width="820">

<br>

<p>
  <a href="https://github.com/heechan9/fabguard-ai/actions/workflows/ci.yml"><img src="https://github.com/heechan9/fabguard-ai/actions/workflows/ci.yml/badge.svg" alt="CI status"></a>
  <a href="https://github.com/heechan9/fabguard-ai/blob/main/pyproject.toml"><img src="https://img.shields.io/badge/Python-3.11-3776AB?logo=python&amp;logoColor=white" alt="Python 3.11"></a>
  <a href="https://github.com/heechan9/fabguard-ai/blob/main/docs/validation/DATASET_CARD.md"><img src="https://img.shields.io/badge/UCI_SECOM-1%2C567_runs-6257E8" alt="UCI SECOM dataset"></a>
  <a href="https://github.com/heechan9/fabguard-ai/blob/main/results/v1/RESULTS_SUMMARY.md"><img src="https://img.shields.io/badge/evidence-provisional-E9A23B" alt="Provisional evidence"></a>
  <a href="https://github.com/heechan9/fabguard-ai/blob/main/docs/project/PRD.md"><img src="https://img.shields.io/badge/final_decision-human-00A7B5" alt="Human final decision"></a>
  <a href="https://github.com/heechan9/fabguard-ai/blob/main/docs/project/ROADMAP.md"><img src="https://img.shields.io/badge/global_data_contract-roadmap-5B5FEF" alt="Global data roadmap"></a>
</p>

</div>

<!-- secondary-navigation -->
<p align="center">
  <a href="https://github.com/heechan9/fabguard-ai/blob/main/docs/MELBOURNE_COLLABORATION.md">🌏 English overview</a> ·
  <a href="https://github.com/heechan9/fabguard-ai#global-data-roadmap">🌍 국가별 데이터</a> ·
  <a href="https://github.com/heechan9/fabguard-ai#tool-roles">🧰 도구별 역할</a> ·
  <a href="https://github.com/heechan9/fabguard-ai/blob/main/docs/governance/CONTRIBUTIONS.md">👥 기여 기록</a>
</p>
<!-- /secondary-navigation -->

<p align="center"><sub>위 이미지는 독자 제작 콘셉트이며 실제 공장·제휴·현장 배포 실적을 나타내지 않습니다.</sub></p>

---

## 통합 연구실과 3D 데모 · 2026-12-08 운영 반영

[통합 연구 대시보드](https://fabguard-ai.vercel.app/research-hub/index.html)에서 **예제 묶음 → 독립 예제 실행**을 눌러 보세요. 기준 예제와 근거 누락·악화 예제를 바꿔 보며, 기록이 부족할 때 어떤 결과를 보류하는지 확인할 수 있습니다.

| 웹 데모 | 무엇을 볼 수 있나요? |
|---|---|
| [TFT](https://fabguard-ai.vercel.app/tft/index.html) · [AFM](https://fabguard-ai.vercel.app/afm/index.html) | 가상 TFT 곡선의 결측 복원과 가상 표면 스캔 차이 비교 |
| [프로브스테이션](https://fabguard-ai.vercel.app/probe/index.html) · [3D NAND](https://fabguard-ai.vercel.app/nand/index.html) · [LAM 9600](https://fabguard-ai.vercel.app/lam9600/index.html) | 가상 측정 기록과 채널홀 형상 검토, 별도 공개 식각 집계 |
| [SMT 3D](https://fabguard-ai.vercel.app/smt/index.html) · [OHT 이송](https://fabguard-ai.vercel.app/oht/) | 실장기 내부 부품과 작동 순서, 천장 이송 장치의 이동 과정. 모든 장비의 내부 분해도가 구현된 것은 아닙니다. |

- **배포·검증:** [#275](https://github.com/heechan9/fabguard-ai/pull/275)로 병합한 통합 웹데모는 [`e68c837`](https://github.com/heechan9/fabguard-ai/commit/e68c8379dbda362f1e94640f21221d14102f55ca) 기준 운영 주소 연결을 확인했습니다. 운영 주소 8개가 응답했고 Chrome에서 대시보드의 합성 예제 두 묶음을 실행했습니다. 병합 전 후보 `fa0b128`에서는 [GitHub Actions 11종](https://github.com/heechan9/fabguard-ai/pull/275/checks)이 통과했습니다. Android 실기기 손동작은 미검증입니다. 이전 정상 배포 [`bcb267b`](https://github.com/heechan9/fabguard-ai/commit/bcb267b42e349beb6fa4aae66e6ed3c4b6a6b3c8)는 롤백 기준이며, 롤백은 실행하지 않았습니다.
- **[검사 결과 수신 지연 실습](https://fabguard-ai.vercel.app/research-hub/index.html#feedback)** · 합성 시료 9개 중 2개를 확인합니다. 과거 검사 결과의 도착일과 오늘 설비 신호의 누락 여부를 바꾸고, 새로 찾거나 놓친 불합격을 대조합니다. [선정 규칙과 예제](docs/research/INSPECTION_FEEDBACK.md)
- **LAM 9600 공개 오프라인 집계:** 장비 센서에 OES를 더한 비교는 126장·의도적 이상 20장·검사 15장에서 **9→8건 포착**. 별도 초기 20회 관측 비교는 84장·의도적 이상 11장·검사 10장에서 **4→6건 포착**했지만, 차수 33의 평균 정밀도(AP)는 **0.525→0.398**로 하락했습니다. [고정 공개 보고서](https://github.com/heechan9/fabguard-ai/blob/cc3a5cd2569d49087b3c03d5b6b9ae9d25a21d46/docs/research/LAM9600_OFFLINE_BENCHMARK.md)
- **범위:** 각 연구실은 독립적인 합성 실습 또는 별도 공개 집계입니다. 서로 다른 소자·웨이퍼의 결과를 합산하지 않습니다. 실제 생산 불량 판정·조기경보·수율 개선·장비 제어 또는 SECOM 성능 개선의 증거가 아닙니다.

<a id="otft-offline-study"></a>

### 공개 OTFT 측정 데이터 · 별도 오프라인 연구

[공개 유기 박막 트랜지스터(OTFT) 스트레스 실험 데이터](https://doi.org/10.34810/data3006)에서 소자 100개를 분석했습니다. 이 비교는 위 TFT 합성 웹 데모와 별개입니다. 이후 전류 변화율의 절댓값이 20% 이상인 16개를 드리프트 대리 라벨로 삼았습니다. 제조 불량 여부는 확인되지 않았습니다.

소자 100개를 무작위 5분할(시드 20261205)했습니다. 두 방법 모두 매 평가 폴드 20개 중 2개씩, 총 10개를 점검했습니다. AP와 MAE는 각 소자의 폴드 밖 예측 100개에서 계산했습니다.

| 초기 측정 특징 | 평균 정밀도(AP) ↑ | 전류 변화율 평균 절대오차(MAE, %p) ↓ | 총 10개 점검 시 포착 / 대리 라벨 16개 |
|---|---:|---:|---:|
| 초기 전류 기울기만 사용 | 0.878 | 2.429 | 10/16 |
| 초기 전류 수준과 기울기 사용 | 0.938 | 2.002 | 10/16 |

평균 정밀도와 오차는 개선됐지만, 같은 점검 물량에서 추가로 잡은 건수는 없었습니다. 이 수치는 한 평가 분할의 결과이지 여러 분할의 평균이나 실제 팹 검증 결과가 아닙니다. 위 DOI는 원자료 출처이며, 이 비교의 재현 코드 링크는 아닙니다.

아래 12월 7일 기록은 당시의 공개 상태를 보존한 스냅샷입니다.

## 이전 기록: TFT 웹 연구실 · 2026-12-07 공개 상태 (당시 스냅샷)

**확인 기준:** 공개 main [`fc1bbe5`](https://github.com/heechan9/fabguard-ai/commit/fc1bbe5e9a1a98fa8a6ac6fbe7711dccd673dabf) 및 [Vercel 운영 배포](https://vercel.com/heechan9/fabguard-ai/AQ2mHXop95edok3tF1sKiHjdV1Ss)의 커밋 일치·READY 상태를 확인했습니다. 아래 기존 프로젝트 상태와 과거 검증 기록은 해당 날짜의 스냅샷입니다.

| 구분 | 공개 기능과 검증 범위 |
|---|---|
| **[TFT 합성 곡선 연구실](https://fabguard-ai.vercel.app/tft/index.html)** | [#265](https://github.com/heechan9/fabguard-ai/pull/265) 병합·운영 배포 메타데이터 확인. 25점 가상 I–V 곡선, 연속 결측 선택, 선형/PCHIP 비교, MAE, 관측·복원·보류 기록. PR의 고정 head에서 웹 테스트 437개·워크플로 8개 통과 및 PC/모바일 미리보기 검사 기록. 운영 배포 후 별도 브라우저 재검사는 이 확인에 포함하지 않습니다. |
| **[TFT 오프라인 계산 예제](docs/research/synthetic-tft-gap/README.md)** | [#264](https://github.com/heechan9/fabguard-ai/pull/264) 병합. 동일한 가상 곡선의 Python/SciPy 계산과 전압 구간·끝단·미확인 전압 보류를 재현합니다. |
| **AFM 합성 표면 연구실** | [#266](https://github.com/heechan9/fabguard-ai/pull/266) 검토용 PR. 전체 및 사전 지정 ROI의 높이 차이 MAE/RMS, 누락·잘못된 ROI 보류. 2026-12-07 확인 시점에는 main 미병합·정식 운영 미반영이며 최신 브라우저 검사를 별도 진행 중입니다. |
| **식각 공정 비교** | [#263](https://github.com/heechan9/fabguard-ai/pull/263) 별도 검토 중인 공개 오프라인 연구입니다. 현재 운영 기능으로 간주하지 않습니다. |

위 연구실은 계측과 데이터 품질 개념을 설명하는 합성 실습입니다. 실제 TFT·AFM 계측값, 자동 불량 판정, 수율·비용 개선을 입증하지 않으며, SECOM 정본 평가의 성능 수치도 변경하지 않습니다.

## 30초 요약

빠르게 훑어보실 분은 아래 표로 충분합니다. 방법론을 검토하시는 분은 [실험계약](docs/validation/EXPERIMENT_CONTRACT.md)부터 확인해 주세요.

| 질문 | 답 |
|---|---|
| 무엇을 해결하나요? | 모든 생산 건을 정밀 점검하기 어려울 때 **위험도가 높은 기록부터 볼 수 있도록 점검 순서**를 만듭니다. |
| AI가 불량을 확정하나요? | 아닙니다. AI는 우선순위와 참고 변수를 제시하고 **최종 판단은 엔지니어가 합니다.** |
| 무엇으로 시험했나요? | 미국 UCI가 공개한 반도체 공정 데이터 **1,567건·익명 측정변수 590개**로 오프라인 시험했습니다. |
| 현재 결과는 어떤가요? | 후기 검증 392건 중 상위 40건을 먼저 봤을 때 전체 불량 24건 중 **5건을 포착**했습니다. 자동 불량 판정 성능은 확보하지 못했습니다. |
| 실제 공장에서 검증했나요? | 아직 아닙니다. 수율 개선·비용 절감·고장 예방 효과를 주장하지 않습니다. |

### 첫 V1에서 현재까지 (한국시간 기준)

| 구분 | 할 수 있는 일과 한계 |
|---|---|
| **처음 · 2026-08-29** | [V1 `5c40a8d`](https://github.com/heechan9/fabguard-ai/tree/5c40a8dddfaf4e3f9008a599436b723d8ab544c4)부터 SECOM 위험순위·상세 화면, 누출 방지 전처리와 시간순 평가가 있었습니다. |
| **현재 · 2026-10-25** | [배포 기준 `cce8360f`](https://github.com/heechan9/fabguard-ai/tree/cce8360fba1920fa8465da79dbd3b35cee2c4ae8)는 장비 CSV 입력 점검·고정 기준선 SPC, 설명용 로봇의 정상/불량/보류 이송, 정비 이력 검토·JSON 다운로드→로컬 Python 감사까지 제공합니다. Python 감사는 웹 백엔드에 연결되지 않았습니다. |
| **아직 못 입증한 것** | 실제 현장 탐지 성능·자동 제어·현장 KPI 개선, 전체 원본 아카이브 해시 대조, 실제 휴대전화·스크린리더 사용성은 미검증입니다. 로봇 이송은 합성 규칙을 쓰는 설명용 시뮬레이션입니다. |

**예측 성능 향상을 뜻하지 않습니다.** SECOM 잠정 결과는 AP **0.0935**, 상위 40건에서 불량 **5/24건**으로 V1과 같습니다. 로봇 SPC 경보 **9·0·3건**은 정상 개발자료 **1,043개 창**의 탐색 결과이며 탐지 성능이나 방법 간 우열을 입증하지 않습니다. 미검증 성능 지표는 `null`을 유지합니다.

검사 근거(원문 로그 미첨부, 아래 수치는 로컬 실행 기록에 따름): `cce8360f`와 동일한 통합 tree `d7b0377e`에서 `node --test tests/web/*.test.mjs` **120건 통과**, `PYTHONPATH=src python -m unittest discover -s tests -v` **287건 중 284건 통과·환경 의존 3건 건너뜀**. [해당 main CI](https://github.com/heechan9/fabguard-ai/actions/runs/40108975187)와 [배포 브라우저 검사](https://github.com/heechan9/fabguard-ai/actions/runs/40108975237), [실행 결과 요약·화면·해시 근거](https://drive.google.com/file/d/12QbzaWdZ2jU-hT4_aIGPoTaPYGkWucoW/view)를 함께 확인할 수 있습니다. PC·390·360 폭 브라우저 검사는 모바일 화면 크기 에뮬레이션이며 실제 휴대전화·스크린리더 검증과 구분합니다.

### 문제를 어떻게 정하고 검증했나요?

최희찬의 문제·범위 결정과 AI 보조 구현을 구분하여 기록하는 개인 프로젝트입니다.
코드와 문서 대부분은 Codex가 작성했으며, 단독 직접 코딩 성과로 표현하지 않습니다.

| 확인할 판단 | 클릭해서 볼 증거 | 현재 한계 |
|---|---|---|
| 점검 여력이 제한될 때 위험순위를 사용 | [점검 범위별 결과](results/v1/top_k_test.csv) | 상위 40건에서 불량 5건 포착, 전체 불량 24건 중 19건은 범위 밖 |
| 평가 실패와 노출을 공개 | [홀드아웃 노출 기록](docs/TEST_EXPOSURE.md) | 잠정 결과이며 독립 제조 데이터 검증 필요 |
| AI 구현과 사람의 기여를 구분 | [AI 활용 기록](docs/governance/AI_USAGE.md) · [기여 기록](docs/governance/CONTRIBUTIONS.md) | 사용자의 직접 재현·수정 범위는 해당 기록으로 확인 |

[프로젝트의 판단과 증거 구성](docs/AX_PORTFOLIO_APPLICATION.md)에서 화면별 근거와 검토 질문을 확인할 수 있습니다.

### 이렇게 사용합니다

| 단계 | FabGuard가 하는 일 | 사용자가 보는 결과 |
|---|---|---|
| **1 · 데이터 입력** | 생산 건별 측정값을 읽고 결측·상수·중복 열을 학습 경계 안에서 처리합니다. | 분석 가능한 생산 기록 |
| **2 · 위험도 분석** | 자동 합격·불합격 판정 대신 각 생산 건의 상대적인 위험점수를 계산합니다. | 위험도가 높은 순서 |
| **3 · 우선점검 목록** | 현장의 점검 여력에 맞춰 상위 5%·10%·20% 등 먼저 볼 범위를 제시합니다. | 생산 건별 점수와 우선 확인 변수 |
| **4 · 엔지니어 검토** | AI가 원인이나 조치를 확정하지 않고 실제 설비·공정 이력과 대조하도록 넘깁니다. | 재검사·설비점검·기록 여부를 사람이 결정 |

### 이전 프로젝트 상태 기록 · 2026-12-05

**2026-12-05 공개판 확인** · GitHub `main`의 확인 시점 커밋 [`a527fc5`](https://github.com/heechan9/fabguard-ai/commit/a527fc5b54dca99955efa19e99c74995ab024c14).

| 구분 | 확인한 상태 |
|---|---|
| **공개 데모** | [홈](https://fabguard-ai.vercel.app/)에서 생산 기록의 점검 순서와 근거를 살펴보고, [장비 CSV](https://fabguard-ai.vercel.app/equipment/)에서는 고정 기준으로 검토할 항목을 추립니다. 최종 판단은 사람이 하며, 웹 화면은 실제 설비 제어나 자동 불량 판정을 하지 않습니다. |
| **선택형 학습** | 로봇 신호가 감지되고 PLC·MES를 거쳐 기록되는 과정을 같은 작업·시도 단위로 대조하는 합성 예제가 [#257](https://github.com/heechan9/fabguard-ai/pull/257)로 `main`에 병합됐습니다. 운영 홈의 HTML에서 학습 버튼과 연결 스크립트 경로를 확인했습니다. 실제 장비 동작 완료나 안전을 입증하는 기능은 아닙니다. |
| **배포 확인** | 홈·SMT 공유 미리보기 메타데이터는 [#258](https://github.com/heechan9/fabguard-ai/pull/258)로 병합됐습니다. 해당 커밋의 [Vercel 상태](https://vercel.com/heechan9/fabguard-ai/BR85yAsKksj8x6PAYnKJPXETApKy)는 성공이며, 운영 홈·SMT 두 페이지의 응답과 공유 제목을 확인했습니다. 브라우저 상호작용·실장비·현장 성능을 이 확인으로 검증한 것은 아닙니다. |
| **판단 근거 기록** | [선택형 오프라인 도구(sidecar)](docs/research/MANUFACTURING_AGENTIC_DECISION_BASIS.md)는 엔지니어 판단에 당시 참고한 관측 기록과 이유를 연결합니다. 기록의 연결을 검사하는 보조 도구이며, 근거가 사실인지 인증하거나 보류를 승인으로 바꾸지 않습니다. |
| **오프라인 계측 연구** | [계측 검토 체크리스트](docs/measurement-evidence-validation.md)가 [#260](https://github.com/heechan9/fabguard-ai/pull/260)으로 `main`에 병합됐습니다. 단위·측정점 상태·스윕 방향·소자 식별·기록 시각을 확인하는 **문서**입니다. [가상 예제](docs/measurement-evidence-validation.md#worked-example-fictional-records-only)에서 측정 시각과 실제로 기록을 볼 수 있었던 시각을 구분하고, 비교 보류 건을 별도로 세는 방법을 보여줍니다. 운영 코드·계측 원자료·새 불량 예측 성능을 공개한 변경은 아닙니다. |
| **불량 포착 근거** | 공개 SECOM 후기 392건에서 40건을 먼저 보았을 때 불량 **24건 중 5건 포착, 19건 미포착**입니다. [정본 결과](results/v1/RESULTS_SUMMARY.md)와 [평가셋 노출 기록](docs/TEST_EXPOSURE.md)을 함께 보세요. 자동 판정, 독립 공장 검증, 수율 개선의 증거는 아닙니다. |

<details>
<summary><strong>이전 기능·CI 확인 기록 (2026-11-19)</strong></summary>

**2026-11-19 확인한 고정 소스 스냅샷 [`ff56e8d`](https://github.com/heechan9/fabguard-ai/commit/ff56e8d3623e661ca8b7373c55924267c18c506a) 기준:** [#236](https://github.com/heechan9/fabguard-ai/pull/236)·[#239](https://github.com/heechan9/fabguard-ai/pull/239)의 폰트 CI 보완과 [#237](https://github.com/heechan9/fabguard-ai/pull/237)의 SMT 구조 보기가 병합됐습니다. 이 상태 요약은 해당 SHA의 기록이며 이후 main 변경이나 최신 배포 상태를 자동으로 나타내지 않습니다. 아래에서 이 스냅샷의 구현, 웹 UI 연결, 오프라인 Python 기능과 운영 검증을 구분합니다. 기록·화면 기능 확장은 모델 성능이나 현장 효과 개선을 뜻하지 않습니다.

- **소개와 탐색:** `/`는 프로젝트 소개, `/#overview`는 저장 결과 운영 개요입니다. [#209](https://github.com/heechan9/fabguard-ai/pull/209)·[#210](https://github.com/heechan9/fabguard-ai/pull/210)에 따라 소개·운영 개요·3D·우선점검·반도체 분석·검증과 한계를 상단에서 이동하고, 전문 설명은 펼쳐 봅니다. 모든 스크립트 화면은 저장 선택이 없으면 다크이며 실버 선택을 유지합니다. 무스크립트 연구 화면의 테마는 해당 화면에만 적용됩니다.
- **저장 순위와 사람 검토:** `/#risks`의 저장된 상위 50건에서 20·40·50건을 표시합니다. `/review/`의 검토 메모·체크리스트·인계 JSON은 브라우저에서 사용자가 저장하는 기록입니다. 입력·저장 완료가 현장 승인이나 검토의 진위를 입증하지 않습니다.
- **장비 CSV 오프라인 점검:** `/equipment/`는 CSV 열·단위를 연결하고 시간순 측정에 고정 SPC 기준을 적용해 `pending` 목록과 원본 바이트 SHA-256 JSON을 저장합니다. 입력을 바꾸면 이전 결과를 지웁니다. 서버 업로드·실장비 진위 확인·불량 확정·설비 제어 기능이 아닙니다.
- **SMT 웹 UI와 자료별 경계:** `/smt/`에 [#237](https://github.com/heechan9/fabguard-ai/pull/237)의 노즐·레일·피더·기판 선택/강조와 설명이 연결됐습니다. 실제 장비 CAD·물리 검증이나 측정값이 아니며, 기존 합성 시뮬레이션·판정·내보내기 계약은 유지합니다. SMT·AGV·OHT는 합성 설명용 시연입니다. UR3 화면은 공개 실험실 센서 기록 **7,409행·19채널**을 결측·시간 공백과 함께 탐색·재생합니다. SECOM은 별도 오프라인 평가이며 이 자료들을 하나의 현장 성능으로 합산하지 않습니다. 기존 [#190](https://github.com/heechan9/fabguard-ai/pull/190)의 선별 통합은 원본 Draft 전체의 병합을 뜻하지 않습니다.
- **main의 오프라인 Python 기능:** [판단근거·품질](docs/research/MANUFACTURING_AGENTIC_DECISION_BASIS.md), [두 원천 매핑 진단](docs/SEMANTIC_MAPPING_PROTOTYPE.md), [점수 경고](docs/SCORE_DIAGNOSTICS.md), [점검 선택 요약](docs/INSPECTION_SELECTION_SUMMARY.md)은 읽기 전용 검토 도구입니다. [선택형 CLI](docs/offline_review_diagnostics.md)는 기존 근거를 재검증해 판단근거·품질·선택형 매핑 결과를 함께 기록하며 HOLD·pending·unknown을 승인으로 바꾸지 않습니다. 점수 경고와 점검 선택 요약은 별도 API입니다. 실제 관측 행 연결·권한/시각 인증·AAS/설비 제어는 제공하지 않습니다. 이 Python 기능들이 모두 웹 UI에 연결됐다는 뜻은 아닙니다.
- **배포와 검증 근거:** [일반 CI](https://github.com/heechan9/fabguard-ai/actions/runs/44328402373), [UR3 검사](https://github.com/heechan9/fabguard-ai/actions/runs/44328402438), [Sitewide 실행](https://github.com/heechan9/fabguard-ai/actions/runs/44328402448), [로봇·맥락 브라우저 검사](https://github.com/heechan9/fabguard-ai/actions/runs/44328402375)는 위 main SHA의 실행 기록입니다. 각 링크에서 대상 SHA·시도 번호·종료 상태와 실제 검사 범위를 확인하세요. 진행 중인 실행을 성공으로 합산하지 않습니다. GitHub 병합, CI 결과, 운영 배포 일치와 실제 화면 검증은 각각 별도 근거가 필요합니다. 배포 메타데이터의 READY만으로 실제 운영 WebGL 렌더·물리 휴대전화 GPU/터치/프레임 성능을 입증하지 않습니다.
- **Bosch 식각 후향 연구 ([#219](https://github.com/heechan9/fabguard-ai/pull/219), 2026-11-19 확인):** 커밋 `9b607b9` 기준 [GitHub Actions 5개 워크플로](https://github.com/heechan9/fabguard-ai/pull/219/checks)가 성공했고 [CodeRabbit의 수정 요청은 0건](https://github.com/heechan9/fabguard-ai/pull/219#issuecomment-6921647258)입니다. 2026-11-19 확인 당시 연구 요약은 Draft였으며, 이 기록은 운영 배포나 실제 운영 화면 검증의 근거가 아닙니다. 식각 깊이 예측은 34개 웨이퍼·4개 LOT의 저장 결과를 집계한 후향 실험입니다. 89점 계측은 공정 다음 해에 이뤄졌으며, 새 LOT 독립 평가나 당시 계측 전 예측 성능을 입증하지 않습니다.
- **과거 확인 이력:** 아래 연구 PR 상태는 날짜를 붙인 과거 스냅샷입니다. 기존 #211의 2026-11-10 Draft 확인 기록은 이번 #236 병합과 별개이며, 원본 Draft 전체가 병합됐다는 뜻이 아닙니다.

</details>

| 구분 | 현재 상태 |
|---|---|
| **구현·재현 확인** | SECOM 데이터 감사, 누출 방지 학습, 시간순 평가, Top-K 우선점검표, 재현 명령과 웹 데모. 성능 수치는 홀드아웃 노출 이력이 있는 잠정 결과 |
| **도구 검증 완료** | Fledge v3.1.0 실연동, Frictionless v5.19.0 계약, Solar Data Tools v2.1.5 합성·관측 PV 실행, 합성 SMT 이벤트→Frozen SPC→사람 검토 감사 슬라이스 |
| **장비 CSV 오프라인 점검** | [SPI CSV 입력·SPC 점검 화면](https://fabguard-ai.vercel.app/equipment/)에서 동일 패드·Recipe의 시간순 측정값을 고정 기준으로 선별해 `pending` 목록과 원본 바이트 SHA-256 연결 JSON을 저장. 현장 성능·사람 검토 완료 증거는 아님 |
| **로봇 원본 시계열 실험** | [IMAD-DS 로봇 암 학습·평가](docs/ROBOT_IMAD_BENCHMARK.md)는 실험실 센서 구간 2,303개를 사용한 별도 오프라인 벤치마크. 대상 조건의 세션 분리 AUROC 0.479로 운영 적용 근거가 없음 |
| **실데이터 시스템 데모** | 호주 DKASC Alice Springs 2025 관측값 105,120개 슬롯을 정규화하고 Frictionless→SDT 경로로 검증 완료 |
| **후속 시스템 데모** | 영국 PV_Live 2025 추정값 17,520개 구간과 EU PVGIS Brussels 2020 기준값 8,784개 구간을 Frictionless→SDT로 검증 완료 |
| **미검증** | 실제 MES/FDC 연동, 독립 반도체 공장 데이터 성능, 실제 현장 KPI 개선 |

> **중요한 경계:** 태양광 데이터 연계는 데이터 수집·품질·감사 파이프라인의 호환성 데모입니다. SECOM 반도체 모델의 외부 성능 검증으로 사용하지 않습니다.

<details>
<summary><strong>이전 연구 초안 확인 기록 (2026-10-30)</strong></summary>

2026-10-30 확인 당시 다음 원본 PR은 **open Draft**였습니다. 이 목록은 현재 PR 상태의 자동 조회가 아닙니다. 최신 병합 여부는 각 PR에서 확인하세요. 아래에 명시한 선별 통합은 원본 Draft 전체의 채택과 구분합니다.

- [#179](https://github.com/heechan9/fabguard-ai/pull/179)·[#180](https://github.com/heechan9/fabguard-ai/pull/180)의 로봇 기록 작업, [#182](https://github.com/heechan9/fabguard-ai/pull/182)의 BOSCH/voraus 자료 자격 감사, [#183](https://github.com/heechan9/fabguard-ai/pull/183)의 학습 분포·P-A-D-A·입력 계약, [#184](https://github.com/heechan9/fabguard-ai/pull/184)의 현장 대응·알람 부담 평가 계획도 당시 원본 PR 기준 별도 미병합으로 기록했습니다. #180에서 선별한 UR3 재생 부분만 #190으로 통합했으며 원본 Draft 전체를 병합한 것은 아닙니다. 제안·검사 통과를 현장 검증이나 채택으로 바꾸지 않습니다.

아래 세 데이터 실험도 같은 확인 시점의 Draft 연구 기록입니다.

| 실험 | 확인한 내용 | 해석 경계 |
|---|---|---|
| [#137 SECOM 시간순 위험순위](https://github.com/heechan9/fabguard-ai/pull/137) | 음성 결과를 포함한 후속 시간순 평가 | 이미 노출된 SECOM 홀드아웃의 탐색적 분석. 독립 성능 확증 아님 |
| [#140 KAMP 사출성형](https://github.com/heechan9/fabguard-ai/pull/140) | 후기 2,209건·불량 8건의 시간순 시험 | 불량 7건이 하루에 몰림. 일별 상위 10% 포착은 0/8이며 새 기간 검증 자료가 필요 |
| [#142 SCATIM 사출성형](https://github.com/heechan9/fabguard-ai/pull/142) | 별도 공개 데이터의 중량·치수 품질 회귀 시험 | 불량 여부 이진 분류가 아니므로 SECOM/KAMP의 외부 불량 포착 성능으로 읽지 않음 |

세 PR은 재현 가능한 연구 기록이며 현재 배포 기능이나 현장 성능을 뜻하지 않습니다. 병합 여부와 관계없이 데이터·라벨·시간 경계가 다른 결과를 하나의 성능 수치로 합산하지 않습니다.

</details>

> ### 🔍 엄밀함을 확인하고 싶다면
> - [실험계약](docs/validation/EXPERIMENT_CONTRACT.md) — 분할·전처리·평가 전에 고정한 불변조건
> - [테스트 노출 기록](docs/TEST_EXPOSURE.md) — 홀드아웃 노출과 결과 해석 경계
> - [실패 거버넌스](docs/FAILURE_GOVERNANCE.md) — 실패를 숨기지 않고 기록·판정하는 기준
> - [핵심 연구질문](RESEARCH_QUESTION.md) · [관련 연구](RELATED_WORK.md) · [V2 독립 확인 프로토콜](docs/V2_PROTOCOL.md) · [외부 데이터 자격 심사](docs/EXTERNAL_DATA_QUALIFICATION.md)
> - [1페이지 검증 요약](docs/ONE_PAGE_SUMMARY.md) — 방법론·실패·불확실성·주장 경계를 30초 안에 확인

## 왜 자동 판정이 아닌가요?

익명 변수만으로는 어떤 센서·설비·공정 조건이 불량을 일으켰는지 알 수 없습니다. 따라서 FabGuard는 모델 점수를 **판정**이 아닌 **점검 시작점**으로 사용합니다.

| AI가 제공하는 것 | 엔지니어가 결정하는 것 |
|---|---|
| 생산 건별 위험점수 | 실제 불량 여부 |
| 위험도 기반 검토 순서 | 재검사·설비점검 여부 |
| 우선 확인할 익명 변수 | 변수의 실제 센서·공정 의미 |
| Top-K 점검 범위 | 최종 공정 조치와 기록 |

<a id="global-data-roadmap"></a>

> 국가별 정본 증거와 경로는 [Country-organized evidence catalog](results/README.md)에서 바로 확인할 수 있습니다.

## Global data roadmap

*공개판 기준 국가별 데이터 및 검증 계획*

서로 다른 국가를 단순히 늘리는 것이 아니라, **관측·추정·기준·합성 데이터가 같은 검증 규칙과 감사 기록을 통과하는지** 단계적으로 확인합니다.

| 국가·지역 | 데이터·도구 | 데이터 역할 | 상태 |
|---|---|---|---|
| 🇺🇸 미국 | **UCI SECOM** | 반도체 공정 위험순위 연구의 현재 정본 데이터 | ✅ 완료 |
| 🌐 합성 환경 | **Fledge Sinusoid** | 실시간 수집·REST 연결·중복방지 검증 | ✅ 로컬 실연동 완료 |
| 🇦🇺 호주 | **DKASC** | 태양광 설비의 실제 관측값 | ✅ Alice Springs 2025 E2E 검증 완료 |
| 🇬🇧 영국 | **Sheffield Solar PV_Live** | GB 국가 태양광 발전량 추정값 | ✅ 2025년 17,520개 구간 E2E 검증 완료 |
| 🇪🇺 유럽연합 | **JRC PVGIS** | 기상·일사량 기반 기준·모델값 | ✅ Brussels 2020년 8,784개 구간 E2E 검증 완료 |
| 🇫🇷 프랑스 | **RTE éCO2mix · Enedis · Météo-France** | 수정 이력·배전망 태양광·관측 기상 | 🟡 Enedis 17,568구간·Météo-France 8,784시간 E2E 검증 완료, RTE 연간 17,568구간 E2E 완료·품질 경고 유지 |
| 🇳🇱 네덜란드 | **[TU/e QMS](docs/QMS_SOURCE_LAYOUT.md)** | 선언 채널·누락·초과 필드의 입력 구조 진단 | ✅ 공개 오프라인 진단 및 합성 검증 병합; 물리 계측 검증·운영 모델 적용 아님 |

<a id="tool-roles"></a>

### Tool roles

*도구별 역할*

| 계층 | 도구 | 하는 일 |
|---|---|---|
| 수집 | 🌐 **Fledge** | 실시간 센서 reading을 안전하게 수집 |
| 품질 진단 | 🇺🇸 **Solar Data Tools** | 결측·시간 이상·설비 시계열 품질을 분석 |
| 데이터 계약 | 🌐 **Frictionless Data** | 출처별 형식·단위·필수 필드와 스키마를 검증 |
| 의사결정·감사 | 🇰🇷 **FabGuard AI** | 우선점검 결과와 출처·버전·해시·판단 경계를 기록 |
| 최종 판단 | 👷 **현장 엔지니어** | 실제 설비·공정 맥락을 확인하고 조치를 결정 |

> **현재 검증 범위:** Fledge Sinusoid와 Solar Data Tools 기반 호주 DKASC, 영국 PV_Live, EU JRC PVGIS, 프랑스 Enedis의 계약·E2E 검증을 완료했습니다. Météo-France는 별도의 관측 기상 맥락으로 검증했으며 SDT 전력 입력으로 사용하지 않습니다. 프랑스 RTE éCO2mix도 2024년 366일 수집·연간 SDT E2E를 완료했습니다(17,568구간, 결측 전력 2개·consolidated 2개·수집 및 SDT 품질 경고 유지). 위 표는 공개판의 검증 범위를 설명하며, 아래 후보는 이 공개 데이터 연계 계획의 후보입니다. 후보 등록은 연결 완료나 구현 약속을 뜻하지 않으며 출처·접근성·라이선스·스키마·단위·시간대·독립적 연구가치를 다시 심사합니다.

<details>
<summary><strong>현재 범위 밖의 국가별 후속 후보 보기</strong></summary>

| 국가 | 우선 검토 후보군 | 독립적 검토 목적 | 현재 판정 |
|---|---|---|---|
| 🇫🇷 프랑스 | **RTE éCO2mix · Enedis Open Data · Météo-France** | 값의 수정 이력, 배전·기상 맥락을 분리해 감사 | Enedis·Météo-France E2E 완료; RTE 연간 E2E 완료·결측 2개/통합 상태 2개·품질 경고 유지 |
| 🇩🇪 독일 | **SMARD · 전력/산업 · 공개 로봇 운영 데이터 후보군** | 계통 투명성과 제조·로봇 운영 비교 | 로봇 데이터 원출처·신호·라이선스 확인 전 조사 후보 |
| 🇪🇸 스페인 | **REE/ESIOS · 자가소비 통계 후보군** | 고태양광 계통운영과 분산형 자가소비 비교 | 시계열 해상도·라이선스 확인 전 조사 후보 |
| 🇮🇹 이탈리아 | **Terna · GSE 공개 통계/설비 후보군** | 발전·설비 등록·지역 차이를 연결 가능한지 검토 | 원자료 접근성과 재배포 조건 확인 전 조사 후보 |
| 🇨🇦 캐나다 | **NRCan/CanmetENERGY · 적설 환경 PV 후보군** | 저온·적설 조건의 품질 경계 스트레스 테스트 | 실제 시계열과 라이선스 확인 전 조사 후보 |
| 🇫🇮 핀란드 | **FMI Open Data** | 고위도·적설·저일사 환경의 기상 결합 검증 | 데이터 열·PV 관측 결합 가능성 확인 필요 |
| 🇰🇷 한국 | **공공 제조·전력·태양광 데이터 후보군** | FabGuard의 국내 제조 맥락과 전력 데이터 역할 탐색 | 공개성·현장성·비식별 조건 확인 전 조사 후보 |
| 🇹🇼 대만 | **WM-811K · 전력/태양광 · 로봇 연구 후보군** | 웨이퍼맵·전력·로봇 중 공개 검증 가능한 축 선별 | 원출처·이용 조건 확인 전 보류 후보 |

후보는 국가 수를 늘리기 위한 목록이 아닙니다. 각 데이터는 기존 `observed / estimated / reference / synthetic` 역할과 겹치지 않는 연구질문이 있고, 원 출처·조회일·라이선스·단위·시간대·SHA-256을 기록할 수 있을 때만 구현 단계로 승격합니다. 로봇·웨이퍼맵 데이터는 PV 시계열이나 SECOM V1과 동일 모델로 합치지 않고 별도 계약으로 다룹니다.

</details>

### 로봇 기능 방향 (검토 중)

산업용 로봇의 상태 기록을 사람이 점검할 순서로 정리하는 기능은 **FabGuard 안의 별도 도메인 모듈**로 검토합니다. IMAD-DS 원본을 이용한 로봇 암 오프라인 벤치마크와 데이터 입력 검사는 구현했지만, 낮은 target 성능 때문에 운영 사용 근거는 없습니다. 수집·데이터 출처 감사·검토 이력·사람의 최종 판단이라는 공통 흐름을 재사용하되, 로봇별 신호·고장/정비 라벨·시간 및 설비 단위 분할·평가 지표는 별도 계약으로 정의해야 합니다. SECOM 모델 점수를 로봇에 적용하지 않습니다. 공개 실험실 UR3 기록의 웹 탐색·재생은 #190으로 통합했지만, 실제 장비 연동·동작 명령·안전 제어는 구현 범위에 포함하지 않습니다.

## 핵심 근거

| 항목 | 결과 | 뜻 |
|---|---:|---|
| 후기 시간구간 | 392건, 불량 24건 | 과거 데이터로 학습하고 이후 구간에서 평가 |
| 상위 10% 점검 | 40건 중 불량 5건 | 전체 불량의 20.8% 포착 |
| 무작위 대비 밀도 | 2.04배 | 같은 수를 무작위로 볼 때보다 높은 포착 밀도 |
| Test PR-AUC | 0.0935 | 낮고 불확실한 순위 성능 |
| Walk-forward PR-AUC | 0.054–0.280 | 시간구간에 따라 성능 변동이 큼 |
| 0.5 임계값 Fail recall | 0 | 자동 Fail/Pass 판정 용도로 사용할 수 없음 |

결론은 단순합니다. **강한 자동 판정기는 만들지 못했지만, 제한된 점검 예산에서 먼저 볼 기록을 정하는 약한 순위 신호를 확인했습니다.** 자세한 수치와 한계는 [정본 결과](results/v1/RESULTS_SUMMARY.md)에서 확인할 수 있습니다.

## 상세 검증 결과

### Phase 1 고급 검증 결과

동일한 후기 홀드아웃을 유지한 추가 검증의 **잠정 결과**입니다. 비용 단위는 실제 원화가 아니라 운영 시나리오 비교용 가정입니다.

| 검증 항목 | 결과 | 해석 경계 |
|---|---:|---|
| Brier score | 0.0654 → 0.0599 | 학습기간 말단 보정 구간에서 확률오차 개선 |
| Expected calibration error | 0.0922 → 0.0401 | 10개 구간 중 실제 표본이 존재한 구간은 4개 |
| 상위 10% 불량 포착률 | 평균 20.1%, 95% CI 6.2–36.8% | bootstrap 2,000회, 불확실성 큼 |
| 상위 20% 시나리오 비용 | 399 | 무점검 480 대비 81 감소; 점검 1·미탐 20 가정 |
| Walk-forward PR-AUC | 0.054–0.280 | 시간구간별 변동이 커 지속 모니터링 필요 |
| RF vs Logistic paired 비교 | 학습 CV에서 RF 5/5 repeat 우세, 평균 AP 차이 +0.0382, exact p=0.0625 | 학습 CV 비교이며 후기 RF 우위 근거 아님; 5% 유의성 미확인 |

희소 불량 구간에서는 최소 클래스 표본이 5-fold보다 적다는 경고가 발생했습니다. 실행 실패는 아니지만, 이 결과를 확정 성능이나 현장 효과로 해석하지 않는 근거입니다.

## 현재 구현 범위

### 구현 완료

- UCI SECOM 데이터 감사와 데이터셋 카드
- 결측치 처리·상수 제거 등 누출 방지 학습 파이프라인
- Dummy·L1 Logistic Regression·Random Forest 비교
- 반복 교차검증과 후기 시간구간 홀드아웃 평가
- PR-AUC·Fail Recall·Top-K 포착률·Lift 산출
- 생산 건별 우선점검 목록과 정적 웹 데모
- 실험계약·결과 파일·재현 절차 문서화
- 고정 Train-CV 선정 결과를 재검증해 Train에만 적합하는 잠금 모델 번들 exporter
- 사전 승인·SHA-256에 결합된 독립 데이터에 재학습 없이 점수를 내는 잠금 평가 runner
- Fledge의 읽기 전용 asset REST API에서 데이터를 가져와 오류격리·중복방지·드리프트 경계로 전달하는 연결기
- WSL2의 실제 Fledge v3.1.0에서 Sinusoid 수집·인증 REST pull·재시작 복구·중복격리를 로컬 검증
- SMT 웹 실행을 LOT·Unit·장비·Run·Recipe·규격 버전이 있는 합성 Fledge 이벤트로 내보내고, Frozen SPC 우선검토 큐와 사람의 판정·보류 감사 로그로 연결하는 오프라인 슬라이스([계약과 재현](docs/MANUFACTURING_REVIEW_SLICE.md))
- Frictionless Data v5.19.0 fail-closed 계약과 Solar Data Tools v2.1.5 합성 PV 11,520행 실행 검증
- 호주 DKASC Alice Springs 2025 관측값을 재현 가능한 정규화기로 105,120개 5분 슬롯으로 변환하고 Frictionless→SDT E2E 검증 완료([보고서](results/dkasc-alice-springs-2025/report.json) · [정규화 감사](results/dkasc-alice-springs-2025/normalization_audit.json))
- 영국 Sheffield Solar PV_Live 2025 국가 추정값 17,520개 30분 구간을 수집하고 Frictionless→SDT E2E 검증 완료([보고서](results/pvlive-gb-national-2025/report.json) · [수집 감사](results/pvlive-gb-national-2025/fetch_audit.json))
- EU JRC PVGIS Brussels 2020 기준값 8,784개 시간 구간을 공식 API에서 수집하고 Frictionless→SDT E2E 검증 완료([보고서](results/pvgis-brussels-2020/report.json) · [수집 감사](results/pvgis-brussels-2020/fetch_audit.json))
- 프랑스 Enedis 2024 국가 태양광 추정값 17,568개 30분 구간을 수집하고 Frictionless→SDT E2E 검증 완료([보고서](results/enedis-france-national-solar-2024/report.json) · [수집 감사](results/enedis-france-national-solar-2024/fetch_audit.json))
- 프랑스 RTE éCO2mix의 통합·확정 수정상태, MW 단위, CET/CEST→UTC 변환과 30분 연속성을 검사하는 fail-closed 사전계약 및 오프라인 테스트 구현; 실 API 연간 E2E 완료(17,568구간), 결측 2개·consolidated 2개와 수집/SDT 품질 경고 유지

- [QMS 입력 구조 읽기 전용 진단](docs/QMS_SOURCE_LAYOUT.md): 선언 채널·누락·초과 필드를 구분하는 별도 오프라인 도구 및 합성 검증. 실제 웨이퍼 계측값·예측·운영 입력 승인과 별개.

### 아직 구현하거나 검증하지 않음

- 실제 MES·FDC·APC·SPC 시스템 연동
- 실제 현장 센서 수집과 생산 제어
- 익명 변수의 실제 공정·센서 매핑
- 현장 수율 개선·비용 절감·고장 예방 효과
- 독립 공장 데이터에서의 모델 성능 및 다중 현장 검증(스키마·출처 검증 어댑터만 구현됨)

## 검증과 주장 경계

- 모델 선택은 학습 데이터의 5×5 반복 층화 교차검증에서 수행했습니다.
- 마지막 25% 시간구간은 별도 홀드아웃으로 보존했습니다.
- 데이터 의존 전처리는 학습 폴드 안에서만 적합했습니다.
- 개발 중 홀드아웃이 먼저 노출된 이력은 [TEST_EXPOSURE.md](docs/TEST_EXPOSURE.md)에 공개했습니다.
- 현장 효과는 단순 전후 비교로 주장하지 않고, 무작위·단계적 도입 또는 조건에 맞는 준실험 설계를 검토합니다.

자세한 실험 조건은 [실험계약](docs/validation/EXPERIMENT_CONTRACT.md), 현장 검증 계획은 [인과효과 검증 계획](docs/CAUSAL_FIELD_VALIDATION.md)에서 확인할 수 있습니다.

<details>
<summary><strong>Open engineering & collaboration</strong> — 재현·검토·기여 경로 보기</summary>

FabGuard is a reviewable industrial-AI prototype rather than a black-box demo. Engineers can inspect the data boundary, reproduce the experiment, challenge the metrics, and propose improvements without private fab data.

| Engineering signal | Where to review it |
|---|---|
| Leakage-aware preprocessing and temporal holdout | [Experiment contract](docs/validation/EXPERIMENT_CONTRACT.md) |
| Reproducible commands, artifacts, and raw-data hashes | [Reproducibility guide](docs/validation/REPRODUCIBILITY.md) |
| Cost-aware Top-K review, uncertainty, drift, and walk-forward checks | [Phase 1 validation](docs/PHASE1_ADVANCED_VALIDATION.md) |
| Boundary between prototype evidence and factory claims | [Dataset card](docs/validation/DATASET_CARD.md) · [field validation plan](docs/CAUSAL_FIELD_VALIDATION.md) |
| Staged path to external industrial open source | [Roadmap](docs/project/ROADMAP.md) |
| Frozen Train-only model artifact and trust boundary | [Locked model export](docs/LOCKED_MODEL_EXPORT.md) |

Focused issues and reviewable pull requests are welcome, especially for validation design, data-contract tests, drift diagnostics, calibration, documentation, and contract-preserving adapters.

**Start here:** [English collaboration demo](https://fabguard-ai.vercel.app/collaborate/) · [Contribution and review guide](CONTRIBUTING.md#start-here-english). Try three synthetic cases in the browser or replay them from the repository. No login, uploads, model inference, or partner data.

</details>

## 빠른 시작

```bash
git clone https://github.com/heechan9/fabguard-ai.git
cd fabguard-ai

# 테스트
PYTHONPATH=src python -m unittest discover -s tests -v

# 정적 웹 데모
python -m http.server 8000 -d web
```

브라우저에서 `http://localhost:8000`을 열면 됩니다.

전체 실험은 **새 학습·평가 실행**이므로 저장 결과 조회나 위 단위검사와 다릅니다. 실행을 의도한 경우에만 공식 [UCI SECOM ZIP](https://archive.ics.uci.edu/static/public/179/secom.zip)을 `data/raw/`에 풉니다. **정본 `results/v1/`과 배포 입력 `web/data/`에 재실행 출력을 쓰지 마세요.** 아래는 새 폴더 생성에 성공해야만 진행하며, 폴더가 이미 있으면 다른 새 경로를 사용합니다.

정본 [manifest](results/v1/manifest.json)의 환경은 Python 3.12.13 · NumPy 2.3.5 · pandas 2.2.3 · scikit-learn 1.8.0입니다. 저장소의 Python 호환 범위와 실제 정본 실행 환경을 구분하고, 비교 전 코드 SHA·입력 해시·환경·seed·비교 조건을 기록하세요. 다른 환경의 동일 결과를 보장하지 않습니다.

```bash
mkdir results/local_reproduction && \
PYTHONPATH=src python -m fabguard.data --data-dir data/raw --output-dir results/local_reproduction && \
PYTHONPATH=src python -m fabguard.experiment --data-dir data/raw --output-dir results/local_reproduction && \
PYTHONPATH=src python -m fabguard.reporting --data-dir data/raw --result-dir results/local_reproduction --web-data-dir results/local_reproduction/web-data
```

위 reporting 명령은 기존 `results/phase1` 요약도 파생 웹 출력에 복사할 수 있으며, Phase 1 실험 자체를 새로 실행하지 않습니다.

재실행 결과가 실제로 생성된 뒤에는 [읽기 전용 저장표 비교](docs/SAVED_PRIORITY_COMPARISON.md)를 사용할 수 있습니다. 아래 `--score-atol 0 --top-k 40`은 결과를 보기 전에 고정하는 비교 조건의 예이며, 차이를 보고 허용오차를 완화하지 않습니다.

```bash
python verification/compare_priority_runs.py \
  --reference results/v1/priority_table.csv \
  --actual results/local_reproduction/priority_table.csv \
  --score-atol 0 --top-k 40
```

`MATCH/0`은 선언한 조건에서 두 저장표가 일치한다는 뜻이며 독립 재실행·모델 정확도·현장 성능 검증이 아닙니다. 이 README 갱신에서는 위 학습·평가를 실행하지 않았습니다.

## 저장소 구성

| 경로 | 역할 |
|---|---|
| `src/fabguard/` | 데이터 처리·학습·평가·보고 코드 |
| [web/](web/README.md) | 정적 웹 데모의 화면별 코드·데이터·검증 안내 |
| `results/v1/` | 정본 실험 결과와 우선점검 목록 |
| `tests/` | 데이터 계약과 파이프라인 검증 |
| [docs/](docs/README.md) | 목적별 문서 지도와 권장 읽기 순서 |
| `evals/` | 완료 기준과 평가 사례 |

## 문서 안내

전체 문서는 [문서 지도](docs/README.md)에서 목적별로 찾을 수 있습니다. 첫 방문에는 아래 순서로 확인하세요.

| 확인할 내용 | 문서 |
|---|---|
| 결과와 평가 한계 | [정본 결과](results/v1/RESULTS_SUMMARY.md) · [홀드아웃 노출 기록](docs/TEST_EXPOSURE.md) |
| 데이터와 평가 기준 | [데이터셋 카드](docs/validation/DATASET_CARD.md) · [실험계약](docs/validation/EXPERIMENT_CONTRACT.md) |
| 직접 재현하기 | [재현 가이드](docs/validation/REPRODUCIBILITY.md) · [웹 코드 안내](web/README.md) |
| 앞으로의 계획 | [현재 로드맵](docs/project/ROADMAP.md) · [초기 14일 계획](docs/project/PLAN.md) |
| 작업 참여와 기여 구분 | [작업 참여 안내](CONTRIBUTING.md) · [기여 기록](docs/governance/CONTRIBUTIONS.md) · [AI 사용 기록](docs/governance/AI_USAGE.md) |
| 변경 이력 | [Changelog](CHANGELOG.md) |

## 기술 구성

- **Language:** Python 3.11
- **ML:** scikit-learn Pipeline, Logistic Regression, Random Forest
- **Evaluation:** Repeated Stratified CV, temporal holdout, PR-AUC, Top-K capture
- **Web:** HTML, CSS, JavaScript, Vercel static deployment
- **Data:** UCI SECOM, 1,567 production runs, 590 anonymous measurements
- **Integration:** Fledge v3.1.0, Frictionless Data v5.19.0, Solar Data Tools v2.1.5, WSL2

## 현재 한계

- main의 SECOM 성능 결과는 공개 데이터 한 개에서 얻은 오프라인 실험값입니다. 위 Draft PR의 다른 데이터 실험도 독립 제조 현장 성능 확증으로 합산할 수 없습니다.
- 클래스 불균형과 시간 변화 때문에 후기 검증구간 성능이 낮아졌습니다.
- 익명 변수는 불량 원인이 아니라 점검 후보입니다.
- Top-K 결과는 점검 우선순위 가능성을 보여줄 뿐 실제 공장 KPI 개선을 증명하지 않습니다.
- 독립 데이터 재검증과 실제 작업 기록을 포함한 현장 시험이 필요합니다.

---

<div align="center">

**AI는 점검 순서를 제안하고, 최종 판단은 엔지니어가 합니다.**

</div>

### 동일 조건 성능 비교와 검증 한계

[비교 성적표](docs/review/PERFORMANCE_EVIDENCE_20260925.md): V1 후기 AP는 Logistic 0.094692, RF 0.093477입니다. RF가 후기 평가에서 우수하다고 결론내리지 않습니다. RF 상위 40건은 불량 24건 중 5건을 포착하고 임계값 0.5 재현율은 0입니다. Phase1은 축소 학습·별도 보정 결과로 구분합니다. 후속 SECOM 실험은 노출된 홀드아웃의 탐색적 평가이며 독립 검증이 아닙니다.

