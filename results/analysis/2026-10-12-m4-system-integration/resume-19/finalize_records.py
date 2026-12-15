"""Append/prepend final evidence without changing historical bytes or raw verdicts."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path.cwd();HERE=Path(__file__).resolve().parent
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
before=read(HERE/'before-sha256.json')
assert digest(ROOT/'CHATGPT_HANDOFF.md')==before['CHATGPT_HANDOFF.md']
frozen=read(HERE/'preflight-sources.json')
assert all(digest(ROOT/p)==v for p,v in frozen.items()),'SOURCE_CHANGED_AFTER_PREFLIGHT'
summary=(HERE/'handoff-section.md').read_bytes();report=(HERE/'report-section.md').read_bytes()
short='''## 2026-10-14 기록 — 재개19(10/13 actual): 정상 readback PASS / FOLLOW NOT_PASSED

새서버1·FOLLOW1, 64개 정상명령 다음frame readback64/64 PASS. FOLLOW_ACTIVE3.20s에 유효선행차 상실로 안전제동·다음tick 확인 후 종료했다. frame114220 추론SUCCESS/최대차량confidence0.071740<기존0.1·Radar70점·선택exists=false. 신뢰도 급락원인OPEN, threshold변경0. GT최고8.736km/h·전진5.025m·최종gap4.966m·정상정지hold0s로 전체NOT_PASSED. 18초만료·정상완료 actual 미도달. Actor111→111/신규0, 같은Town02 World·settings/weather/view복원, 서버exit0, Windows독립원복PASS. 재시도0/M4미완료/ROS2미통합/과거FAIL·RGBtimeout/UE원인OPEN 유지. 상세 [V2](CHATGPT_HANDOFF_V2.md), [M4보고서](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md).

---

'''.encode()
next_step='''## 2026-10-14 — 재개19 이후 다음 하나

**저장 frame114218→114220의 RGB 차량 신뢰도 급락·Radar 연결·선행차 소실 처리 경계를 오프라인 분석.** 실제 추론은SUCCESS였지만 confidence0.582010→0.071740, 기존연결0.1을넘는후보0으로 정상FOLLOW가3.20s에중단됐다. 실패원본·같은실행RGB·Radar·명령보존. 임계값완화/모델추론/새주행을 자동실행하지 않는다. 다음사용자지시를 기다린다.

재개19 정상명령64/64readback·Actor/World/서버/Windows정리PASS와 정상FOLLOW NOT_PASSED를 분리한다. 18초만료·정상정지 actual 미검증. 재개16PASS/17BLOCKED/18오프라인PASS, M4미완료, 재개12timeout·06/08충돌근본원인OPEN 유지. [근거](docs/M4_SYSTEM_INTEGRATION_2026-10-12.md), [활성V2](CHATGPT_HANDOFF_V2.md).

---

'''.encode()
preserved={}
for name,prefix in [('CHATGPT_HANDOFF_V2.md',summary),('docs/M4_SYSTEM_INTEGRATION_2026-10-12.md',report),('STATUS.md',short),('NEXT_ACTIONS.md',next_step)]:
    p=ROOT/name;old=p.read_bytes();assert digest(p)==before[name],name
    p.write_bytes(prefix+old);assert p.read_bytes()[len(prefix):]==old
    preserved[name]={'historical_bytes_unchanged':True,'historical_sha256':before[name],'new_sha256':digest(p)}
p=ROOT/'docs/DEVELOPMENT_LOG.md';old=p.read_bytes();assert digest(p)==before['docs/DEVELOPMENT_LOG.md']
p.write_bytes(old+b'\n\n'+short);assert p.read_bytes()[:len(old)]==old
preserved['docs/DEVELOPMENT_LOG.md']={'historical_bytes_unchanged':True,'new_sha256':digest(p)}
v1=ROOT/'CHATGPT_HANDOFF.md';head=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
assert head==(HERE/'head-before.txt').read_text(encoding='utf-8-sig').strip()
status=subprocess.check_output(['git','status','--porcelain=v1'],text=True)
(HERE/'git-after.txt').write_text(status,encoding='utf8')
before_status=(HERE/'git-before.txt').read_text(encoding='utf-8-sig').splitlines()
missing_status=sorted(set(before_status)-set(status.splitlines()))
assert not missing_status,missing_status
old16=read(HERE.parent/'resume-16/actual-evidence-sha256.json')
old16_changes=[p for p,v in old16.items() if digest(ROOT/p)!=v]
assert not old16_changes,old16_changes
result={'HEAD':head,'V1_bytes':v1.stat().st_size,'V1_SHA256':digest(v1),
    'V1_unchanged':True,'historical_documents':preserved,'execution_sources_unchanged':len(frozen),
    'existing_git_status_entries_preserved':len(before_status),'new_git_status_entries':sorted(set(status.splitlines())-set(before_status)),
    'resume16_actual_files_unchanged':len(old16),'commit_push':False,
    'source_edits_this_task':['src/autonomy/adapters/scenario_runtime.py','scripts/invoke_m4_scenario_session.ps1'],
    'new_test':'tests/test_scenario_resume19.py','actual_additional_executions':0}
with (HERE/'preservation.json').open('x',encoding='utf8') as f:json.dump(result,f,indent=2,ensure_ascii=False)
print(json.dumps({k:v for k,v in result.items() if k!='historical_documents'},indent=2,ensure_ascii=False))
