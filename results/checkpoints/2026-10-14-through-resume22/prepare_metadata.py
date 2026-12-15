"""Prepare the explicitly authorized checkpoint metadata; no product changes."""
import collections
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[2]
DEST = ROOT / 'docs/checkpoints/2026-10-14'
BASE = '1a41596742b8e3f911b3768eb3d0894581fc3fce'
DEST.mkdir(exist_ok=False)
rows = [json.loads(s) for s in (OUT / 'classified-before.jsonl').read_text().splitlines()]
changed = set(subprocess.check_output(['git','diff','--name-only'],cwd=ROOT).decode().splitlines())
groups = collections.defaultdict(lambda: {'files': 0, 'bytes': 0})
for r in rows:
    if r['classification'] == 'GIT_CANDIDATE':
        r['classification'] = 'ALREADY_TRACKED_UNCHANGED' if r['git_before']=='tracked' and r['path'] not in changed else 'COMMITTED'
        r['backup'] = 'SELECTED_FOR_CHECKPOINT_VERIFY_COMMIT_RECEIPT'
    groups[r['classification']]['files'] += 1
    groups[r['classification']]['bytes'] += r['bytes']
with (DEST / 'file-classification.jsonl').open('x',encoding='utf8') as f:
    for r in rows: f.write(json.dumps(r,ensure_ascii=False)+'\n')

refs = json.loads((OUT/'document-references.json').read_text())
mrefs = json.loads((OUT/'manifest-references.json').read_text())
resolutions = {
    'src/rfdetr/detr.py': 'External RF-DETR source referenced by historical detector research, not a missing project source',
    'src/rfdetr/config.py': 'External RF-DETR source referenced by historical detector research, not a missing project source',
    'src/rfdetr/assets/coco_classes.py': 'External RF-DETR source referenced by historical detector research, not a missing project source',
    'tests/result.json': 'Substring of offline-preparation-tests/result.json in results/analysis/2026-10-12-lane-server-diagnosis/',
    'tools/openscenario_parser.py': 'Substring of external srunner/tools/openscenario_parser.py in pinned ScenarioRunner source',
}
missing = sorted(set(r['reference'] for r in refs+mrefs if not r['exists'] and r['reference'].startswith(('src/','scripts/','tests/','config/','tools/'))))
assert set(missing) <= resolutions.keys()
assert not [r for r in mrefs if not r['exists']]
canonical = [r for r in rows if r['git_before'] in ('tracked','untracked')]
assert all(r['classification'] in ('COMMITTED','ALREADY_TRACKED_UNCHANGED') for r in canonical)
summary = {'base_local_head':BASE,'base_actual_remote_main':BASE,'merge_base':BASE,
    'branch':'main','origin':'https://github.com/thk0631/Programming-Project.git',
    'ahead_behind':[0,0],'tracked_before':611,'modified_before':14,'staged_before':0,
    'untracked_before':140,'git_ignored_entries_before':33244,
    'full_files_before':len(rows),'groups':dict(groups),
    'classification_semantics':'COMMITTED is selection intention until independently checked against final Git tree; original SHA256 is pre-checkpoint working-tree bytes.',
    'canonical_files_covered':len(canonical),'source_manifest_entries_checked':len(mrefs),
    'document_references_checked':len(refs),'missing_project_code':0,
    'external_or_substring_reference_resolutions':resolutions,
    'unaccounted_project_files':0,'hash_errors':0,
    'inventory_scope':'Project working tree, excluding .git metadata and this newly created checkpoint working directory. Nested official dependency files included, nested .git excluded. Extended paths used. Known external installs/weights inventoried separately.',
    'raw_offsite_backup':'NOT_VERIFIED','tests_this_task':'NOT_RUN'}
(DEST/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
for name in ('document-references.json','manifest-references.json','external-windows.json','external-wsl.json',
             'resume19-194-verification.json','security-review.json','status-before.txt','remote-before-commit.txt'):
    shutil.copyfile(OUT/name,DEST/name)

local = groups['LOCAL_ONLY_EVIDENCE']
report = f'''# 2026-10-14 Git/GitHub 누적 체크포인트 — 재개22까지

## 범위와 기준점

사용자 승인: 마지막 공통 체크포인트 이후 M3/M4/공통 코드·설정·테스트·문서와 작은 재현 근거를 보존하고 정상 main push. 새 기능·시험·설치·시스템 변경 없음. 이 문서의 최초 저장은 커밋 준비 기록이며, 실제 push 완료 판정은 최상단에 추가할 원격 검증 영수증을 따른다.

- 로컬·실제 GitHub main·공통 조상: `{BASE}`. 실제 ls-remote 조회, ahead/behind 0/0. origin `https://github.com/thk0631/Programming-Project.git`, branch main.
- 시작 tracked611 중 modified14, staged0, untracked140. Git ignored 목록33,244개(외부 저장소 디렉터리·긴 경로 제한 포함). 별도 확장 경로 순회로 `.git`을 제외한 실제 파일34,434개 전체 크기·SHA256 확보, 오류0.
- 기존 tracked+untracked751파일의 원본 ZIP, tracked/staged diff는 로컬 `results/checkpoints/2026-10-14-through-resume22/`에 보존. 원본을 Git 버전으로 교체하지 않았다.
- 파일당 최대 Git 후보818,915bytes, 새로운 바이너리0(기존 PNG2개는 이미 추적). 자격증명 패턴 검토 결과0. 패턴 검사는 보안 완전성 보증이 아니다. Git hooks는 sample뿐, 외부 SR는 submodule로 추가하지 않음.

## 파일 분류 및 누락 대조

시작 시점 전체 파일의 정확한 경로·바이트·SHA256·제외 사유: [file-classification.jsonl](checkpoints/2026-10-14/file-classification.jsonl). 원본 해시는 작업 시작 시점 raw bytes이다. Git 텍스트 줄바꿈 정규화 해시와 혼동하지 않는다.

| 시작 파일 분류 | 파일 수 | bytes |
|---|---:|---:|
'''
for k,v in groups.items(): report += f"| {k} | {v['files']:,} | {v['bytes']:,} |\n"
report += '''
`COMMITTED`는 최종 tree 영수증으로 확인하는 선별 집합이며, `ALREADY_TRACKED_UNCHANGED`는 이전 공통 커밋에 동일 내용이 있다. 이번 생성 백업 문서·인벤토리는 이 시작 파일 수에 포함되지 않고 최종 커밋 목록에 별도 포함된다. 의도적인 원본/캐시/외부 의존성 제외는 누락이 아니다.

A 변경14 / B 미추적140 / C ignored 전체와 D 문서 참조1,643 / E 실행 manifest 소스·설정 참조9,918을 대조했다. canonical751개 전부 포함, source manifest 누락0. 문서상 외부 RF-DETR3경로, SR parser 및 `offline-preparation-tests/result.json`의 부분 문자열은 summary.json에 정확히 구분했다. 문서의 raw/이미지 경로는 로컬 원본 분류로 연결되며 GitHub 복원을 주장하지 않는다. F staged / G 최종 tree 집합은 commit receipt에서 후속 검증한다.

M3 환경B 경로·좌우/후방 Radar·Adapter·관측계약·정지 수집·서버 진단, ROS2 계약/Node/DDS/watchdog, 공식SR 연결·ActorPreparation·마찰Actor·World·actuation·termination·worker·날씨 게이트의 현재 코드와 관련 설정·테스트·문서를 모두 선별했다. 같은 파일에 누적 변경이 겹쳐 단일 통합 코드 커밋을 사용한다. 기존 Controller/C4는 공통 체크포인트 이후 변경 없음. `src/autonomy/controller.py`를 바꾸지 않았다.

## 특별 보존

- V1 `CHATGPT_HANDOFF.md`: **519,340bytes**, SHA256 `fc18118726a656bd3100cb5d3694be8b72ca5ba8fceceba1870f64bc0a0fde94`. 기존 `-text` 속성을 유지한다.
- V2와 기존 문서는 새 상단/말미 기록만 추가, 이전 바이트 내용을 보존한다. 과거 상태와 다음 작업은 당시 이력이며 최신 상태로 재해석하지 않는다.
- 재개19 194개 파일을 실제 읽어 기존 `actual-evidence-final-sha256.json`과 전부 일치 확인했다. 상세 `resume19-194-verification.json`.
- 재개06/08 CrashContext/ini/minidump 6개는 AppData 원본·프로젝트 사본·기존 manifest와 모두 일치. `external-windows.json`에 정확한 두 위치/크기/해시를 기록했다. 특정 예외 근본 원인을 새로 확정하지 않음.
- Git 제외 전체 목록은 file-classification.jsonl의 LOCAL_ONLY_EVIDENCE / EXTERNAL_DEPENDENCY / EXCLUDED_WITH_REASON 행이다. 원본은 삭제·이동·변환하지 않음. `.gitignore` 정책 및 LFS 변경 없음.
- raw·RGB·영상·덤프·모델·설치 환경의 별도 원격 백업은 **NOT_VERIFIED**. OneDrive 경로라는 이유만으로 동기화/백업 완료라고 판단하지 않음.

## 복원에 필요한 외부 자료

GitHub clone은 현재 소스·설정·테스트·문서 및 선별한 작은 근거만 복원한다. 과거 approvals/invocation은 증거이며 새 실행 승인으로 사용할 수 없다.

1. 공식 ScenarioRunner: `https://github.com/carla-simulator/scenario_runner.git`, tag `v0.9.16`, commit `94ff3b8af752bad2b9d464ad5105868906aa34c0`. 현재 `results/dependencies/scenario_runner-v0.9.16` clean, 소스441파일/41,370,764bytes(.git 제외) 모두 시작 manifest에 해시 기록. 별도 clone을 이 정확한 commit에 맞추고 로컬 수정 없는지 확인한 뒤 사용한다. master로 대체하지 않는다.
2. Windows CARLA `D:/CARLA/0.9.16`(0.9.16), Python `D:/CARLA/client-check`; 파일 수·바이트 및 대표 executable/config 해시는 external-windows.json. 설치본은 업로드 안 함. M4Town02 INI는 프로젝트 scripts와 관련 작은 실행 근거에서 복원하고 기본 설치본을 임의 수정하지 않는다.
3. WSL Ubuntu22.04 Python3.10: `/home/taeho/.venvs/m4-scenario-runner-0916`, 별도 인지 환경 `/home/taeho/.venvs/m3-perception-rfdetr`, ROS2 `/opt/ros/humble`. external-wsl.json에 파일 수·바이트·대표 해시. 환경 전체 hash/원격 사본은 검증하지 않았다.
4. SR 격리 설치의 실제 requirements/패키지 버전/설치 근거는 `docs/M4_SCENARIO_HOOK_OFFLINE_2026-10-12.md`와 연결된 `results/analysis/2026-10-12-m4-scenario-hook/`에 있다. ROS2는 `docs/M4_ROS2_DDS_ACTUAL_2026-10-12.md`와 근거를 따른다. SR numpy1.24.4와 인지 환경을 섞지 않는다. 환경 복원/설치는 이번 작업에서 실행하지 않았으며 별도 승인 필요.
5. RF-DETR weight `/home/taeho/.cache/m3-perception-rfdetr/rf-detr-nano.pth`: SHA256 `d8d6b9ee57d4d0ed2b1f305163624712a0532cb7bce0c747317984fc5457440d`. 로컬만 확인, GitHub에는 없음.
6. 원본 raw는 manifest의 프로젝트 상대경로 그대로 별도 보존 자료에서 복구 후 hash를 비교해야 한다. 승인된 외부 저장 대상이 없어 새 raw 원격 사본을 만들지 않았다. 재개22 config가 읽는 M3 두 result.json은 Git에 포함했다.

## 유지하는 개발 판정과 다음 작업

M3 부분 완료, 기존 제한된 actual PASS 보존. 속도제어 PAUSED, C1/C2/C3 actual 성능 FAIL, C4 offline 완료/actual NOT_VERIFIED, overshoot OPEN. 환경B 차선변경 CLEAR/EXECUTE NOT_READY.

M4 ROS2 실제 DDS 5사례 PASS(정상24/24, 기존32출력 재현), CARLA–ROS2 통합 미완료. 재개16 BRAKE_ONLY 제한 actual PASS. 재개19 명령 readback64/64 PASS 및 전체 FOLLOW NOT_PASSED, 정상 정지·18초 만료 actual 미검증. 재개20 car→suitcase 분류 소실 CONFIRMED/근본 원인 UNKNOWN. 재개21 주행 날씨 UNKNOWN. 재개22 WeatherGate offline63 PASS/실제 ClearNoon 적용 NOT_RUN. 재개12 timeout/재개06·08 Unreal 근본원인 OPEN, M4 전체 미완료.

이번 백업에서는 기능 테스트를 재실행하지 않았다. 기존 PASS를 새 검사 결과로 합산하지 않는다. CARLA/Client/RPC/추론/DDS/UAC/설치/Notion 실행0.

다음 하나: **M4 재개23 — ClearNoon 적용 후 단계별 readback과 초기 날씨 복원을 단일 실제시험으로 검증**. 별도 새 승인 필요. 오늘의 백업 승인은 실제시험 권한이 아니다.
'''
(ROOT/'docs/GIT_CHECKPOINT_2026-10-14.md').write_text(report,encoding='utf8')
entry='''## 2026-10-14 개발 종료 — 재개22까지 누적 Git 체크포인트

마지막 공통 main `1a41596742b8e3f911b3768eb3d0894581fc3fce` 이후 M3 환경B·M4 ROS2/SR·공통 실행도구와 전체 문서·작은 재현 근거를 조사해 저장한다. 상세 분류·원본 보존·복원 조건은 `docs/GIT_CHECKPOINT_2026-10-14.md`와 `docs/checkpoints/2026-10-14/` 참조. push 결과는 후속 영수증으로 별도 확인하며, raw/모델/설치본은 LOCAL_ONLY 또는 EXTERNAL_DEPENDENCY/원격백업 NOT_VERIFIED이다. 과거 문서·실험 원본·V1 그대로 보존, 새 기능·실험·추론·시스템 변경 없음.

최신 개발 상태: 재개22 WeatherGate **오프라인63 PASS / 실제 ClearNoon NOT_RUN**. 재개19 readback64/64 PASS·전체 FOLLOW NOT_PASSED, 재개20 분류소실 CONFIRMED, 재개21 주행날씨 UNKNOWN, RGB timeout·Unreal 근본원인 OPEN. ROS2 DDS 제한 PASS/CARLA–ROS2 통합 미완료, M3 부분완료·속도제어PAUSED/C1~3 FAIL/C4 actual NOT_VERIFIED·환경B NOT_READY 유지. 기본Baseline과 최종A/B·35km/h·90% 목표 불변.

다음 하나: **M4 재개23 — ClearNoon 적용 후 단계별 readback과 초기 날씨 복원을 단일 실제시험으로 검증**. 새 승인 이후에만 진행하며 이번에는 실행하지 않는다.

---

'''.encode('utf8')
for name in ('CHATGPT_HANDOFF_V2.md','PROJECT.md','STATUS.md','NEXT_ACTIONS.md'):
    p=ROOT/name;p.write_bytes(entry+p.read_bytes())
for name in ('docs/DEVELOPMENT_LOG.md','docs/DECISIONS.md'):
    p=ROOT/name;p.write_bytes(p.read_bytes()+b'\n\n'+entry)
print(json.dumps(summary,ensure_ascii=False,indent=2))
