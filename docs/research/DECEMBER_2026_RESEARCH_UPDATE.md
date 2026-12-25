# FabGuard AI — 2026-12-24~25 연구 검증 업데이트

[프로젝트 README](../../README.md) · [문서 지도](../README.md) · [기존 공개 검토 흐름](../MANUFACTURING_REVIEW_SLICE.md)

**2026-12-25 KST 기준.** 공개 Git에 새 연구의 방향과 검증 결과를 요약합니다. 공개 웹의 실제 동작, 별도 오프라인 연구와 합성 검증, 후속 가설을 구분합니다. 원본 교육 자료, 개인·기업·장비 데이터, 비공개 연구 구현과 결과 원장, 내부 주소 및 모델은 게시하지 않습니다. 이 문서는 공개 데이터 및 독자 제작 합성 실험의 집계와 한계만 기록하며, 비공개 연구의 실행 파일을 공개한 것으로 해석하면 안 됩니다. 외부 저자·기관과의 공동개발 또는 원본 논문 재현을 뜻하지 않습니다.

## 한눈에 보기

| 연구 축 | 확인한 내용 | 공개 상태 / 다음 검증 |
|---|---|---|
| 검사 결과 지연·데이터 품질 | 검사 결과 지연·누락 비교, CiP-DMD 공개 가공 데이터 오프라인 재현, 결과 PNG의 데이터 출처·한영 표시 | [공개 합성 실습 #298](https://github.com/heechan9/fabguard-ai/pull/298) 이미 연결. 실제 가공 연구는 별도, 운영 모델 변경 없음 |
| 제조 품질 분석·웹 자료 수집 | 공개 NIST 참고문헌의 제한 수집, 표·주제 추출, 오프라인 한영 검색 및 계산 예제 대조. 계획·관측 원장 대조, 보고서와 내보내기 검토 | 별도 오프라인 연구 검증; 공개 도구 출시 또는 NIST 인증 아님. 라이브 수집 및 사용자 Windows 실사용은 별도 확인 |
| 식각 신호·가상계측 | LAM 9600 상대 행 구간 통계, PVD 분포 보정·공간 편차 비교 | 공개 데이터 후속 분석의 수치 요약. LAM 탐색적 효과, PVD 미채택 |
| 계측·패키징·정밀도 | TFT·프로브 단위/방향/상태, AFM·워피지 결측·범위, 저정밀 순위·동점·재검사량 등 개별 합성·오프라인 연구 통합 검증 | 교육 원본·측정값 미공개; 기존 [계측 체크리스트](../measurement-evidence-validation.md)와 [공개 합성 연구실](https://fabguard-ai.vercel.app/research-hub/index.html)과 구별 |
| 재현성·라벨 도착 | 입력·출력·실행 모드 연결, 라벨 도착의 보류 및 결과 수신 경계, 비교 대상 불변 검증 | 별도 연구 검증 완료; 공개 운영 모델이나 평가 기준 변경 없음 |
| 설비·발행·복구 | 수신 시각/충돌/재전송, 보고서 묶음·원장·복구 상태의 일치 검사 | [공개 역순 신호 처리 #286](https://github.com/heechan9/fabguard-ai/pull/286), [공개 복구 예제 #288](https://github.com/heechan9/fabguard-ai/pull/288) 이미 존재. 추가 연구 검증은 비공개 유지 |
| 계측 증거·반복성 | 위치·조건 누락과 단위, 반복 관측의 이상치/보류/표시용 보간 분리. 새 신호와 보류 구분 | 독립 합성 연구 수행; 실제 계측·생산 효과 및 새 운영 코드 반영 아님 |
| LOT 계보·제조 검토 | 분할·합류 LOT 연결, 동일 수량 원장 대조, 알람 정확/부정확 민감도 | 합성 연구 검증 및 새 [공개 소형 계산 예제](../../tests/test_public_lot_genealogy_example.py); 현장 MES·담당자 승인·출하 조치 미연동 |
| 현장 파일럿 설계 | 동일 검사량·동일 관측 마감·선정과 별도 정답 확인·기술자 검토 시간으로 비교 조건 강화 | [기존 파일럿](../MINIMUM_PILOT.md)과 연결되는 설계 연구; 실제 시범 의뢰·생산 승인 없음 |

### 1. 공개 가공 자료 — InterQ / CiP-DMD

[CiP-DMD 공개 가공 데이터](https://zenodo.org/records/8420132)를 사용해 공정·검사·제품 기록을 연결하고 검사 결과 지연에 따른 우선순위를 비교했습니다. 데이터의 연구 맥락은 [EU InterQ](https://cordis.europa.eu/project/id/958357/reporting)입니다. 가공 후 검사 우선순위 연구이며 반도체 웨이퍼 불량 모델과 데이터는 별개입니다. 원래 연구 데이터의 가공 기록에서 ID 중복, 검사 연결 충돌 및 누락을 제외한 **839개 부품, 불합격 238개**로 비교했습니다. 검사 항목 네 가지 중 하나라도 불합격인 기록을 양성으로 정의했습니다.

| 비교 조건 | 검사 수 | 같은 일자 무작위 기대 | 설비 신호 | 설비 신호 + 선행 무게 |
|---|---:|---:|---:|---:|
| 2022년 학습 고정, 2023년 평가 | 38 | 12.65 | 12 | 10 |
| 31일, 결과 도착 2일 지연 가정 | 85 | 22.50 | 29 | 25 |
| 같은 31일, 7일 지연 | 85 | 22.50 | 26 | 23 |
| 같은 31일, 14일 지연 | 85 | 22.50 | 22 | 24 |

실제 검사 결과 수신 시각은 확인되지 않아 날짜를 기준으로 지연 시나리오를 구성했습니다. 초기 학습이 부족한 날에는 공통 추첨을 썼고, 평가 구간이 겹치므로 행을 합산하지 않습니다. 2023년 평가에서 우위가 확인되지 않았으므로 추가 무게나 대체 정책을 운영 기본값으로 채택하지 않습니다. 별도 Linux 원본 재현과 결과 파일 일치 확인 이후 한영 PNG 생성 및 데이터셋 출처 표기를 검증했습니다. Windows 호스팅 CI의 합성·집계 검사는 사용자 PC의 원본 전체 재학습과 다릅니다.

공개 Git에는 [별도의 가상 지연·누락 실습](INSPECTION_FEEDBACK.md)이 이미 있으며 위 가공 자료를 포함하지 않습니다. 연구 ZIP·부품별 행·학습 코드·비공개 실행 결과는 이 저장소에 없습니다.

### 2. 식각과 PVD — 같은 예산으로 비교하기

[LAM 9600 공개 센서 데이터](https://www.eigenvector.com/data/Etch/index.html)에서 센서 기록의 전체 요약과 상대 행 구간 통계를 독립적인 비-Transformer 방법으로 오프라인 비교했습니다. 기존에 탐색한 데이터의 재분석입니다.

기존 [공개 LAM 보고서 실험 B](https://github.com/heechan9/fabguard-ai/blob/cc3a5cd2569d49087b3c03d5b6b9ae9d25a21d46/docs/research/LAM9600_OFFLINE_BENCHMARK.md)는 장비 단독 129장 중 앞 20회가 모두 4단계이고 시간값이 증가하는 기록을 사용했습니다. 평가 차수 31·33의 84장(41+43), 의도적 이상 11장(5+6), 10건 검사에서 전체 중앙값 4 → 앞 20회 중앙값 6을 포착했습니다. 이번 구간통계 연구는 장비–OES ID·정답 일치 126쌍에서 시작해 길이 3인 정상 기록 한 장을 공통 보류(125장)하고, 평가 차수 31·33의 83장(42+41)·이상 12장(6+6)을 사용했습니다. OES 신호 자체는 점수에 넣지 않았습니다. 기존 초기 관측 필터와 달리 전체 기록의 상대 행 구간 통계를 비교하므로, 두 수치는 동일 코호트의 재평가나 정답 변경이 아닙니다. 기존 4→6 기록은 그대로 유지합니다.

| 조건 | 분모 / 동일 검사량 | 포착한 의도적 이상 |
|---|---|---:|
| 전체 중앙값 | 83개 웨이퍼, 이상 12개, 10건 | 5 |
| 전체 구간 통계 6개 | 동일 | 6 |
| 상대 행번호 4개 구간 통계 | 동일 | 7 |

전체 구간 통계 대비 +1이고 중앙값 대비 +2입니다. 짝지은 포착 결과는 탐색적(p=0.50)입니다. 시간값이 단계 경계에서 리셋되어 행 순서 기준으로 구간을 구성했습니다. 전체 공정 이후 센서 기록이므로 조기 경보가 아닙니다. 장비 실험 번호는 달력 시간 순서를 인증하지 않습니다. 의도적으로 넣은 이상을 양산 불량이나 수율로 바꾸어 해석하지 않습니다.

별도 [Infineon AlCu PVD v2 공개 연구 자료](https://doi.org/10.5281/zenodo.23442538)에서 2025년 평가 500개 웨이퍼/274개 LOT, 양성 라벨 37개, 50건 검사 기준으로 평균만 2건, 이전 자료를 이용한 분포 정렬 1건, 예측 공간편차 추가 2건을 포착했습니다. 해당 변형은 채택하지 않았습니다. PVD와 LAM의 분모·목표·판정은 서로 다릅니다. 모델 교체나 독립 신규 LOT 성능 검증은 모두 아직 아닙니다.

### 3. 계측 신뢰성과 실험 자료

측정 위치·조건과 오류 표시의 관계, 그리고 반복 관측·보류·보간을 구분하는 규칙을 각각 독립적인 합성 비교로 검토했습니다. 외부 구현이나 장비 자료를 사용하지 않았습니다.

- **공간 계측 증거:** 480개 기록의 독립 검산과 입력 검증. 증거 부족·이상 조건 360개 중 단순 평균이 잘못 OK로 표시한 280개는 증거 게이트에서 새 검토 신호 40개와 새 HOLD 240개로 나뉘었습니다. 신호는 실제 물리 결함 검출이 아니고 HOLD도 양성 포착에 합산하지 않습니다. 미측정 위치의 이상 40개는 검출하지 못했습니다. 기존 공개 Bosch 식각 자료의 공간 오차 비교도 우위가 없어 후보를 채택하지 않았습니다.
- **반복 계측 신뢰도:** 43,200행 대조와 별도 Huber 강건 추정 계산 검산. 단발 오염 전체의 오차는 개선됐지만 다수 오염에선 악화했습니다. 저장 결과를 동일 보류 위치(2,524개)와 양쪽 모두 채택한 5,876개로 나누어 보니, 공통 채택 집합의 MAE는 평균 0.04249054 → Huber 0.04254026으로 개선되지 않았습니다. 단발 개선은 보류된 측정에서 발생했습니다. 보간은 표시용으로만 분리하고 점수에는 넣지 않습니다.
- 광학 조건·취득 기록 검토는 가상 취득 조건의 탐색으로 제한했습니다. 실제 보정값·장비 상태·원자료의 진위·현장 정확도를 확인한 것은 아닙니다.
- 학교 계측·패키징 교육 자료는 내부에서 원본 재현-단위/조건 감사-결측 보류를 별도로 검토했습니다. 전류 단위가 명시되지 않은 입력은 환산·성능 보고하지 않습니다. 교육 자료의 원본·개별 측정값·수치 집계는 공개하지 않습니다.

새 계측 연구와 강건 추정 변형은 운영 기본값으로 채택하지 않습니다. 새 [공개 소형 계측 예제](../../tests/test_public_metrology_reference_examples.py)는 세 연구 주제의 원리만 별도 가상값으로 보여 줍니다: 전체 평균이 국소 신호를 가리는 반례 및 측정 누락 보류, 단발·다수 오염의 Huber 위치 추정 차이 및 동일 원장 대조, 평균·중앙값이 같은 기록의 순서별 구간 통계 차이입니다. 새 실제 계측값이나 별도 대규모 연구의 재현 코드는 아닙니다.

### 4. LOT 계보 — 완전성과 알람 품질

제조 LOT 분할·합류 관계와 검토 이력을 독립 합성 데이터로 검증했습니다. 외부 기업 소스나 DB를 사용하지 않았습니다. 기존 공개 [제조 이벤트 → 사람 검토](../MANUFACTURING_REVIEW_SLICE.md)는 한 공정 스트림을 다루고, 이번 별도 연구는 LOT 분할·합류를 다룹니다.

100개 합성 배치(배치당 12개의 완제품 LOT, 각각 다른 배치 키), 4개씩 검사하는 테스트에서 533개의 정의된 노출 LOT 중 무작위 점수 178개, 계보 우선 400개를 포착했습니다(검사 예산 400개씩, 가능한 최대 400개, 잘못된 알람이 없다는 생성 조건). 계보와 노출 정답이 같은 도달 규칙으로 정의되어 있으므로 이는 검출 모델 성능이 아니라 그래프 추적의 통제 예제입니다.

다른 100개 합성 시드에 동일한 알람 오류 조건들을 적용한 민감도는 다음과 같습니다. 각 조건은 동일한 529개 숨은 노출과 검사량 400을 공유합니다. 무작위 점수는 169개, 배치별 가능한 최대의 합은 399개였습니다.

| 알려진 알람 조건 | 계보 우선 포착 |
|---|---:|
| 정상 알람 3개 | 399 |
| 정상 알람 1개 누락 | 380 |
| 정상 알람 1개를 다른 알람으로 대체 | 300 |
| 정상 알람 3개 모두 다른 알람으로 대체 | 119 |

잘못된 근거로는 추적 우선순위가 비교 기준보다 나빠질 수 있습니다. 그래프 수량이 맞아도 균형 잡힌 LOT 묶음 전체가 사라질 수 있어 독립 원장과 비교해야 합니다. 참조 해시가 같다고 원천의 진위나 정답의 정확성이 증명되지는 않습니다.

이 표는 별도 오프라인 연구의 합성 집계이며, 이 공개 저장소에서 전체 실험을 재실행하는 코드를 제공하는 것이 아닙니다. 이번 공개 [소형 계산 예제](../../tests/test_public_lot_genealogy_example.py)는 완전히 다른 4개 완제품 LOT로 같은 개념을 독립적·결정적으로 보여 줍니다. 현장 MES, 역할 인증, 재검사 조치, 자동 출하와 제품 성능은 미검증입니다.

### 5. 품질 분석·입력 출처, 시점·복구 연구

- [NIST/SEMATECH 통계 핸드북](https://www.itl.nist.gov/div898/handbook/) 공개 자료로 주제 검색·예제 계산 대조를 별도 오프라인 품질 연구에서 진행했습니다. 저장된 자료 기반 추출과 실제 네트워크 수집을 구분합니다. 비공개 품질 분석기 및 사용자 입력을 공개 웹으로 옮기지 않았습니다. 공정능력·측정 반복성은 조건과 가정을 만족하는 경우에만 해석하며, 규격 이탈과 관리도 신호를 합산하지 않습니다.
- 파일·모델 실행 검증은 오래된 성공 출력 재사용, 입력 변경, 결과 묶음 복구, 지연 라벨과 동일 검사량 문제를 분리했습니다. 별도 연구에서 고정 원본을 Linux로 재실행하고 Windows/Linux 계약 테스트를 확인했습니다. Windows 전체 원본 실행·전원 장애 내구성·출처 인증 또는 자동 모델 활성화는 확인하지 않았습니다. 공개 예제는 [검사·복구 사례](INSPECTION_AND_RECOVERY_EXAMPLES.md)를 우선합니다.
- 데이터 순서·원장·재처리는 외부 소스나 고객 데이터 없이 별도 연구와 기존 공개 복구 예제로 검토했습니다. 모델 성능을 바꾸지 않았습니다.
- 파일럿 비교는 기존 절차와 검사량, 관측 마감, 선택과 독립적인 정답 확인, 엔지니어 소요 시간, 미확정 결과의 보류를 고정한 설계입니다. 실제 참가 기관이나 결과가 확보되었다는 뜻이 아닙니다.

### 6. 고정 검사량과 무작위 감사 표본 — 별도 탐색 연구

공개 [UCI SECOM](https://archive.ics.uci.edu/dataset/179/secom)의 기존 노출 평가 392건(불합격 24건)과 [고정 V1 점수](../../results/v1/priority_table.csv)를 사용했습니다. 시간순 98건씩 네 묶음에서 각각 10건을 검사해 총 40건으로 고정했습니다. 동일 시간값을 공유한 모든 기록은 고정 ID 순으로 정렬했습니다. 2·3번째 묶음의 경계에 걸친 동일 시간값 두 기록을 같은 묶음에 포함하는 별도 민감도에서 98/99/97/98 묶음으로 조정했습니다. 실제 LOT나 실시간 관측 도착 시각은 확인하지 못했습니다.

| 묶음마다 구성 | 총 검사량 | 기대 불합격 포착 |
|---|---:|---:|
| 위험순위 10 | 40 | 5.000 |
| 위험순위 8 + 나머지에서 무작위 2 | 40 | 5.422 |
| 위험순위 6 + 나머지에서 무작위 4 (민감도) | 40 | 5.826 |
| 무작위 10 | 40 | 2.449 |

이 기록에서는 상위 6~10까지 같은 불합격 5개를 포함하므로 8+2의 기대 증가가 나타났지만, 다른 모집단의 실제 검사 성능 우위는 아닙니다. 8+2에서 5건과 동률인 확률 64.21%, 더 포착할 확률 35.79%는 이 고정 평가 자료의 표본추출 확률입니다. 가중치 합계의 기대값 24, 표준편차 27.87로 전체 불합격 추정의 불확실성이 큽니다. 5,000회 재표집은 독립 생산 데이터가 아닙니다. 시간값 동률을 묶음 안에 유지한 비교에서 8+2 기대 포착 5.421로 결론은 동일합니다.

**순위 구간 후속 확인:** 네 묶음을 합쳐 각 묶음의 1~6위에서 5/24건, 7~10위에서 0/16건, 11~98위에서 19/352건이 불합격이었습니다(각 분모는 해당 순위 구간의 기록 수). 7~10위에서 불합격이 없었던 사실이 이 고정 자료에서 감사 표본이 우연히 포착량을 늘릴 수 있었던 이유입니다. 구간별 빈도는 관측 기술통계이며 독립 표본의 검정이나 새 데이터의 순위 성능 증명이 아닙니다.

라벨이 0/1/3개 묶음 뒤 도착한다고 가정해 마감 기준 선택된 라벨이 완결된 묶음의 **모집단 범위** 392/294/98건을 구분했습니다. 이는 실제 도착 라벨 수가 아닙니다. 지연·누락·중복·미선정 결과를 정상으로 처리하지 않고, 무작위 추출 확률이 0인 모집단 항목이 있는 위험순위 전용 정책에서는 전체 합계를 추정하지 않습니다. 실제 미응답이 결과에 의존하면 편향이 남을 수 있습니다.

**결과 의존 지연의 독립 합성 반례:** 5개 가상 기록 중 2개가 불합격이고, 2개를 균일 무작위 검사할 때 불합격 결과만 늦게 도착한다고 가정했습니다. 가능한 10개 표본을 전수 열거하면 초기 마감까지 완결된 3개 표본에는 불합격이 없어 완결 표본만의 가중 추정 평균은 0입니다. 나머지 7개 표본은 보류됩니다. 모든 선택 결과가 도착한 최종 마감에서는 10개 표본의 가중 추정 기대값이 실제 가상 불합격 총수 2와 일치합니다. 초기 보류를 0으로 처리하거나 완결 사례만으로 전체 모집단을 추정하지 않습니다. 이 예제는 현장 지연율이나 실제 수율을 의미하지 않습니다.

운영 기본값은 변경하지 않습니다. [독립적인 공개 소형 합성 예제](../../tests/test_public_random_audit_example.py)는 추정과 포착의 차이, 위험순위 누락의 반례, 도착 범위와 중복 방지를 보여 줍니다. 별도의 실제 연구 집계와 예제는 구별되며, 관련 가상계측 논문의 모델·적응형 구간 보장을 구현하거나 Bosch 식각 깊이 성능을 검증한 것이 아닙니다.

## 검증 범위별 확인 기록

아래는 개별 연구의 소프트웨어 검사와 원본 재현을 구분한 집계입니다. 검사 항목 수는 데이터 수나 정확도가 아닙니다. 오프라인 연구 소스와 로그는 공개하지 않으므로 이 표 전체를 현재 공개 CI가 재현한다고 주장하지 않습니다.

| 연구 검증 | 확인된 범위 |
|---|---|
| InterQ 가공 연구 및 자동 결과 이미지 | Linux 원본 재현 산출물 28/28 일치. 한영 집계와 출처 표시 확인. 사용자 Windows 원본 재실행 미확인 |
| 오프라인 품질·NIST 검색 | 앱 자동 검사 94/94, 저장 공개 원문 추출 8/8, 기존 독립 계산 80/80. 실제 사용자 파일·라이브 수집 전체 검증 아님 |
| LAM 통계 구간 | 원본 Linux 결과 15/15 일치, 계약 CI Linux·Windows 각 24/24. 새 LOT 성능 아님 |
| 계측 증거와 강건 추정 합성 | 계측 480/480 독립 계산, 20/20 경계 검사. 반복 계측 43,200행 대조, 28/28 검사. 보류 집합·채택 집합 별도 확인 |
| 통합 합성 공정·순위·패키징 | 공정 110, 도메인 30, 순위 229 검사와 워피지 replay 18/18·stress 6/6. 교육기관 원본 성능이 아님 |
| 실행·라벨/산출물 연결 | Linux 실제 원본 4개 실행 모드, 산출물 16/16 해시 대조, 5개 시드 고정 결과 일치. 계약 CI Linux·Windows 각 74/74. Windows 원본 전체 재실행 아님 |
| 설비·기록 복구 | Linux·Windows 각 164/164 계약 검사, 독립 SQLite 재생 대조. 실제 운영 DB, 전원 장애 및 고빈도 현장 처리 아님 |
| 검사 감사 표본 | 별도 Linux 고정 자료 재현 JSON 일치, 46/46 독립 수치 대조, Linux·Windows 각각 22/22 계약 검사. 공개 소형 합성 예제 별도. 운영 모델 불변 |
| LOT 계보 | 초기 SQL 100/100, 추가 알람 민감도 400/400 SQL 대조. 계약 CI Linux·Windows 각 22/22. 별도 공개 소형 예제 9개는 아래 명령으로 실행 가능 |

## English summary

This update separates publicly released examples, offline research summaries, and untested ideas. The existing SECOM benchmark remains provisional; none of the above changes the released model, thresholds, authorized decision process, or field-validation status.

- **InterQ/CiP-DMD:** a distinct retrospective machining cohort; delaying labels was simulated, with no demonstrated advantage on the separate 2023 evaluation. Bilingual provenance-marked reports were independently checked offline; the public feedback exercise is fictional.
- **Etch and PVD:** The new matched machine/OES cohort holds one short normal trace, then evaluates 83 wafers/12 induced perturbations (K=10), with median/global/window capture 5/6/7. The older machine-only first-20-observation filter used a different 84-wafer/11-perturbation cohort and compared 4/6; both results remain separate. Not an early warning or yield result. The PVD variants did not improve the fixed-budget comparison and remain unadopted.
- **Metrology and manufacturing quality:** Synthetic spatial evidence gates yielded 40 additional review signals and 240 new holds, not 280 detected defects. Independent repeat-measurement robustness experiments found no Huber improvement on the identical 5,876 accepted records. Missing evidence can require HOLD; imputed points are not observations. A separate public toy test demonstrates both concepts and relative-row-window statistics. NIST reference checks are not a public product release or certification.
- **LOT genealogy:** the synthetic counts above demonstrate reachability conditional on correct and complete alerts. Wrong alerts can degrade selection. A separate public toy test illustrates omission and wrong-alert counterexamples; no MES or physical validation.
- **Reproducibility and pilot design:** independent receipts, data availability, recovery, and equal-budget checks support research; they do not establish source authenticity, production approval, or field efficacy. The related virtual-metrology model and coverage guarantee are not implemented.
- **Fixed-budget audit:** retrospective SECOM, 392 records/24 failures, 40 inspections. The expected capture for risk-only, 8+2 per group, 6+4 and random-only is 5.000/5.422/5.826/2.449; the 8+2 weighted total SD is 27.87. The descriptive rank bands contain 5/24, 0/16 and 19/352 failures. An independent fictional enumeration shows outcome-dependent delay can make the only three early-complete samples estimate zero, while the mean of the ten estimates at maturity equals the true total of two. No operating-policy adoption or independent factory evidence.

The project owner set priorities and authorized this public summary. AI assisted the independent synthetic implementations, data evaluation, validation and documentation; external AI feedback was conceptual or code review as applicable, not an endorsement from any cited researcher or institution.

## 공개 소형 예제 재현

```sh
python -m unittest discover -s tests -p 'test_public_lot_genealogy_example.py' -v
python -m unittest discover -s tests -p 'test_public_metrology_reference_examples.py' -v
python -m unittest discover -s tests -p 'test_public_random_audit_example.py' -v
```

고정된 가상 입력만 사용합니다. 기존 SECOM 정본, 생산 점수, 기존 웹 실행 코드 및 별도 연구 원장은 불변입니다.
