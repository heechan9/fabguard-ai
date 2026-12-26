# Offline evidence checks: SEM, image lineage and completed-LOT timing

Three opt-in, read-only Python diagnostics in `fabguard.integrations.research_evidence`
illustrate common barriers to trustworthy manufacturing data. The examples and tests
are entirely fabricated. No measurement, source image, internal research result,
trained artifact, or production data is distributed. No new dependencies, web
integration, model inputs, inspection-selection logic or equipment control.

Each diagnostic returns `status: HOLD` and `model_input_approved: false`. A
consistent declaration is not an authenticated observation. Invalid structured
image/snapshot inputs raise `ValueError` rather than silently excluding records.

## 1. SEM: declared scale consistency

`audit_sem_scale(calibration)` accepts a declaration with a reference identifier,
`span_convention: center_to_center`, and both `x` and `y` axis records. Per axis:

- Physical reference length and uncertainty (integer nanometers).
- Center-to-center pixel span and uncertainty (integer pixels).
- Declared pitch and uncertainty (integer picometers/pixel).

Each positive interval must be valid; interval endpoints are compared using exact
rational arithmetic. Overlapping intervals merely agree under the stated
assumptions. Display DPI, OCR text, an inclusive pixel count, or a common offset
cannot establish specimen calibration. The reference identifier is not verified.
No specimen dimensions are estimated. For example:

```python
from fabguard.integrations.research_evidence import audit_sem_scale

axis = dict(length_nm=250, length_uncertainty_nm=0, span_px=125,
            span_uncertainty_px=0, pitch_pm_per_px=2000,
            pitch_uncertainty_pm_per_px=0)
result = audit_sem_scale(dict(reference_id="fictional-reference",
    span_convention="center_to_center", axes={"x": dict(axis), "y": dict(axis)}))
# Two checked axes, HOLD pending independent calibration review.
```

## 2. AOI: cross-split lineage audit

`audit_image_lineage(records)` accepts 1–1,000 declarations: unique
`record_id`, `split` (train/test/validation), lowercase 64-character
`decoded_sha256`, optional lowercase 16-character `dhash64`, and optional
`board_id` and `capture_id`. The caller must establish one consistent decoded
pixel serialization (including shape), fingerprint algorithm and identifier
namespace. The tool does not read image files, compute or authenticate hashes,
or construct board lineage.

It counts each cross-split row pair once, exact digest equality separately from
nonexact pairs with fingerprints, and cumulative fingerprint Hamming-distance
candidate counts at 0, 2, 4, 8 and 16. Missing fingerprint fields and parent/board
IDs are reported. Even exact digest declarations can be false; fingerprints
can collide or miss transformations. Counts are row pairs, not unique images,
physical boards or independent captures. No automatic merge/removal, similarity
threshold certification or split approval is performed.

## 3. PVD-style completed-LOT snapshot timing

`audit_completed_lot_snapshot(records, decision_at)` accepts 1–1,000
declarations with a unique `wafer_id`, a required `lot_id` (shared across wafers
in the same LOT), and these separate timestamps:

- `wafer_completed_at`
- `features_available_at`
- `lot_completed_at`
- `lot_completion_available_at`

Use the supported ISO 8601 date/time subset with seconds, clock hours 00–23,
and an explicit offset (e.g. Z). Use the next calendar day's `00:00:00`
for midnight; `24:00:00` and the unknown offset `-00:00` are rejected
consistently across Python versions. Fractions of one to six decimal digits and
terminal Z are normalized without changing the represented instant.
Unknown timestamps remain withheld; future times and impossible ordering are
flagged, including LOT closure before the wafer's completion and LOT closure
record availability before closure. Conflicting declared closure/availability
times with the same LOT identifier withhold all submitted members of that LOT.
A time equal to the decision is a declared eligibility convention, not proof
that an event was actually visible first. The result retains received, withheld
and declaration-check-passed counts, not selected-wafer or leak counts. It
cannot verify complete LOT membership, feature/label arrival, actual service
time or future evaluation independence. No retrospective data is used.

## Run the synthetic checks

```sh
PYTHONPATH=src python -B -m unittest discover -s tests -p test_research_evidence.py -v
PYTHONPATH=src python -O -B -m unittest discover -s tests -p test_research_evidence.py -v
```

The fixed fabricated fixtures check missing and contradictory declarations,
pixel interval boundaries, hash collisions, pair conservation, missing
fingerprints, late LOT/feature records, duplicate identifiers and timezone
boundaries. On Python 3.12.16, all 28 tests passed in normal and optimized
mode; Python 3.10.22 also passed all 28 in both modes. Separate temporary
mutations removing the interval mismatch, exact
image match, and future-time checks each failed the relevant regressions in
both modes. Python 3.10-only mutations removing UTC suffix or fractional
normalization also failed the relevant tests in both modes. The clock-hour
follow-up adds two tests (30 total), including 75 invalid-field/offset cases
and explicit next-day midnight. Python 3.10.22, 3.12.16 and 3.14.11 each
passed all 30 in both modes; reverting the clock-hour guard fails the new
regression on all three. These checks provide contract regression evidence
only, not measured
performance. The V1 evaluation, ranking, canonical artifacts and web
deployment scope are unchanged.

## 한국어 요약

SEM 축별 길이·픽셀·교정 선언의 정합성, AOI 분할 간 중복 및 유사 후보,
완료 LOT의 결정 시점별 정보 가용성을 합성 입력으로 점검합니다.
세 도구는 실제 교정·기판 계보·이력의 진위를 인증하지 않고 항상 HOLD를
유지합니다. 실제 연구 데이터·집계, 운영 모델·검사 정책이나 웹 기능은
포함하지 않습니다.
