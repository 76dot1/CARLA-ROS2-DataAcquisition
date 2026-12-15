"""Read only existing 06/08 contexts and prior symbol mapping; no live API."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,struct,xml.etree.ElementTree as ET

out=Path(__file__).resolve().parent
root=out.parents[3]
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
prior=read(out.parent/'resume-07/dump-analysis.json')
new=read(out.parent/'resume-08/unreal-crash/exception-summary.json')
resolved={int(v['offset'],16):v['symbol'] for v in prior['resolved'] if v['symbol']}
def offsets(s):return [int(x,16) for x in re.findall(r'CarlaUE4-Win64-Shipping\s+0x[0-9a-f]+\s+\+\s+([0-9a-f]+)',s)]
result={}
for suffix,date in [('06','20261012-stopped-lead'),('08','20261013-brake-only')]:
    source=out.parent/f'resume-{suffix}/unreal-crash'
    # Unreal wrote UTF-16 bytes despite the XML declaration; preserve raw bytes.
    xml=ET.fromstring((source/'CrashContext.runtime-xml').read_text(encoding='utf-16'))
    threads=[{c.tag:c.text for c in t} for t in xml.findall('.//Thread')]
    pcall=xml.findtext('.//PCallStack') or ''
    dump=(source/'UE4Minidump.dmp').read_bytes()
    raw=root/f'results/m4/m4sr-{date}-{suffix}'
    plan=read(raw.with_name(raw.name+'-server')/'server-observation.json')
    x=dict(crash_guid=xml.findtext('.//CrashGUID'),pid=int(xml.findtext('.//ProcessId')),
        engine=xml.findtext('.//EngineVersion'),
        dump_header_utc=datetime.fromtimestamp(struct.unpack_from('<I',dump,20)[0],timezone.utc).isoformat(),
        exception=prior['exception_code'] if suffix=='06' else new['exception_code'],
        accessed_address=(prior if suffix=='06' else new)['exception_parameters'][1],
        tid=(prior if suffix=='06' else new)['crash_thread_id'],
        pdb_guid=prior['module']['pdb_guid'],pdb_age=prior['module']['pdb_age'],
        fault_offset='0x2331d26',pcall_offsets=[hex(v) for v in offsets(pcall)],
        context_threads={},initial_map=read(raw/'world-before.json')['map'],
        scenario_map=read(raw/'world-after-map-loading.json')['map'],
        executable=plan['Plan']['Executable'],arguments=plan['Plan']['Arguments'],
        server_exit=plan['ExitCode'],final_actor_frame='NOT_RECORDED',cleanup_world_id='NOT_RECORDED',
        actor_handle_is_alive='NOT_RECORDED',individual_destroy_request_utc='NOT_RECORDED',
        evidence_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in source.glob('*') if p.is_file()})
    for t in threads:
        if t.get('ThreadName') in ('RenderThread 1','GameThread','TaskGraphThreadNP 4'):
            values=offsets(t.get('CallStack') or '')
            x['context_threads'][t['ThreadName']]=dict(tid=t['ThreadID'],offsets=[hex(v) for v in values],
                symbols_from_previous_exact_pdb=[resolved.get(v,'NOT_PREVIOUSLY_RESOLVED') for v in values])
    if suffix=='08':
        x['cleanup_and_restore']=[json.loads(l) for l in (raw/'lifecycle-stages.jsonl').read_text().splitlines()
            if any(v in json.loads(l)['stage'] for v in ('CLEANUP','REMOVAL','RESTORE_'))]
        x['restore_receipt']=read(raw/'world-restoration.json')
    else:x['cleanup_and_restore']='NO_DURABLE_STAGE_JOURNAL; exact failing API NOT_VERIFIED'
    result[suffix]=x
assert result['06']['pcall_offsets']==result['08']['pcall_offsets']
assert new['same_pdb_as_resume06'] and new['same_top_instruction_offset_as_resume06']
result['conclusion']={'same_fault_and_portable_stack':True,'same_root_trigger':'NOT_PROVEN',
    'resume08_load_world':'STARTED without RETURNED/FAILED; no claim of Python causing invalid native reference',
    'actor_delay':'possible episode-state propagation; not proven without frame/handle readbacks'}
(out/'crash-comparison.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps({k:{n:x[n] for n in ['crash_guid','pid','tid','accessed_address','dump_header_utc']} for k,x in result.items() if k!='conclusion'},indent=2))
print('Common RenderThread prior-resolved symbols:',sorted(set(result['06']['context_threads']['RenderThread 1']['symbols_from_previous_exact_pdb'])&set(result['08']['context_threads']['RenderThread 1']['symbols_from_previous_exact_pdb'])))
