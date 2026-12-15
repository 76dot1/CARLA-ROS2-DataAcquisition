"""B2B raw evidence IO, separate from callback/collector; no simulator import."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import zlib

from .m3_evidence_handoff import WriteReceipt

TOTAL_BUDGET = 200 * 1024**2
WIDTH, HEIGHT = 1280, 720
RAW_BYTES = WIDTH * HEIGHT * 4


def selected_windows(armed_frame):
    return ((armed_frame+10, armed_frame+11), (armed_frame+60, armed_frame+79))


def png_from_bgra(raw, width, height):
    """Lossless display derivative; original BGRA remains the evidence source."""
    if len(raw) != width*height*4:
        raise ValueError('BGRA size mismatch')
    rgb = bytearray(width*height*3)
    rgb[0::3], rgb[1::3], rgb[2::3] = raw[2::4], raw[1::4], raw[0::4]
    scan = b''.join(b'\x00'+rgb[y*width*3:(y+1)*width*3] for y in range(height))
    def chunk(kind, data):
        return struct.pack('!I', len(data))+kind+data+struct.pack('!I', zlib.crc32(kind+data)&0xffffffff)
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', struct.pack('!IIBBBBB', width,height,8,2,0,0,0))
            +chunk(b'IDAT', zlib.compress(scan, 3))+chunk(b'IEND', b''))


class RawWriter:
    def __init__(self, folder, *, max_images=22, budget_bytes=22*RAW_BYTES):
        self.folder = Path(folder)
        self.folder.mkdir(parents=True, exist_ok=False)
        self.max_images, self.budget = max_images, budget_bytes
        self.ledger = []
        self.bytes = 0

    def __call__(self, packet):
        raw = packet.payload
        if type(raw) is not bytes or len(raw) != packet.width*packet.height*4:
            raise ValueError('Invalid RGB raw evidence')
        if len(self.ledger) >= self.max_images or self.bytes+len(raw)>self.budget:
            raise ValueError('Raw evidence budget exceeded')
        name = f'{packet.stamp.frame:08d}.bgra'
        with (self.folder/name).open('xb') as stream:
            stream.write(raw)
            stream.flush()
        digest=sha256(raw).hexdigest()
        entry=dict(frame=packet.stamp.frame,timestamp_s=packet.stamp.timestamp_s,file=name,
                   width=packet.width,height=packet.height,encoding='BGRA8',bytes=len(raw),sha256=digest)
        self.ledger.append(entry)
        self.bytes += len(raw)  # Completed-write counter, not a filesystem rescan.
        with (self.folder/'inventory.jsonl').open('a',encoding='utf-8') as stream:
            stream.write(json.dumps(entry)+'\n')
        return WriteReceipt(packet.stamp.frame,len(raw),digest)

    def audit(self, final_frame):
        inventory=[json.loads(line) for line in (self.folder/'inventory.jsonl').read_text().splitlines()]
        files=sorted(self.folder.glob('*.bgra'))
        actual=[dict(file=p.name,bytes=p.stat().st_size,sha256=sha256(p.read_bytes()).hexdigest()) for p in files]
        checks=dict(inventory_matches_ledger=inventory==self.ledger,
            files_match=set(p.name for p in files)=={e['file'] for e in inventory},
            byte_totals=self.bytes==sum(e['bytes'] for e in inventory)==sum(e['bytes'] for e in actual),
            hashes_match=all(any(e['file']==a['file'] and e['bytes']==a['bytes'] and e['sha256']==a['sha256'] for a in actual) for e in inventory),
            count_match=len(files)==len(inventory)==len(self.ledger),
            final_frame_boundary=all(e['frame']<=final_frame for e in inventory),
            budget=self.bytes<=self.budget)
        return dict(checks=checks,passed=bool(inventory) and all(checks.values()),
                    live_final_bytes=self.bytes,live_final_count=len(self.ledger),
                    inventory_bytes=sum(e['bytes'] for e in inventory),actual_bytes=sum(e['bytes'] for e in actual))
