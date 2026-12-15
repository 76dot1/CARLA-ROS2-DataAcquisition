# Town04 curve lightweight evidence

이 폴더는 [curve checkpoint](../../CURVE_CHECKPOINT_2026-09-21.md)의 경량 근거다. M2 COMPLETE 유지, 실제 완만한 곡선 주행1회 PASS.

- `summary.json`: 실제 실행 수치·Sensor/GT stop·cleanup/restoration·독립 post snapshot. 최초 preflight FAIL/NOT_RUN과 성공run을 구분한다.
- `artifact-manifest.json`: 원래 로컬 파일 경로와 SHA256. PNG/JSONL 내용은 포함하지 않는다.
- `validation-evidence.json`: 기존 테스트 로그 hash/개수, 검증 당시 source96개 hash, checkpoint의 test EOF-only 정리 전후 hash.
- `selected-route.json`, `point-errors.csv`: 원본 경로와 정적 지도 분석 사본. 원래 결과 파일을 변경하지 않았다.
- `route-candidates.svg`: 정적 후보 비교 도식.
- `route-actual-overview.svg`: 원본 중심선과 실제 GT 평가 궤적의 평면 plot. 카메라 이미지가 아니며 GT는 제어 입력이 아니다.

292PNG/125,533,392bytes와 raw 측정·제어 로그는 로컬 `results/curve/curve-20260921-Town04-N0-02/`에 보존한다. 이 폴더만으로 실제 시험을 다시 실행하거나 원본 전체가 GitHub에 있다고 간주하지 않는다. 더 급한 곡선·반복/N1 곡선·교차로회전·원형교차로는 미검증이다.
