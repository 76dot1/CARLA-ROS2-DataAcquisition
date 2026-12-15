"""Offline saved-dump extraction; local DbgHelp/PDB only. Never loads CARLA API."""
from pathlib import Path
import ctypes as C
import struct as S
import json, hashlib, uuid, re
import xml.etree.ElementTree as ET

out=Path(__file__).resolve().parent
src=out.parent/'resume-06/unreal-crash'
inventory=json.loads((src/'inventory.json').read_text(encoding='utf-8-sig'))
for item in inventory:
    b=(src/item['Name']).read_bytes()
    assert len(b)==item['Bytes'] and hashlib.sha256(b).hexdigest()==item['SHA256'].lower()
b=(src/'UE4Minidump.dmp').read_bytes()
assert b[:4]==b'MDMP'
def u(fmt,offset):return S.unpack_from('<'+fmt,b,offset)
count,directory=u('II',8)
streams={}
for i in range(count):
    typ,size,rva=u('III',directory+i*12);assert rva+size<=len(b)
    streams[typ]=(size,rva)
ex=streams[6][1]
tid=u('I',ex)[0];code,flags,record,address,nparams=u('IIQQI',ex+8)
params=u('Q'*nparams,ex+40)
modules=[]
mo=streams[4][1]
for i in range(u('I',mo)[0]):
    p=mo+4+i*108
    base,size,checksum,ts,name=u('QIIII',p)
    length=u('I',name)[0];path=b[name+4:name+4+length].decode('utf-16-le')
    cvsize,cvrva=u('II',p+76);cv=b[cvrva:cvrva+cvsize]
    m=dict(path=path,base=base,size=size,timestamp=ts)
    if cv[:4]==b'RSDS':m.update(pdb_guid=str(uuid.UUID(bytes_le=cv[4:20])),pdb_age=S.unpack_from('<I',cv,20)[0],pdb_path=cv[24:].split(b'\0')[0].decode())
    modules.append(m)
module=next(m for m in modules if m['base']<=address<m['base']+m['size'])
xml=ET.fromstring((src/'CrashContext.runtime-xml').read_text(encoding='utf-16'))
threads=[{c.tag:c.text for c in e} for e in xml.findall('.//Thread')]
crash_thread=next((t for t in threads if t.get('ThreadID')==str(tid)),None)
pcall=xml.findtext('.//RuntimeProperties/PCallStack') or ''
exe=Path('D:/CARLA/0.9.16/CarlaUE4/Binaries/Win64/CarlaUE4-Win64-Shipping.exe')
pdb=exe.with_suffix('.pdb')
# MSF 7 stream 1 header: independently match GUID/age to dump CodeView record.
with pdb.open('rb') as f:
    header=f.read(56);assert header.startswith(b'Microsoft C/C++ MSF 7.00')
    block,_,_,dirbytes,_,blockmap=S.unpack_from('<6I',header,32)
    f.seek(blockmap*block);blocks=S.unpack('<'+'I'*((dirbytes+block-1)//block),f.read(4*((dirbytes+block-1)//block)))
    data=b''
    for index in blocks:f.seek(index*block);data+=f.read(block)
    n=S.unpack_from('<I',data)[0];sizes=S.unpack_from('<'+'I'*n,data,4);offset=4+4*n
    for i,size in enumerate(sizes):
        k=0 if size==0xffffffff else (size+block-1)//block
        ids=S.unpack_from('<'+'I'*k,data,offset);offset+=4*k
        if i==1:
            f.seek(ids[0]*block);info=f.read(28);break
guid=str(uuid.UUID(bytes_le=info[12:28]));age=S.unpack_from('<I',info,8)[0]
assert (guid,age)==(module['pdb_guid'],module['pdb_age'])

class Symbol(C.Structure):
    _fields_=[('SizeOfStruct',C.c_uint32),('TypeIndex',C.c_uint32),('Reserved',C.c_uint64*2),
      ('Index',C.c_uint32),('Size',C.c_uint32),('ModBase',C.c_uint64),('Flags',C.c_uint32),
      ('Value',C.c_uint64),('Address',C.c_uint64),('Register',C.c_uint32),('Scope',C.c_uint32),
      ('Tag',C.c_uint32),('NameLen',C.c_uint32),('MaxNameLen',C.c_uint32),('Name',C.c_char*1)]
dbg=C.WinDLL('C:/Windows/System32/dbghelp.dll',use_last_error=True)
dbg.SymInitialize.argtypes=[C.c_void_p,C.c_char_p,C.c_int]
dbg.SymLoadModuleEx.argtypes=[C.c_void_p,C.c_void_p,C.c_char_p,C.c_char_p,C.c_uint64,C.c_uint32,C.c_void_p,C.c_uint32]
dbg.SymLoadModuleEx.restype=C.c_uint64
dbg.SymFromAddr.argtypes=[C.c_void_p,C.c_uint64,C.POINTER(C.c_uint64),C.POINTER(Symbol)]
dbg.SymCleanup.argtypes=[C.c_void_p]
dbg.SymSetOptions(0x2|0x10|0x200|0x400|0x80000) # exact local symbols, no prompts
handle=C.c_void_p(0x740007) # unique synthetic symbol session; no running process handle
assert dbg.SymInitialize(handle,str(exe.parent).encode(),False),C.get_last_error()
resolved=[]
try:
    loaded=dbg.SymLoadModuleEx(handle,None,str(exe).encode(),None,module['base'],module['size'],None,0)
    assert loaded==module['base'],C.get_last_error()
    context_stacks={t['ThreadName']:t.get('CallStack','') for t in threads if t.get('ThreadName') in ('GameThread','RenderThread 1','FAsyncPurge')}
    addresses=[address]+[int(x,16)+int(y,16) for x,y in re.findall(r'CarlaUE4-Win64-Shipping\s+(0x[0-9a-f]+)\s+\+\s+([0-9a-f]+)',pcall+'\n'+'\n'.join(context_stacks.values()))]
    for a in addresses:
        buf=C.create_string_buffer(C.sizeof(Symbol)+4096);sym=C.cast(buf,C.POINTER(Symbol))
        sym.contents.SizeOfStruct=C.sizeof(Symbol);sym.contents.MaxNameLen=4096
        displacement=C.c_uint64()
        ok=dbg.SymFromAddr(handle,a,C.byref(displacement),sym)
        resolved.append(dict(address=hex(a),offset=hex(a-module['base']),symbol=C.string_at(C.addressof(buf)+Symbol.Name.offset,sym.contents.NameLen).decode() if ok else None,displacement=displacement.value if ok else None,error=None if ok else C.get_last_error()))
finally:dbg.SymCleanup(handle)
result=dict(scope='OFFLINE saved dump and Unreal-reported PCallStack; not a newly unwound stack',
  debugger='Windows System32 dbghelp.dll; local exact PDB; no network symbol path, installation or live attachment',
  inventory_verified=True,exception_code=hex(code),exception_address=hex(address),exception_parameters=[hex(x) for x in params],
  crash_thread_id=tid,crash_thread=crash_thread,module=module,pdb=dict(path=str(pdb),bytes=pdb.stat().st_size,guid=guid,age=age,matches_dump=True),
  process_id=xml.findtext('.//RuntimeProperties/ProcessId'),seconds_since_start=xml.findtext('.//RuntimeProperties/SecondsSinceStart'),
  pcallstack=pcall,context_stacks=context_stacks,resolved=resolved,stream_types=list(streams),thread_count=len(threads))
(out/'dump-analysis.json').write_text(json.dumps(result,indent=2),encoding='utf8')
print(json.dumps({k:v for k,v in result.items() if k not in ('crash_thread','pcallstack')},indent=2))
