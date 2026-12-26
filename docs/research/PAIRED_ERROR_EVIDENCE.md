# Paired absolute-error evidence: an offline diagnostic

The opt-in `fabguard.integrations.paired_error_evidence.audit_paired_errors`
checks a declared, fixed case roster and reports paired absolute error
separately by group. It does not approve model input, calibrate an instrument,
infer group identity, select inspections, or change the deployed model.

## Why compare identical cases?

An improvement in the overall arithmetic mean can coexist with deterioration
in a smaller group and worse maximum error. Two methods evaluated on different
subsets cannot establish a paired improvement. All examples below are
fictional; no actual measurement, private study result, or source dataset is
included.

```python
from fabguard.integrations.paired_error_evidence import audit_paired_errors

records = [
    dict(case_id="a1", group_id="A", reference=0, baseline=12, candidate=0),
    dict(case_id="a2", group_id="A", reference=0, baseline=12, candidate=0),
    dict(case_id="a3", group_id="A", reference=0, baseline=12, candidate=0),
    dict(case_id="b1", group_id="B", reference=0, baseline=1, candidate=20),
]
roster = [{k: r[k] for k in ("case_id", "group_id")} for r in records]
result = audit_paired_errors(roster, records, unit="fictional_ticks")
```

The baseline and candidate MAEs on all four declared pairs are 37/4 and 5.
The group-equal means are 13/2 and 10, respectively; group B worsens. The
maximum absolute error increases 12 to 20. Three cases improve and one worsens.
None of these fictional figures are an empirical performance claim.

## Contract and limits

- Supply 1..1,000 planned rows with unique `case_id` values; `group_id` values
  may repeat. Up to 1,000 received rows are accepted.
  Each row must match its planned ID and group; duplicates, undeclared IDs,
  extra fields, malformed values and mismatched groups raise ValueError.
- One declared unit must apply to the reference and both methods; integer
  values between -10^12 and 10^12 are accepted, plus explicit None for
  unavailable values. The unit label is not an authenticated conversion or
  calibration. Booleans are not integers in this contract.
- Missing rows and rows with any unavailable value contribute to the withheld
  count, not to an error of zero. Global and per-group planned/received/paired/missing/incomplete counts and per-field null counts are retained; null-field counts overlap and must not be summed as unique rows. Every error metric uses identical complete
  pairs. If none exist, means and maxima are null; zero sums are counts of
  empty contributions, not evidence of zero error. Partial group metrics
  remain descriptive and can be biased by missingness.
- Output uses exact integer sums and rational MAE numerator/denominator pairs.
  Case-level gains/losses and maximum positive per-case deterioration are reported separately. Baseline and candidate maximum errors need not come from the same case. Group-equal MAE is emitted
  only for the complete planned roster. Group aggregate sums also do not
  reveal every case-level deterioration, so both are retained.
- The declared_roster_complete flag describes submitted pairs only. The caller must freeze and independently authenticate the roster, group IDs, unit, bounds and intended evaluation protocol before examining candidate outcomes. This function takes Python dictionaries; duplicate JSON keys must be rejected by the caller during parsing, because a dictionary may already have lost them. The function does not certify when a roster was frozen. The declared roster must be independently authenticated before scientific
  inference. No confidence interval, independent LOT validation, causal
  benefit, quality decision, or field deployment is implied. Status is always
  HOLD; model_input_approved is always false. This is a read-only diagnostic.

```sh
PYTHONPATH=src python -B -m unittest discover -s tests -p test_paired_error_evidence.py -v
PYTHONPATH=src python -O -B -m unittest discover -s tests -p test_paired_error_evidence.py -v
```

한국어: 동일 계획 명단에서 기준·후보·참조값이 모두 있는 행만 짝지어
평균, 그룹별 평균, 최대 오차와 개선/동률/악화 수를 함께 표시합니다.
누락은 보류하고, 계획 전체가 완전하지 않으면 그룹 균등 평균을 제공하지
않습니다. 실측 검증, 모델 입력 승인, 검사 정책 변경은 아닙니다.
